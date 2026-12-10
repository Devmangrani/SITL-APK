# License and notices

SITL Simulator is free software under the **GNU General Public License,
version 3** (GPLv3), in [LICENSE](LICENSE).

That means anyone may use it, copy it, share it and change it, for free and
for any purpose, including commercial use. If you share a copy, changed or
not, keep this license with it and offer the source code.

## Why it has a license

The app bundles **ArduPilot ArduPlane SITL**, which is GPLv3 software by the
ArduPilot Dev Team (https://ardupilot.org). GPLv3 requires that anything
distributed with it stays under the same license. A package with no license
at all would legally give nobody permission to use or share it; GPLv3 is
what makes it free for everyone.

## Source code

- This app: https://github.com/Devmangrani/SITL-APK
- ArduPilot: https://github.com/ArduPilot/ardupilot. The exact commit
  used is in `sitl/ardupilot-version.txt` inside every package, and
  ArduPilot's own license is beside it as `sitl/ArduPilot-LICENSE.txt`.
- On Windows the SITL program is built with Cygwin; its runtime DLLs
  (`cyg*.dll`) are under the LGPLv3 with the Cygwin linking exception.
  Source: https://cygwin.com

The MAVLink router in `app/router.py` is written for this app and does not
use MAVProxy or pymavlink code.

"ArduPilot" is a trademark of the ArduPilot project. This app is not an
official ArduPilot product.
