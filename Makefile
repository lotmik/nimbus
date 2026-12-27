VERSION := $(shell sed -n 's/^__version__ = "\(.*\)"/\1/p' src/nimbus/__init__.py)
APP_ID = io.github.lotmik.Nimbus

DESTDIR ?=
PREFIX ?= /usr/local
BINDIR ?= $(PREFIX)/bin
LIBDIR ?= $(PREFIX)/lib/nimbus
DATADIR ?= $(PREFIX)/share
UNITDIR ?= $(PREFIX)/lib/systemd/user
UDEVDIR ?= /etc/udev/rules.d
MODULESDIR ?= /etc/modules-load.d

NFPM ?= nfpm
SOURCES := $(patsubst src/%,%,$(shell find src/nimbus -name '*.py' -not -path '*/desktop/*'))

.PHONY: install install-app install-system activate uninstall test packages clean

install: install-app install-system

# Everything that needs no root rights when PREFIX is in the home folder.
install-app:
	for file in $(SOURCES); do install -Dm644 "src/$$file" "$(DESTDIR)$(LIBDIR)/$$file" || exit 1; done
	mkdir -p "$(DESTDIR)$(BINDIR)" "$(DESTDIR)$(UNITDIR)"
	sed 's|@LIBDIR@|$(LIBDIR)|' data/nimbus.in > "$(DESTDIR)$(BINDIR)/nimbus"
	chmod 755 "$(DESTDIR)$(BINDIR)/nimbus"
	sed 's|@BINDIR@|$(BINDIR)|' data/$(APP_ID).service.in > "$(DESTDIR)$(UNITDIR)/$(APP_ID).service"
	install -Dm644 data/$(APP_ID).desktop "$(DESTDIR)$(DATADIR)/applications/$(APP_ID).desktop"
	install -Dm644 data/$(APP_ID).metainfo.xml "$(DESTDIR)$(DATADIR)/metainfo/$(APP_ID).metainfo.xml"
	install -Dm644 data/$(APP_ID).svg "$(DESTDIR)$(DATADIR)/icons/hicolor/scalable/apps/$(APP_ID).svg"

install-system:
	install -Dm644 data/70-nimbus.rules "$(DESTDIR)$(UDEVDIR)/70-nimbus.rules"
	install -Dm644 data/nimbus-modules.conf "$(DESTDIR)$(MODULESDIR)/nimbus.conf"

# Apply the keyboard permissions without a restart.
activate:
	sh packaging/postinstall.sh

uninstall:
	rm -rf "$(DESTDIR)$(LIBDIR)"
	rm -f "$(DESTDIR)$(BINDIR)/nimbus" \
		"$(DESTDIR)$(UNITDIR)/$(APP_ID).service" \
		"$(DESTDIR)$(DATADIR)/applications/$(APP_ID).desktop" \
		"$(DESTDIR)$(DATADIR)/metainfo/$(APP_ID).metainfo.xml" \
		"$(DESTDIR)$(DATADIR)/icons/hicolor/scalable/apps/$(APP_ID).svg" \
		"$(DESTDIR)$(UDEVDIR)/70-nimbus.rules" \
		"$(DESTDIR)$(MODULESDIR)/nimbus.conf"

test:
	PYTHONPATH=src python3 -m unittest discover -s tests

packages: clean
	$(MAKE) install DESTDIR=build/root PREFIX=/usr \
		UDEVDIR=/usr/lib/udev/rules.d MODULESDIR=/usr/lib/modules-load.d
	install -Dm644 LICENSE build/root/usr/share/licenses/nimbus-text/LICENSE
	mkdir -p dist
	VERSION=$(VERSION) $(NFPM) package -f packaging/nfpm.yaml -p deb -t dist/nimbus-text.deb
	VERSION=$(VERSION) $(NFPM) package -f packaging/nfpm.yaml -p rpm -t dist/nimbus-text.rpm
	VERSION=$(VERSION) $(NFPM) package -f packaging/nfpm.yaml -p archlinux -t dist/nimbus-text.pkg.tar.zst

clean:
	rm -rf build dist
