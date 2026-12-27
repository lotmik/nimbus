# Fedora COPR calls this target to build the source package from a git checkout.
version = $(shell sed -n 's/^__version__ = "\(.*\)"/\1/p' src/nimbus/__init__.py)
name = nimbus-text-$(version)

srpm:
	command -v git >/dev/null || dnf -y install git-core
	git config --global --add safe.directory "$(CURDIR)"
	mkdir -p build
	git archive --prefix=$(name)/ -o build/$(name).tar.gz HEAD
	sed 's/^\(Version: *\).*/\1$(version)/' packaging/nimbus-text.spec > build/nimbus-text.spec
	rpmbuild -bs --define "_sourcedir $(CURDIR)/build" --define "_srcrpmdir $(outdir)" build/nimbus-text.spec
