# Nimbus on Linux

Everything that is specific to Linux. For what Nimbus does and how to use it, see the [README](../README.md).

[Install](#install) · [Desktops](#desktops) · [Keyboard layout](#keyboard-layout) · [Characters](#characters) · [Security](#security) · [Uninstall](#uninstall) · [Development](#development)

## Install

**Ubuntu 24.04+, Linux Mint 22+, Debian 13+, Fedora:** download [nimbus-text.deb](https://github.com/lotmik/nimbus/releases/latest/download/nimbus-text.deb) or, for Fedora, [nimbus-text.rpm](https://github.com/lotmik/nimbus/releases/latest/download/nimbus-text.rpm). Double-click it and click **Install**. Your system may warn you that the package comes from outside its own software store. That is expected.

If double-clicking does not work, or for other distributions, paste the command for your system into a terminal. It downloads and installs Nimbus.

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

Then open **Nimbus** once from your app menu. From now on it runs in the background and starts at every login. If the window asks for a restart, restart your computer once.

Nimbus cannot run as a Flatpak, because it needs direct access to the keyboard.

## Desktops

Nimbus works on Wayland and X11.

| Desktop | Keyboard layout |
| --- | --- |
| GNOME | Follows the active layout |
| KDE Plasma | Follows the active layout |
| Xfce, Cinnamon, MATE and others on X11 | Follows the active layout |
| Sway, Hyprland and other Wayland desktops | Uses the system layout from `localectl` |

Nimbus is developed and tested on GNOME. Support for the other desktops is new, so please [report](https://github.com/lotmik/nimbus/issues) what does not work.

## Keyboard layout

If Nimbus types wrong characters, set your layout in `~/.config/nimbus/settings.json`:

```json
{
  "enabled": true,
  "layouts": ["de"]
}
```

Add a variant with a plus sign, as in `"us+intl"`.

## Characters

Characters that none of your keyboard layouts has, such as emoji, are entered with Ctrl+Shift+U. That works in GTK apps and with IBus, but not everywhere.

## Security

The package installs a [udev rule](../data/70-nimbus.rules) that lets the logged-in user read keyboards directly. This means that other programs running under your account could read them too, which Wayland normally prevents. Do not install Nimbus if that is a problem for you.

Nimbus pauses while another user's session is on screen.

## Uninstall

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
