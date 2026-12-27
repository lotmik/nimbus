# Nimbus: text expander for Linux

Nimbus brings the text replacement from iOS to Linux. Type a short trigger, press Space, and the full text appears. It works across apps on Wayland and X11, because Nimbus types the text like a keyboard.

If you know TextExpander or espanso: Nimbus only replaces text, and you manage your snippets in a small GNOME-style window instead of config files.

| You type | You get |
| --- | --- |
| `@@` + Space | jane.doe@example.com |
| `omw` + Enter | On my way! |
| `addr` + Tab | your address, on several lines |

![The Nimbus window with a list of rules, and the dialog for editing a rule](docs/screenshot.png)

## What it is good for

- **Email address:** `@@` fills in sign-up and login forms.
- **Address, phone number, IBAN:** enter long details without looking them up.
- **Replies you write often:** `ty` becomes a full thank-you message.
- **Signatures:** `br` becomes your closing line and your name.
- **Characters missing from your keyboard:** `->` becomes →, `--` becomes –.
- **Autocorrect for your own typos:** `teh` becomes "the".

## Install

Download the package for your distribution from the [latest release](https://github.com/lotmik/nimbus/releases/latest), then run the command in the download folder.

**Ubuntu 24.04+, Debian 13+, Linux Mint 22+, Pop!_OS 24.04+**

```bash
sudo apt install ./nimbus-text.deb
```

**Fedora**

```bash
sudo dnf install ./nimbus-text.rpm
```

**openSUSE Tumbleweed**

```bash
sudo zypper install --allow-unsigned-rpm ./nimbus-text.rpm
```

**Arch, Manjaro, EndeavourOS**

```bash
sudo pacman -U nimbus-text.pkg.tar.zst
```

**Other distributions** need systemd, Python 3.11, PyGObject, GTK 4, libadwaita 1.5 and libxkbcommon:

```bash
git clone https://github.com/lotmik/nimbus
cd nimbus
sudo make install activate
```

Then open **Nimbus** from your app menu. This also starts the background service, now and at every login. If the window asks for a restart, the keyboard permissions are not active yet.

## Use

Click **+**, enter a trigger and its replacement, and save. The rule works immediately.

- Space, Enter and Tab complete a trigger. So does punctuation: `brb.` becomes "Be right back."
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

Turn off the service, then remove the `nimbus-text` package with your package manager, or run `sudo make uninstall`.

```bash
systemctl --user disable --now io.github.lotmik.Nimbus.service
```

## Development

```bash
make test
PYTHONPATH=src python3 tests/check_virtual_input.py
```

The second command types through virtual keyboards and checks the result. It needs the udev rule, and nothing it types reaches your desktop.

## License

[MIT](LICENSE)
