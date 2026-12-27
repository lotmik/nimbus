<div align="center">

<img src="docs/logo.png" width="128" alt="Nimbus logo: a white cloud with the letter n on a blue key">

# Nimbus

**Text expander for Linux. Like text replacement on iOS.**

Type `@@`, press Space, and your email address appears. In any app.

[![Latest release](https://img.shields.io/github/v/release/lotmik/nimbus?label=release&color=3584e4)](https://github.com/lotmik/nimbus/releases/latest)
[![Build](https://github.com/lotmik/nimbus/actions/workflows/ci.yml/badge.svg?branch=main)](https://github.com/lotmik/nimbus/actions/workflows/ci.yml)
[![License: MIT](https://img.shields.io/badge/license-MIT-3584e4)](LICENSE)
![Wayland and X11](https://img.shields.io/badge/Wayland%20%2B%20X11-supported-3584e4)

[**Install**](#install) · [Use](#use) · [Desktops](#desktops) · [Privacy](#privacy-and-security)

<img src="docs/screenshot.png" width="760" alt="The Nimbus window with a list of rules, and the dialog for editing a rule">

</div>

## What it is good for

- **Email address:** `@@` fills in sign-up and login forms.
- **Address, phone number, IBAN:** enter long details without looking them up.
- **Replies you write often:** `ty` becomes a full thank-you message.
- **Signatures:** `br` becomes your closing line and your name.
- **Characters missing from your keyboard:** `->` becomes →, `--` becomes –.
- **Autocorrect for your own typos:** `teh` becomes "the".

If you know TextExpander or espanso: Nimbus only replaces text, and you manage your snippets in a small window instead of config files.

## Install

### 1. Install the package

**Ubuntu, Linux Mint, Debian, Fedora:** download the file, double-click it, and click **Install**. No terminal needed.

| Your system | Download |
| --- | --- |
| Ubuntu 24.04+, Linux Mint 22+, Debian 13+ | [**nimbus-text.deb**](https://github.com/lotmik/nimbus/releases/latest/download/nimbus-text.deb) |
| Fedora | [**nimbus-text.rpm**](https://github.com/lotmik/nimbus/releases/latest/download/nimbus-text.rpm) |

Your system may warn you that the package comes from outside its own software store. That is expected.

<details>
<summary><b>Arch, Manjaro, openSUSE, or double-clicking does not work</b></summary>

<br>

Open a terminal and paste the command for your system. It downloads and installs Nimbus.

**Ubuntu, Linux Mint, Debian**

```bash
wget -O /tmp/nimbus-text.deb https://github.com/lotmik/nimbus/releases/latest/download/nimbus-text.deb && sudo apt install /tmp/nimbus-text.deb
```

**Fedora**

```bash
sudo dnf install https://github.com/lotmik/nimbus/releases/latest/download/nimbus-text.rpm
```

**openSUSE Tumbleweed**

```bash
sudo zypper install --allow-unsigned-rpm https://github.com/lotmik/nimbus/releases/latest/download/nimbus-text.rpm
```

**Arch, Manjaro, EndeavourOS**

```bash
curl -Lo /tmp/nimbus-text.pkg.tar.zst https://github.com/lotmik/nimbus/releases/latest/download/nimbus-text.pkg.tar.zst && sudo pacman -U /tmp/nimbus-text.pkg.tar.zst
```

**Any other distribution** with systemd, Python 3.11, PyGObject, GTK 4, libadwaita 1.5 and libxkbcommon

```bash
git clone https://github.com/lotmik/nimbus && cd nimbus && sudo make install activate
```

</details>

### 2. Open Nimbus once

Open **Nimbus** from your app menu. From now on it runs in the background and starts at every login. If the window asks for a restart, restart your computer once.

### 3. Try it

Click **+**, enter `omw` as the trigger and `On my way!` as the replacement, and click **Add**. Then type `omw` and a space anywhere.

## Use

- Space, Enter, Tab, a full stop or a comma completes a trigger. `brb.` becomes "Be right back." Other symbols do nothing: `brb!` stays as you typed it.
- Triggers are case-sensitive, cannot contain spaces, and only match whole words. `omw` does nothing inside `bromwich`.
- Line breaks are typed as Shift+Enter, so chat apps do not send the message early.

Your rules are stored in `~/.config/nimbus/rules.json`. Copy that file to move them to another computer.

## Desktops

| Desktop | Keyboard layout |
| --- | --- |
| GNOME | Follows the active layout |
| KDE Plasma | Follows the active layout |
| Xfce, Cinnamon, MATE and others on X11 | Follows the active layout |
| Sway, Hyprland and other Wayland desktops | Uses the system layout from `localectl` |

Nimbus is developed and tested on GNOME. Support for the other desktops is new, so please [report](https://github.com/lotmik/nimbus/issues) what does not work.

If Nimbus types wrong characters, set your layout in `~/.config/nimbus/settings.json`:

```json
{
  "enabled": true,
  "layouts": ["de"]
}
```

Add a variant with a plus sign, as in `"us+intl"`.

## Limits

- Characters that none of your keyboard layouts has, such as emoji, are entered with Ctrl+Shift+U. That works in GTK apps and with IBus, but not everywhere.
- Nimbus cannot run as a Flatpak, because it needs direct access to the keyboard.

## Privacy and security

Nimbus has to read your keyboard to notice triggers. It keeps only the current word in memory, never writes it to disk, and has no network code. It pauses while another user's session is on screen.

The package installs a [udev rule](data/70-nimbus.rules) that lets the logged-in user read keyboards directly. This means that other programs running under your account could read them too, which Wayland normally prevents. Do not install Nimbus if that is a problem for you.

## Remove

First stop the background service:

```bash
systemctl --user disable --now io.github.lotmik.Nimbus.service
```

Then remove the package `nimbus-text`, for example with `sudo apt remove nimbus-text` or `sudo dnf remove nimbus-text`. If you installed from source, run `sudo make uninstall`. Your rules stay in `~/.config/nimbus`.

## Development

```bash
make test
PYTHONPATH=src python3 tests/check_virtual_input.py
```

The second command types through virtual keyboards and checks the result. It needs the udev rule, and nothing it types reaches your desktop.

## License

[MIT](LICENSE)
