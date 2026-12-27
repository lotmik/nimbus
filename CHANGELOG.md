# Changelog

The [GitHub releases](https://github.com/lotmik/nimbus/releases) are filled from this file. Versions follow [Semantic Versioning](https://semver.org).

## 1.0.4 (2026-12-27)

### Changed

- Only Space, Enter, Tab, a full stop or a comma completes a trigger. Other symbols, such as `!`, `?`, `:` or `)`, no longer do. `omw!` now stays as you typed it.

## 1.0.3 (2026-12-27)

### Fixed

- The letter in the app icon is centered, and the cloud is symmetrical.

## 1.0.2 (2026-12-27)

### Changed

- The app icon is redrawn with a new letter and flat colors.

## 1.0.1 (2026-12-27)

### Changed

- New app icon: the letter n in a cloud, on a blue key.

## 1.0.0 (2026-12-27)

First public release.

### Added

- Text replacement in any app: type a trigger, then Space, Enter, Tab or punctuation, and Nimbus types the saved text.
- Triggers made of any characters except spaces, and replacements with several lines.
- A window to add, edit and delete rules, with undo, and a switch to pause all replacements.
- Wayland and X11 support. Nimbus follows the active keyboard layout on GNOME, KDE Plasma and X11 desktops.
- Packages for Ubuntu, Debian, Fedora, openSUSE Tumbleweed and Arch Linux.

### Known limitations

- Emoji and other characters outside your keyboard layouts only work in apps that accept Ctrl+Shift+U.
- KDE Plasma, Sway and Hyprland have not been tested on a real desktop yet.
