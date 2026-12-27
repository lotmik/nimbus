#!/bin/sh
# Print the notes for one version: its section in CHANGELOG.md, then a table of
# the given release files. Usage: release-notes.sh VERSION [FILE...]
set -eu
version=$1
shift
notes=$(awk -v version="$version" '
    /^## / { found = ($2 == version); next }
    found
' CHANGELOG.md)
if [ -z "$notes" ]; then
    echo "CHANGELOG.md has no section for $version" >&2
    exit 1
fi
previous=$(awk -v version="$version" '
    /^## / { if (found) { print $2; exit } found = ($2 == version) }
' CHANGELOG.md)
printf '%s\n\n' "$notes" | sed '/./,$!d'
cat <<EOF
### Downloads

| System | File |
| --- | --- |
EOF
for file in "$@"; do
    case ${file##*/} in
        Nimbus-Setup.exe) system="Windows 10 and 11" ;;
        Nimbus.dmg) system="macOS 14 and newer (beta)" ;;
        *.deb) system="Ubuntu 24.04+, Linux Mint 22+, Debian 13+" ;;
        *.rpm) system="Fedora, openSUSE Tumbleweed" ;;
        *.pkg.tar.zst) system="Arch, Manjaro, EndeavourOS" ;;
        *) continue ;;
    esac
    printf '| %s | `%s` |\n' "$system" "${file##*/}"
done
case " $* " in
    *Nimbus.dmg*) ;;
    *) echo "| macOS 14 and newer (beta) | follows shortly |" ;;
esac
cat <<EOF

See the [installation guide](https://github.com/lotmik/nimbus#download). \`SHA256SUMS\` contains the checksums.
EOF
if [ -n "$previous" ]; then
    printf '\n**Full changelog:** https://github.com/lotmik/nimbus/compare/v%s...v%s\n' "$previous" "$version"
fi
