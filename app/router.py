"""Small MAVLink router, the part of MAVProxy this app needs.

Connects to SITL on tcp:127.0.0.1:5760 and copies every MAVLink frame to
each UDP output. Anything a ground station sends back to an output is
passed on to SITL, and every frame is written to a telemetry log (.tlog).
"""

import select
import socket
import struct
import threading
import time

MASTER = ("127.0.0.1", 5760)
OUTPUTS = [("127.0.0.1", port) for port in (14550, 14551, 14552, 14553)]
SOURCE_SYSTEM = 255
SOURCE_COMPONENT = 190


def split_frames(buf):
    """Cut complete MAVLink v1/v2 frames off the front of buf."""
    frames, i, n = [], 0, len(buf)
    while i < n:
        magic = buf[i]
        if magic not in (0xFE, 0xFD):
            i += 1
            continue
        if i + 3 > n:
            break
        if magic == 0xFE:
            size = buf[i + 1] + 8
        else:
            size = buf[i + 1] + 12 + (13 if buf[i + 2] & 1 else 0)
        if i + size > n:
            break
        frames.append(bytes(buf[i:i + size]))
        i += size
    return frames, buf[i:]


def frame_info(frame):
    """Return (system id, message id) of a frame."""
    if frame[0] == 0xFE:
        return frame[3], frame[5]
    return frame[5], int.from_bytes(frame[7:10], "little")


def x25_crc(data):
    crc = 0xFFFF
    for b in data:
        tmp = (b ^ crc) & 0xFF
        tmp = (tmp ^ (tmp << 4)) & 0xFF
        crc = ((crc >> 8) ^ (tmp << 8) ^ (tmp << 3) ^ (tmp >> 4)) & 0xFFFF
    return crc


def gcs_heartbeat(seq):
    """A MAVLink v1 HEARTBEAT from a ground station, as MAVProxy sends."""
    payload = struct.pack("<IBBBBB", 0, 6, 8, 0, 0, 3)
    header = bytes([len(payload), seq & 0xFF, SOURCE_SYSTEM, SOURCE_COMPONENT, 0])
    crc = x25_crc(header + payload + bytes([50]))
    return b"\xfe" + header + payload + struct.pack("<H", crc)


def udp_socket():
    sock = socket.socket(socket.AF_INET, socket.SOCK_DGRAM)
    sock.bind(("", 0))
    if hasattr(socket, "SIO_UDP_CONNRESET"):
        # Windows: don't fail reads when nobody listens on an output yet
        sock.ioctl(socket.SIO_UDP_CONNRESET, False)
    return sock


class Router:
    def __init__(self, master=MASTER, outputs=OUTPUTS, tlog_path=None):
        self.master = master
        self.outputs = [(udp_socket(), addr) for addr in outputs]
        self.tlog_path = tlog_path
        self.connected = False
        self.frames = 0
        self._stop = threading.Event()
        self._thread = None

    def start(self):
        self._thread = threading.Thread(target=self._run, daemon=True)
        self._thread.start()

    def stop(self):
        self._stop.set()
        if self._thread:
            self._thread.join(timeout=3)
        for sock, _ in self.outputs:
            sock.close()

    def _connect(self):
        while not self._stop.is_set():
            try:
                sock = socket.create_connection(self.master, timeout=1)
                sock.setsockopt(socket.IPPROTO_TCP, socket.TCP_NODELAY, 1)
                return sock
            except OSError:
                time.sleep(0.5)
        return None

    def _run(self):
        tlog = open(self.tlog_path, "wb") if self.tlog_path else None
        try:
            while not self._stop.is_set():
                tcp = self._connect()
                if tcp is None:
                    break
                self.connected = True
                try:
                    self._pump(tcp, tlog)
                except OSError:
                    pass
                self.connected = False
                tcp.close()
                time.sleep(0.5)
        finally:
            if tlog:
                tlog.close()

    def _pump(self, tcp, tlog):
        socks = [s for s, _ in self.outputs]
        buf, seq, next_beat = b"", 0, 0.0

        def log(frame):
            if tlog:
                tlog.write(struct.pack(">Q", int(time.time() * 1e6)) + frame)

        while not self._stop.is_set():
            if time.monotonic() >= next_beat:
                beat = gcs_heartbeat(seq)
                tcp.sendall(beat)
                log(beat)
                seq += 1
                next_beat = time.monotonic() + 1.0

            ready, _, _ = select.select([tcp] + socks, [], [], 0.2)
            for sock in ready:
                if sock is tcp:
                    data = tcp.recv(65536)
                    if not data:
                        raise ConnectionError("SITL closed the connection")
                    frames, buf = split_frames(buf + data)
                    for frame in frames:
                        self.frames += 1
                        log(frame)
                        for out, addr in self.outputs:
                            try:
                                out.sendto(frame, addr)
                            except OSError:
                                pass
                else:
                    try:
                        data, _ = sock.recvfrom(65536)
                    except OSError:
                        continue
                    tcp.sendall(data)
                    for frame in split_frames(data)[0]:
                        log(frame)
