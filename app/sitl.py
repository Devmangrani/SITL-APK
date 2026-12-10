"""Find the bundled ArduPlane SITL and run it like sim_vehicle.py does."""

import json
import os
import shutil
import subprocess
import sys
from pathlib import Path

from . import APP_NAME

DEFAULT_HOME = "33.3753056,74.3151111,10,0"
DEFAULT_SPEEDUP = 1
WINDOWS = sys.platform == "win32"
BINARY = "arduplane.exe" if WINDOWS else "arduplane"


def bundle_dir():
    """Folder holding the SITL binary and plane.parm."""
    if getattr(sys, "frozen", False):
        return Path(sys._MEIPASS) / "sitl"
    return Path(__file__).resolve().parent.parent / "packaging" / "sitl"


def data_dir():
    """Per-user folder for parameters (eeprom.bin), logs and settings."""
    if WINDOWS:
        base = Path(os.environ.get("LOCALAPPDATA", Path.home() / "AppData" / "Local"))
    elif sys.platform == "darwin":
        base = Path.home() / "Library" / "Application Support"
    else:
        base = Path(os.environ.get("XDG_DATA_HOME", Path.home() / ".local" / "share"))
    path = base / APP_NAME
    path.mkdir(parents=True, exist_ok=True)
    return path


def load_settings():
    try:
        saved = json.loads((data_dir() / "settings.json").read_text())
    except (OSError, ValueError):
        saved = {}
    return {"home": saved.get("home", DEFAULT_HOME),
            "speedup": saved.get("speedup", DEFAULT_SPEEDUP)}


def save_settings(settings):
    (data_dir() / "settings.json").write_text(json.dumps(settings, indent=2))


def valid_home(text):
    parts = text.replace(" ", "").split(",")
    if len(parts) != 4:
        return False
    try:
        lat, lon, _, _ = (float(p) for p in parts)
    except ValueError:
        return False
    return -90 <= lat <= 90 and -180 <= lon <= 180


class Sitl:
    def __init__(self, home=DEFAULT_HOME, speedup=DEFAULT_SPEEDUP):
        self.home = home.replace(" ", "")
        self.speedup = speedup
        self.workdir = data_dir()
        self.proc = None
        self._log = None

    def command(self, wipe=False):
        cmd = [str(bundle_dir() / BINARY), "--model", "plane",
               "--speedup", str(self.speedup), "--slave", "0",
               "--defaults", "plane.parm", "--sim-address=127.0.0.1",
               "-I0", "--home", self.home]
        if wipe:
            cmd.append("--wipe")
        return cmd

    def start(self, wipe=False):
        binary = bundle_dir() / BINARY
        if not binary.exists():
            raise FileNotFoundError(f"SITL binary not found: {binary}")
        if not WINDOWS and not os.access(binary, os.X_OK):
            binary.chmod(0o755)
        # Run from the data folder with relative paths, which also keeps
        # the Cygwin build on Windows away from Windows-style paths.
        parm = self.workdir / "plane.parm"
        if not parm.exists():
            shutil.copy(bundle_dir() / "plane.parm", parm)

        self._log = open(self.workdir / "sitl.log", "w")
        flags = subprocess.CREATE_NO_WINDOW if WINDOWS else 0
        self.proc = subprocess.Popen(self.command(wipe), cwd=self.workdir,
                                     stdin=subprocess.DEVNULL, stdout=self._log,
                                     stderr=subprocess.STDOUT, creationflags=flags)

    def running(self):
        return self.proc is not None and self.proc.poll() is None

    def exit_code(self):
        return None if self.proc is None else self.proc.poll()

    def stop(self):
        if self.running():
            self.proc.terminate()
            try:
                self.proc.wait(timeout=5)
            except subprocess.TimeoutExpired:
                self.proc.kill()
                self.proc.wait()
        if self._log:
            self._log.close()
            self._log = None
