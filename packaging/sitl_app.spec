# PyInstaller spec for the desktop app. Build with: python packaging/build.py
import sys
from pathlib import Path

ROOT = Path(SPECPATH).parent
sys.path.insert(0, str(ROOT))
from app import APP_NAME, __version__  # noqa: E402

BUNDLE_ID = "io.github.devmangrani.sitl-simulator"
SITL = ROOT / "packaging" / "sitl"
ICONS = ROOT / "packaging" / "icons"

# The SITL program and its Cygwin DLLs go in as binaries (kept executable,
# signed with the app on macOS); the rest as plain data.
binaries, datas = [], []
for f in sorted(SITL.iterdir()):
    if f.name in ("arduplane", "arduplane.exe") or f.suffix == ".dll":
        binaries.append((str(f), "sitl"))
    elif not f.name.startswith("."):
        datas.append((str(f), "sitl"))
for doc in ("LICENSE", "NOTICE.md", "HOW-TO-INSTALL.txt"):
    datas.append((str(ROOT / doc), "."))

a = Analysis([str(ROOT / "sitl_app.py")], pathex=[str(ROOT)], binaries=binaries,
             datas=datas, excludes=["unittest", "pydoc", "pdb"])
pyz = PYZ(a.pure)

icon = {"win32": str(ICONS / "icon.ico"), "darwin": str(ICONS / "icon.icns")}.get(sys.platform)
exe = EXE(pyz, a.scripts, [], exclude_binaries=True, name=APP_NAME,
          console=False, upx=False, icon=icon)
coll = COLLECT(exe, a.binaries, a.datas, upx=False, name=APP_NAME)

if sys.platform == "darwin":
    app = BUNDLE(coll, name=f"{APP_NAME}.app", icon=icon, bundle_identifier=BUNDLE_ID,
                 version=__version__,
                 info_plist={"CFBundleShortVersionString": __version__,
                             "CFBundleVersion": __version__,
                             "NSHighResolutionCapable": True,
                             "LSMinimumSystemVersion": "12.0"})
