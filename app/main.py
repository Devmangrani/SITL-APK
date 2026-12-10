"""Start ArduPlane SITL plus the MAVLink router, with or without a window."""

import argparse
import os
import signal
import socket
import sys
import time

from . import APP_NAME, __version__
from .router import MASTER, OUTPUTS, Router, frame_info, split_frames
from .sitl import Sitl, data_dir, load_settings, valid_home


def port_in_use(addr=MASTER):
    try:
        socket.create_connection(addr, timeout=0.5).close()
        return True
    except OSError:
        return False


class Simulator:
    """SITL and the router, started and stopped together."""

    def __init__(self, home, speedup):
        self.home, self.speedup = home, speedup
        self.sitl = None
        self.router = None

    def start(self, wipe=False):
        self.sitl = Sitl(self.home, self.speedup)
        self.sitl.start(wipe)
        self.router = Router(tlog_path=data_dir() / "mav.tlog")
        self.router.start()

    def stop(self):
        if self.router:
            self.router.stop()
            self.router = None
        if self.sitl:
            self.sitl.stop()


def banner():
    print(f"Connect tcp:{MASTER[0]}:{MASTER[1]} source_system=255")
    for host, port in OUTPUTS:
        print(f"Output udp:{host}:{port}")
    print(f"Log Directory: {data_dir()}")
    print("Telemetry log: mav.tlog")


def run_headless(sim, wipe):
    signal.signal(signal.SIGTERM, lambda *_: sys.exit(0))
    sim.start(wipe)
    banner()
    try:
        while sim.sitl.running():
            time.sleep(0.5)
        print(f"SITL stopped (exit code {sim.sitl.exit_code()}), see sitl.log")
        return 1
    except KeyboardInterrupt:
        return 0
    finally:
        sim.stop()


def self_test(sim, timeout=90):
    """Pass when a vehicle heartbeat arrives on the last UDP output."""
    import tkinter  # noqa: F401  fails here if the window toolkit was not bundled
    listener = socket.socket(socket.AF_INET, socket.SOCK_DGRAM)
    listener.bind(OUTPUTS[-1])
    listener.settimeout(1)
    sim.start(wipe=True)
    deadline = time.monotonic() + timeout
    try:
        while time.monotonic() < deadline and sim.sitl.running():
            try:
                data = listener.recv(65536)
            except socket.timeout:
                continue
            for frame in split_frames(data)[0]:
                if frame_info(frame) == (1, 0):
                    print("self-test ok")
                    return 0
        print("self-test failed, see", data_dir() / "sitl.log")
        return 1
    finally:
        listener.close()
        sim.stop()


def main(argv=None):
    settings = load_settings()
    parser = argparse.ArgumentParser(prog=APP_NAME)
    parser.add_argument("--home", default=settings["home"],
                        help="lat,lon,alt,heading (default %(default)s)")
    parser.add_argument("--speedup", type=int, default=settings["speedup"])
    parser.add_argument("--wipe", action="store_true", help="reset parameters to defaults")
    parser.add_argument("--headless", action="store_true", help="no window, Ctrl+C to quit")
    parser.add_argument("--self-test", action="store_true")
    parser.add_argument("--version", action="version", version=__version__)
    args = parser.parse_args(argv)

    if not valid_home(args.home):
        parser.error("--home must look like 33.3753056,74.3151111,10,0")
    sim = Simulator(args.home, args.speedup)

    if args.self_test:
        return self_test(sim)

    no_display = sys.platform.startswith("linux") and not (
        os.environ.get("DISPLAY") or os.environ.get("WAYLAND_DISPLAY"))
    if args.headless or no_display:
        if port_in_use():
            print("Port 5760 is busy, another SITL is already running")
            return 1
        return run_headless(sim, args.wipe)

    from .gui import ControlWindow
    return ControlWindow(sim, args.wipe, port_in_use()).run()
