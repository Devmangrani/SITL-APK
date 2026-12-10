# SITL-APK

A double-click desktop app that runs **ArduPilot ArduPlane SITL** with a
built-in MAVLink router, on Windows, macOS and Linux. Users install nothing
else: no Python, no MAVProxy, no libraries.

Opening the app does the same as:

```bash
sim_vehicle.py -v ArduPlane --no-mavproxy --custom-location=33.3753056,74.3151111,10,0
mavproxy.py --master=tcp:127.0.0.1:5760 --out=udp:127.0.0.1:14550 \
  --out=udp:127.0.0.1:14551 --out=udp:127.0.0.1:14552 --out=udp:127.0.0.1:14553
```

| OS | File | What the user does |
|---|---|---|
| Windows 10/11 | `SITLSimulator-<ver>-Windows-Setup.exe` | Double-click, Install. Desktop and Start-menu icon, no admin rights |
| Windows | `SITLSimulator-<ver>-Windows-Portable.zip` | Unzip anywhere, double-click `SITL Simulator.exe` |
| macOS 12+, Apple Silicon | `SITLSimulator-<ver>-macOS-AppleSilicon.dmg` | Open, drag to Applications |
| macOS 12+, Intel | `SITLSimulator-<ver>-macOS-Intel.dmg` | Open, drag to Applications |
| Linux x86-64 (Ubuntu 22.04+) | `SITLSimulator-<ver>-Linux-x86_64.tar.gz` | Extract, `./install.sh` |

[`HOW-TO-INSTALL.txt`](HOW-TO-INSTALL.txt) is the end-user guide and goes
inside every package.

## What the app does

- Starts the bundled `arduplane` SITL program exactly like `sim_vehicle.py`:
  `--model plane --speedup 1 --slave 0 --defaults plane.parm
  --sim-address=127.0.0.1 -I0 --home 33.3753056,74.3151111,10,0`, with
  `plane.parm` from ArduPilot's `Tools/autotest/models/`.
- Its router ([`app/router.py`](app/router.py)) connects to
  `tcp:127.0.0.1:5760` as system 255, sends a ground-station heartbeat every
  second like MAVProxy, copies every MAVLink frame to UDP 14550-14553, passes
  replies from any ground station back to SITL, and writes `mav.tlog`.
- A small window shows status, lets you change home and speedup (saved for
  next time), restart, reset parameters and open the data folder. Closing it
  stops SITL.
- Parameters (`eeprom.bin`), `sitl.log`, `mav.tlog` and settings live in the
  per-user data folder: `%LOCALAPPDATA%\SITL Simulator` on Windows,
  `~/Library/Application Support/SITL Simulator` on macOS,
  `~/.local/share/SITL Simulator` on Linux.
- Options: `--home`, `--speedup`, `--wipe`, `--headless`, `--self-test`,
  `--version`. Linux with no display falls back to headless.

## Build all installers with GitHub Actions

[`.github/workflows/desktop-app.yml`](.github/workflows/desktop-app.yml):

1. **SITL jobs** build ArduPlane SITL from source on each OS, from
   `ArduPlane-stable` by default:
   - Linux on Ubuntu 22.04 (so it runs on 22.04 and newer),
   - macOS on `macos-15` (Apple Silicon) and `macos-15-intel`, targeting macOS 12+,
   - Windows with **Cygwin**, the same way ArduPilot builds the Windows SITL
     Mission Planner uses. The Cygwin DLLs are shipped next to the program,
     so users don't install Cygwin.
2. **App jobs** bundle it with PyInstaller, run `--self-test` (starts SITL
   and waits for a vehicle heartbeat on UDP 14553), and build the installers.
3. On a `v*` tag, a **release job** attaches every installer and
   `SHA256SUMS.txt` to a GitHub Release.

### First push

```bash
cd SITL-APK
git remote add origin https://github.com/Devmangrani/SITL-APK.git
git push -u origin main
```

### Test builds without releasing

**Actions**, **Desktop app**, **Run workflow**. You can type another ArduPilot
branch or tag (for example `Plane-4.6`). The files are under **Artifacts** on
the run page, zipped by GitHub.

### Releasing a new version

```bash
python3 packaging/release.py minor    # or patch
```

It sets the version in [`app/__init__.py`](app/__init__.py), commits, tags
and asks before pushing. About 30 minutes later the release, with all
installers and `SHA256SUMS.txt`, is on the **Releases** page.

## Build on your own computer

You need the ArduPilot build prerequisites
([SITL setup](https://ardupilot.org/dev/docs/SITL-setup-landingpage.html))
and Python 3.12 with Tk (python.org builds include it).

```bash
git clone --recurse-submodules --branch ArduPlane-stable https://github.com/ArduPilot/ardupilot.git
pip install empy==3.3.4 pexpect future dronecan setuptools
bash packaging/build_sitl.sh ardupilot
pip install -r packaging/requirements-build.txt
python packaging/build.py
```

Results land in `dist/release/`. If the built app fails its self-test,
nothing is packaged. On Windows run `build_sitl.sh` from a Cygwin shell, and
install [Inno Setup 6](https://jrsoftware.org/isdl.php) for the `Setup.exe`.

Run from source without packaging: `python sitl_app.py` (or `--headless`).

## Security warnings

The builds are not code-signed, so on first launch:

- **Windows:** "Windows protected your PC", *More info*, *Run anyway*.
- **macOS:** "Apple could not verify...", *System Settings*, *Privacy & Security*, *Open Anyway*.
- **Linux:** no warning.

Signing needs an Apple Developer ID ($99/year) and a Windows code-signing
certificate; it can be added to the workflow later.

## Changing things

- **Version:** `__version__` in `app/__init__.py` (or use `release.py`).
- **Default home or ports:** `DEFAULT_HOME` in `app/sitl.py`, `MASTER` and
  `OUTPUTS` in `app/router.py`.
- **ArduPilot version:** `ARDUPILOT_REF` in the workflow.
- **Icon:** edit `packaging/make_icons.py`, run it (needs Pillow), commit
  `packaging/icons/`.

## License

GPLv3, see [LICENSE](LICENSE) and [NOTICE.md](NOTICE.md). ArduPilot is
GPLv3, so anything shipped with it must be too. GPLv3 lets anyone use, copy
and share the app for free, for any purpose.
