Name:           nimbus-text
Version:        0
Release:        1%{?dist}
Summary:        Text expander that works like text replacement on iOS
License:        MIT
URL:            https://github.com/lotmik/nimbus
Source0:        %{name}-%{version}.tar.gz
BuildArch:      noarch

BuildRequires:  desktop-file-utils
BuildRequires:  make
BuildRequires:  python3
BuildRequires:  python3-gobject
BuildRequires:  systemd-rpm-macros
BuildRequires:  xkeyboard-config
%if 0%{?suse_version}
BuildRequires:  AppStream
BuildRequires:  libxkbcommon0
%else
BuildRequires:  appstream
BuildRequires:  libxkbcommon
%endif

Requires:       hicolor-icon-theme
Requires:       python3 >= 3.11
Requires:       python3-gobject
Requires:       systemd
Requires:       udev
%if 0%{?suse_version}
Requires:       libxkbcommon0
Requires:       typelib-1_0-Adw-1 >= 1.5
Requires:       typelib-1_0-Gtk-4_0
%else
Requires:       gtk4
Requires:       libadwaita >= 1.5
Requires:       libxkbcommon
%endif
Recommends:     setxkbmap

%description
Nimbus replaces short triggers with longer text in any app. Type @@ and press
Space, and your email address appears. It works like text replacement on iOS:
you manage your snippets in a small window instead of config files.

Nimbus reads the keyboard to notice triggers. For that, this package installs a
udev rule that lets the logged-in user read keyboards directly, which also
applies to other programs running under that account.

%prep
%autosetup

%build
# Nothing to compile.

%install
make install DESTDIR=%{buildroot} PREFIX=%{_prefix} UNITDIR=%{_userunitdir} \
    UDEVDIR=%{_udevrulesdir} MODULESDIR=%{_modulesloaddir}

%check
make test
desktop-file-validate %{buildroot}%{_datadir}/applications/io.github.lotmik.Nimbus.desktop
appstreamcli validate --no-net %{buildroot}%{_datadir}/metainfo/io.github.lotmik.Nimbus.metainfo.xml

%post
modprobe uinput 2>/dev/null || true
if command -v udevadm >/dev/null 2>&1; then
    udevadm control --reload 2>/dev/null || true
    udevadm trigger --subsystem-match=input --subsystem-match=misc 2>/dev/null || true
fi

%files
%license LICENSE
%doc README.md
%{_bindir}/nimbus
%{_prefix}/lib/nimbus/
%{_userunitdir}/io.github.lotmik.Nimbus.service
%{_udevrulesdir}/70-nimbus.rules
%{_modulesloaddir}/nimbus.conf
%{_datadir}/applications/io.github.lotmik.Nimbus.desktop
%{_datadir}/icons/hicolor/scalable/apps/io.github.lotmik.Nimbus.svg
%{_datadir}/metainfo/io.github.lotmik.Nimbus.metainfo.xml
