from __future__ import annotations

import argparse
import sys

from nimbus import __version__


def main() -> int:
    if sys.platform in ("win32", "darwin"):
        from nimbus.desktop.app import run_app as run_desktop_app

        return run_desktop_app()
    parser = argparse.ArgumentParser(
        prog="nimbus", description="iOS-style text replacement"
    )
    parser.add_argument("--version", action="version", version=__version__)
    parser.add_argument(
        "mode",
        nargs="?",
        default="app",
        choices=["app", "service", "devices"],
        help="open the app (default), run the background service, "
        "or list the keyboards Nimbus uses",
    )
    mode = parser.parse_args().mode
    if mode == "service":
        from nimbus.features.backend.service import run_service

        return run_service()
    if mode == "devices":
        from nimbus.features.backend.linux_input import keyboard_devices

        for device in keyboard_devices():
            print(f"{device.path}\t{device.name}")
        return 0
    from nimbus.app import run_app

    return run_app()


if __name__ == "__main__":
    try:
        raise SystemExit(main())
    except RuntimeError as error:
        print(f"nimbus: {error}", file=sys.stderr)
        raise SystemExit(1) from error
