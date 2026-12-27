<div align="center">

<img src="docs/logo.png" width="128" alt="Nimbus logo: a white cloud with the letter n on a blue key">

# Nimbus

**An iOS-style text expander for Windows and Linux.**

Type `@@`, press Space, and your email address appears. In any app, like text replacement on iOS, iPadOS, or MacOS.

[![Latest release](https://img.shields.io/github/v/release/lotmik/nimbus?label=release&color=3584e4)](https://github.com/lotmik/nimbus/releases/latest)
[![Build](https://github.com/lotmik/nimbus/actions/workflows/ci.yml/badge.svg?branch=main)](https://github.com/lotmik/nimbus/actions/workflows/ci.yml)
![Platforms: Windows, Linux](https://img.shields.io/badge/platforms-Windows%20%7C%20Linux-3584e4)
[![License: MIT](https://img.shields.io/badge/license-MIT-3584e4)](LICENSE)

[**Download**](#download) · [Use](#use) · [Compare](#compared-with-other-apps) · [Privacy](#privacy) · [Limits](#limits)

<img src="docs/screenshot.png" width="760" alt="The Nimbus window with a list of rules, and the dialog for editing a rule">

</div>

## What it is good for

- **Email address:** `@@` fills in sign-up and login forms.
- **Address, phone number, IBAN:** enter long details without looking them up.
- **Replies you write often:** `ty` becomes a full thank-you message.
- **Signatures:** `br` becomes your closing line and your name.
- **Characters missing from your keyboard:** `->` becomes →, `--` becomes –.

## Download

| System | Download | Requires |
| --- | --- | --- |
| **Windows** | [**Nimbus-Setup.exe**](https://github.com/lotmik/nimbus/releases/latest/download/Nimbus-Setup.exe) | Windows 10 or 11 |
| **Linux** | [**.deb**](https://github.com/lotmik/nimbus/releases/latest/download/nimbus-text.deb) · [**.rpm**](https://github.com/lotmik/nimbus/releases/latest/download/nimbus-text.rpm) · [others](docs/linux.md#install) | Ubuntu 24.04+, Mint 22+, Debian 13+, Fedora |

### Windows

1. Open **Nimbus-Setup.exe**. You need no administrator rights.
2. If Windows says "Windows protected your PC", click **More info**, then **Run anyway**. The message appears because Nimbus has no paid signature.
3. Click **Install**, then **Finish**. Nimbus opens.

If there is no **Run anyway**, Smart App Control is on. It allows no exceptions for single apps, so Nimbus does not run on that computer while it is on.

### Linux

1. Double-click the downloaded package and click **Install**.
2. Open **Nimbus** from your app menu. If it asks for a restart, restart your computer once.

Terminal commands, Arch, openSUSE and everything else about Linux is in the [Linux guide](docs/linux.md).

## Use

Click **New Rule** (on Linux **+**), enter `omw` as the trigger and `On my way!` as the replacement, and save. Then type `omw` and a space in any app.

- Space, Enter and Tab complete a trigger. So do the marks that end a sentence or clause: `.` `,` `!` `?` `:` `;` `…`. `brb!` becomes "Be right back!" Other symbols do nothing: `brb-` stays as you typed it.
- Triggers are case-sensitive, cannot contain spaces, and only match whole words. `omw` does nothing inside `bromwich`.
- Line breaks are typed as Shift+Enter, so chat apps do not send the message early.

Nimbus keeps running when you close its window, and starts when you log in. On Windows, the Nimbus icon in the taskbar opens the window again, and its menu has **Start at Login** and **Quit**.

### Your rules

All rules are in one file. Copy it to use them on another computer, on any system.

| System | File |
| --- | --- |
| Windows | `%APPDATA%\Nimbus\rules.json` |
| Linux | `~/.config/nimbus/rules.json` |

## Compared with other apps

Nimbus only replaces text. You manage your rules in a small window, and there is no account. If you need more than that, another app may suit you better:

| | **Nimbus** | [espanso](https://espanso.org) | [AutoKey](https://github.com/autokey/autokey) | [Beeftext](https://beeftext.org) | [TextExpander](https://textexpander.com) |
| --- | :---: | :---: | :---: | :---: | :---: |
| **Price** | Free | Free | Free | Free | 5 snippets free, then from $5 a month, billed yearly |
| **Open source** | ✓ | ✓ | ✓ | ✓ | – |
| **Windows** | ✓ | ✓ | – | ✓ | ✓ |
| **Linux** | ✓ | ✓ | ✓ | – | – |
| **Linux with Wayland** | ✓ | Experimental | Beta | – | – |
| **Edit snippets in a window** | ✓ | –, text files | ✓ | ✓ | ✓ |
| **Works without an account** | ✓ | ✓ | ✓ | ✓ | – |
| **Insert the date** | – | ✓ | ✓ | ✓ | ✓ |
| **Run scripts** | – | ✓ | ✓ | ✓ | ✓ |
| **Also runs on** | – | macOS | – | – | macOS, iOS, Android |

As of December 2026, according to each project. Beeftext is in [maintenance mode](https://github.com/xmichelo/Beeftext/wiki/Beeftext-is-now-in-maintenance-mode): it gets fixes, but no new features.

## Privacy

Nimbus has to read your keyboard to notice triggers. It keeps only the current word in memory, never writes it to disk, and has no network code. On Linux, installing Nimbus also changes who may read the keyboard: see [Security on Linux](docs/linux.md#security).

## Limits

- **Windows:** Nimbus does nothing in programs that run as administrator, because Windows shields them from normal programs.
- **Windows:** Nimbus pauses while you type with a Chinese, Japanese or Korean input method.
- **Linux:** Emoji and other characters that no keyboard layout has do not work in every app. See [Characters](docs/linux.md#characters).

## Uninstall

- **Windows:** Open **Settings > Apps > Installed apps** and uninstall Nimbus.
- **Linux:** See the [Linux guide](docs/linux.md#uninstall).

Your rules stay on your computer until you delete the file yourself.

## Development

Nimbus is written in Python. Both systems share the code for the rules. The Linux version uses GTK, and `src/nimbus/desktop` has the Windows version, which uses Qt.

```bash
make test
```

Build the Windows installer on Windows:

```bash
pip install -r packaging/desktop/requirements.txt
python packaging/desktop/build.py
```

`tests/check_desktop.py` types into a browser and an editor while Nimbus runs. It replaces your rules, so run it only on a test machine. The Linux checks are in the [Linux guide](docs/linux.md#development).

Found a bug or missing something? [Open an issue](https://github.com/lotmik/nimbus/issues).

## License

[MIT](LICENSE)
