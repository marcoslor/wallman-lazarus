#!/usr/bin/env python3
"""WallMan live-wallpaper APK port: build every pack, write ported/manifest.json.

Usage (from any directory)::

    python3 -I scripts/port-apks/port_all.py
    python3 -I scripts/port-apks/port_all.py --check-only
    python3 -I scripts/port-apks/port_all.py --packs P1,P6_EXT
    python3 -I scripts/port-apks/port_all.py --keep-work --no-sign

Exit code 0 only when every selected pack passes every count assertion and every
PORTING_SPEC.md §A2 verification step.
"""

from __future__ import annotations

import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

import common  # noqa: E402
import port_group1  # noqa: E402
import port_group2  # noqa: E402

PACKS = port_group1.PACKS + port_group2.PACKS

if __name__ == "__main__":
    raise SystemExit(common.run_cli(PACKS, sys.argv[1:], "port_all.py"))
