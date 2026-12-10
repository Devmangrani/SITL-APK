"""Build the desktop app and its installer for the OS this runs on.

    python packaging/build.py

Needs packaging/sitl/ filled by packaging/build_sitl.sh (CI does this).
Results land in dist/release/.
"""

import platform
import shutil
import subprocess
import sys
import tarfile
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))
from app import APP_NAME, __version__  # noqa: E402

PACK = ROOT / "packaging"
DIST = ROOT / "dist"
RELEASE = DIST / "release"
FILE_BASE = f"SITLSimulator-{__version__}"


def run(*cmd, **kw):
    print("+", " ".join(str(c) for c in cmd))
    subprocess.run([str(c) for c in cmd], check=True, **kw)


def check_sitl():
    exe = "arduplane.exe" if sys.platform == "win32" else "arduplane"
    missing = [n for n in (exe, "plane.parm") if not (PACK / "sitl" / n).exists()]
    if missing:
        sys.exit(f"packaging/sitl is missing {', '.join(missing)}; run packaging/build_sitl.sh first")
    (PACK / "sitl" / exe).chmod(0o755)


def built_program():
    if sys.platform == "darwin":
        return DIST / f"{APP_NAME}.app" / "Contents" / "MacOS" / APP_NAME
    return DIST / APP_NAME / (APP_NAME + (".exe" if sys.platform == "win32" else ""))


def package_windows():
    folder = DIST / APP_NAME
    shutil.make_archive(str(RELEASE / f"{FILE_BASE}-Windows-Portable"), "zip", DIST, APP_NAME)
    iscc = shutil.which("iscc") or next(
        (p for p in (Path(r"C:\Program Files (x86)\Inno Setup 6\ISCC.exe"),
                     Path(r"C:\Program Files\Inno Setup 6\ISCC.exe")) if p.exists()), None)
    if not iscc:
        print("Inno Setup not found, skipping Setup.exe")
        return
    run(iscc, f"/DAppVersion={__version__}", f"/DSourceDir={folder}",
        f"/DOutputDir={RELEASE}", f"/DOutputName={FILE_BASE}-Windows-Setup",
        PACK / "windows" / "installer.iss")


def package_macos():
    kind = "AppleSilicon" if platform.machine() == "arm64" else "Intel"
    stage = DIST / "dmg"
    shutil.rmtree(stage, ignore_errors=True)
    stage.mkdir()
    run("ditto", DIST / f"{APP_NAME}.app", stage / f"{APP_NAME}.app")
    (stage / "Applications").symlink_to("/Applications")
    shutil.copy(ROOT / "HOW-TO-INSTALL.txt", stage)
    run("hdiutil", "create", "-volname", APP_NAME, "-srcfolder", stage, "-ov",
        "-format", "UDZO", RELEASE / f"{FILE_BASE}-macOS-{kind}.dmg")


def package_linux():
    name = f"{FILE_BASE}-Linux-{platform.machine()}"
    with tarfile.open(RELEASE / f"{name}.tar.gz", "w:gz") as tar:
        tar.add(DIST / APP_NAME, f"{name}/{APP_NAME}")
        tar.add(PACK / "linux" / "install.sh", f"{name}/install.sh")
        tar.add(PACK / "icons" / "icon.png", f"{name}/icon.png")
        tar.add(ROOT / "HOW-TO-INSTALL.txt", f"{name}/HOW-TO-INSTALL.txt")


def main():
    check_sitl()
    shutil.rmtree(DIST, ignore_errors=True)
    run(sys.executable, "-m", "PyInstaller", "--noconfirm", "--clean",
        "--distpath", DIST, "--workpath", ROOT / "build", PACK / "sitl_app.spec")

    run(built_program(), "--self-test")
    RELEASE.mkdir(parents=True)
    if sys.platform == "win32":
        package_windows()
    elif sys.platform == "darwin":
        package_macos()
    else:
        package_linux()
    for f in sorted(RELEASE.iterdir()):
        print(f"{f.name}  {f.stat().st_size // (1024 * 1024)} MB")


if __name__ == "__main__":
    main()
