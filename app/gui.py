"""The small control window shown when the app is opened."""

import os
import subprocess
import sys
import tkinter as tk
from tkinter import messagebox, ttk

from . import APP_NAME, __version__
from .router import MASTER, OUTPUTS
from .sitl import data_dir, save_settings, valid_home


class ControlWindow:
    def __init__(self, sim, wipe=False, busy=False):
        self.sim = sim
        self.root = tk.Tk()
        self.root.title(f"{APP_NAME} {__version__}")
        self.root.resizable(False, False)
        self.root.protocol("WM_DELETE_WINDOW", self.quit)

        frame = ttk.Frame(self.root, padding=14)
        frame.grid()
        self.status = tk.StringVar(value="Starting...")
        self.link = tk.StringVar(value="")
        self.home = tk.StringVar(value=sim.home)
        self.speedup = tk.StringVar(value=str(sim.speedup))

        rows = [("Vehicle", "ArduPlane SITL"),
                ("Status", self.status),
                ("Master", f"tcp:{MASTER[0]}:{MASTER[1]}"),
                ("MAVLink", self.link),
                ("Outputs", "\n".join(f"udp:{h}:{p}" for h, p in OUTPUTS))]
        for row, (label, value) in enumerate(rows):
            ttk.Label(frame, text=label + ":").grid(row=row, column=0, sticky="nw", padx=(0, 10))
            opts = {"textvariable": value} if isinstance(value, tk.StringVar) else {"text": value}
            ttk.Label(frame, justify="left", **opts).grid(row=row, column=1, sticky="w")

        row = len(rows)
        ttk.Label(frame, text="Home:").grid(row=row, column=0, sticky="w", pady=(10, 0))
        ttk.Entry(frame, textvariable=self.home, width=32).grid(row=row, column=1, sticky="w", pady=(10, 0))
        ttk.Label(frame, text="Speedup:").grid(row=row + 1, column=0, sticky="w")
        ttk.Spinbox(frame, from_=1, to=10, textvariable=self.speedup, width=5).grid(row=row + 1, column=1, sticky="w")

        buttons = ttk.Frame(frame)
        buttons.grid(row=row + 2, column=0, columnspan=2, pady=(12, 0), sticky="w")
        ttk.Button(buttons, text="Restart", command=self.restart).pack(side="left")
        ttk.Button(buttons, text="Reset parameters", command=lambda: self.restart(wipe=True)).pack(side="left", padx=6)
        ttk.Button(buttons, text="Open data folder", command=self.open_folder).pack(side="left")
        ttk.Button(buttons, text="Quit", command=self.quit).pack(side="left", padx=(6, 0))

        if busy:
            messagebox.showerror(APP_NAME, "Port 5760 is already in use.\n"
                                 "Another SITL seems to be running; close it and press Restart.")
            self.status.set("Stopped")
        else:
            self._start(wipe)
        self.root.after(500, self.refresh)

    def _start(self, wipe=False):
        try:
            self.sim.start(wipe)
        except OSError as err:
            messagebox.showerror(APP_NAME, f"Could not start SITL:\n{err}")

    def refresh(self):
        sitl, router = self.sim.sitl, self.sim.router
        if sitl and sitl.running():
            self.status.set("Running")
        elif sitl and sitl.exit_code() is not None:
            self.status.set(f"Stopped (exit code {sitl.exit_code()}), see sitl.log")
        if router and router.connected:
            self.link.set(f"connected, {router.frames} messages")
        else:
            self.link.set("waiting for SITL...")
        self.root.after(500, self.refresh)

    def restart(self, wipe=False):
        home = self.home.get().replace(" ", "")
        if not valid_home(home):
            messagebox.showerror(APP_NAME, "Home must be lat,lon,alt,heading\n"
                                 "for example 33.3753056,74.3151111,10,0")
            return
        try:
            speedup = max(1, int(self.speedup.get()))
        except ValueError:
            speedup = 1
        self.status.set("Restarting...")
        self.sim.stop()
        self.sim.home, self.sim.speedup = home, speedup
        save_settings({"home": home, "speedup": speedup})
        self._start(wipe)

    def open_folder(self):
        path = str(data_dir())
        if sys.platform == "win32":
            os.startfile(path)
        else:
            subprocess.Popen(["open" if sys.platform == "darwin" else "xdg-open", path])

    def quit(self):
        self.sim.stop()
        self.root.destroy()

    def run(self):
        self.root.mainloop()
        return 0
