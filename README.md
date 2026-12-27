<div align="center">

<img src="docs/logo.png" width="128" alt="Nimbus logo: a white cloud with the letter n on a blue key">

# Nimbus

**The text expander for Windows, macOS and Linux.**

Type `@@`, press Space, and your email address appears. In any app, like text replacement on iOS.

[![Latest release](https://img.shields.io/github/v/release/lotmik/nimbus?label=release&color=3584e4)](https://github.com/lotmik/nimbus/releases/latest)
[![Build](https://github.com/lotmik/nimbus/actions/workflows/ci.yml/badge.svg?branch=main)](https://github.com/lotmik/nimbus/actions/workflows/ci.yml)
![Platforms: Windows, macOS (beta), Linux](https://img.shields.io/badge/platforms-Windows%20%7C%20macOS%20(beta)%20%7C%20Linux-3584e4)
[![License: MIT](https://img.shields.io/badge/license-MIT-3584e4)](LICENSE)

[**Download**](#download) · [Use](#use) · [Privacy](#privacy) · [Limits](#limits) · [Linux guide](docs/linux.md)

<img src="docs/screenshot.png" width="760" alt="The Nimbus window with a list of rules, and the dialog for editing a rule">

<sub>Nimbus on Linux. On Windows and macOS, the window has the same layout.</sub>

</div>

## What it is good for

- **Email address:** `@@` fills in sign-up and login forms.
- **Address, phone number, IBAN:** enter long details without looking them up.
- **Replies you write often:** `ty` becomes a full thank-you message.
- **Signatures:** `br` becomes your closing line and your name.
- **Characters missing from your keyboard:** `->` becomes →, `--` becomes –.

If you know TextExpander or espanso: Nimbus only replaces text, and you manage your snippets in a small window instead of config files. It is free, open source, and needs no account.

## Download

| System | Download | Requires |
| --- | --- | --- |
| **Windows** | [**Nimbus-Setup.exe**](https://github.com/lotmik/nimbus/releases/latest/download/Nimbus-Setup.exe) | Windows 10 or 11 |
| **macOS** (beta) | [**Nimbus.dmg**](https://github.com/lotmik/nimbus/releases/latest/download/Nimbus.dmg) | macOS 14 or newer, Apple silicon or Intel |
| **Linux** | [**.deb**](https://github.com/lotmik/nimbus/releases/latest/download/nimbus-text.deb) · [**.rpm**](https://github.com/lotmik/nimbus/releases/latest/download/nimbus-text.rpm) · [others](docs/linux.md#install) | Ubuntu 24.04+, Mint 22+, Debian 13+, Fedora |

### Windows

1. Open **Nimbus-Setup.exe**. You need no administrator rights.
2. If Windows says "Windows protected your PC", click **More info**, then **Run anyway**. The message appears because Nimbus has no paid signature.
3. Click **Install**, then **Finish**. Nimbus opens.

If there is no **Run anyway**, Smart App Control is on. It allows no exceptions for single apps, so Nimbus does not run on that computer while it is on.

### macOS (beta)

> [!IMPORTANT]
> The Mac version is a beta. It replaced text correctly in automated tests in Chrome and TextEdit on macOS 15, but nobody has used it on their own Mac yet. Testers are welcome: please [open an issue](https://github.com/lotmik/nimbus/issues/new) and say what works and what does not, with your macOS version and the app you typed in.

1. Open **Nimbus.dmg** and drag **Nimbus** onto **Applications**.
2. Open Nimbus from Applications. macOS blocks it the first time, because Apple has not notarized it. Close the message.
3. Open **System Settings > Privacy & Security**, scroll down, click **Open Anyway** next to Nimbus, and confirm.
4. In the Nimbus window, click **Open Settings** and turn on **Nimbus** in the Accessibility list. macOS requires this for apps that type for you.

After an update, macOS may ask for steps 3 and 4 again. If Nimbus is turned on in the list but does nothing, remove it with **−** and add it again.

### Linux

1. Double-click the downloaded package and click **Install**.
2. Open **Nimbus** from your app menu. If it asks for a restart, restart your computer once.

Terminal commands, Arch, openSUSE and everything else about Linux is in the [Linux guide](docs/linux.md).

## Use

Click **New Rule** (on Linux **+**), enter `omw` as the trigger and `On my way!` as the replacement, and save. Then type `omw` and a space in any app.

- Space, Enter and Tab complete a trigger. So do the marks that end a sentence or clause: `.` `,` `!` `?` `:` `;` `…`. `brb!` becomes "Be right back!" Other symbols do nothing: `brb-` stays as you typed it.
- Triggers are case-sensitive, cannot contain spaces, and only match whole words. `omw` does nothing inside `bromwich`.
- Line breaks are typed as Shift+Enter, so chat apps do not send the message early.

Nimbus keeps running when you close its window, and starts when you log in. On Windows and macOS, the Nimbus icon in the taskbar or menu bar opens the window again, and its menu has **Start at Login** and **Quit**.

### Your rules

All rules are in one file. Copy it to use them on another computer, on any system.

| System | File |
| --- | --- |
| Windows | `%APPDATA%\Nimbus\rules.json` |
| macOS | `~/Library/Application Support/Nimbus/rules.json` |
| Linux | `~/.config/nimbus/rules.json` |

## Privacy

Nimbus has to read your keyboard to notice triggers. It keeps only the current word in memory, never writes it to disk, and has no network code. On Linux, installing Nimbus also changes who may read the keyboard: see [Security on Linux](docs/linux.md#security).

## Limits

- **Windows:** Nimbus does nothing in programs that run as administrator, because Windows shields them from normal programs.
- **macOS:** Nimbus does nothing in password fields, because macOS hides them from other apps. Triggers with accented letters such as `é` may not work yet.
- **Windows and macOS:** Nimbus pauses while you type with a Chinese, Japanese or Korean input method.
- **Linux:** Emoji and other characters that no keyboard layout has do not work in every app. See [Characters](docs/linux.md#characters).

## Uninstall

- **Windows:** Open **Settings > Apps > Installed apps** and uninstall Nimbus.
- **macOS:** Turn off **Start at Login** in the Nimbus menu, quit Nimbus, and move it to the trash.
- **Linux:** See the [Linux guide](docs/linux.md#uninstall).

Your rules stay on your computer until you delete the file yourself.

## Development

Nimbus is written in Python. The rules are shared by all systems. The Linux version uses GTK, and `src/nimbus/desktop` has the Windows and macOS version, which uses Qt.

```bash
make test
```

Build the Windows or macOS installer on the system it is for:

```bash
pip install -r packaging/desktop/requirements.txt
python packaging/desktop/build.py
```

`tests/check_desktop.py` types into a browser and an editor while Nimbus runs. It replaces your rules, so run it only on a test machine. The Linux checks are in the [Linux guide](docs/linux.md#development).

Found a bug or missing something? [Open an issue](https://github.com/lotmik/nimbus/issues).

## License

[MIT](LICENSE)
