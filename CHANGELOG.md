# Changelog

The [GitHub releases](https://github.com/lotmik/nimbus/releases) are filled from this file. Versions follow [Semantic Versioning](https://semver.org).

## 1.1.2 (2026-12-27)

### Added

- **Linux:** Nimbus has a full page in software centers, with a detailed description and new screenshots.
- **Linux:** build files for Fedora COPR and the openSUSE Build Service.

## 1.1.1 (2026-12-27)

### Changed

- `!`, `?`, `:`, `;` and `…` complete a trigger again, like a full stop and a comma. `brb!` becomes "Be right back!". Other symbols, such as `-`, `/` or `)`, still do nothing.

## 1.1.0 (2026-12-27)

Nimbus now runs on Windows and, as a beta, on macOS.

### Added

- **Windows 10 and 11:** an installer that needs no administrator rights. Nimbus runs in the taskbar and starts when you log in.
- **macOS 14 and newer (beta):** one app for Apple silicon and Intel that lives in the menu bar.
- Rules use the same file format on every system, so you can copy them from one computer to another.

### Changed

- The README covers all systems. Everything specific to Linux is in the [Linux guide](https://github.com/lotmik/nimbus/blob/main/docs/linux.md).

### Known limitations

- **macOS is a beta.** Replacing text worked in automated tests in Chrome and TextEdit on macOS 15, but nobody has used it on their own Mac yet. Please [report](https://github.com/lotmik/nimbus/issues/new) what works and what does not.
- **macOS:** triggers with accented letters typed with a dead key did not work in the tests. If you click elsewhere in the middle of a word, Nimbus may still count the letters typed before.
- Neither app has a paid signature, so Windows and macOS warn you at the first start. The [README](https://github.com/lotmik/nimbus#download) shows how to continue.
- **Windows:** Nimbus does nothing in programs that run as administrator.
- **Windows and macOS:** Nimbus pauses while you type with a Chinese, Japanese or Korean input method.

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
