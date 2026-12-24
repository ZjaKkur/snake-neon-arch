PREFIX ?= /usr
DESTDIR ?=
PYTHON ?= /usr/bin/python3

APP_DIR := $(DESTDIR)$(PREFIX)/share/snake-neon
BIN_DIR := $(DESTDIR)$(PREFIX)/bin
DESKTOP_DIR := $(DESTDIR)$(PREFIX)/share/applications
ICON_DIR := $(DESTDIR)$(PREFIX)/share/icons/hicolor/scalable/apps

.PHONY: run test install uninstall

run:
	$(PYTHON) bin/snake-neon

test:
	PYTHONPATH=src $(PYTHON) -m unittest discover -s tests -v

install:
	install -d "$(APP_DIR)/snake_neon"
	install -Dm644 src/snake_neon/*.py "$(APP_DIR)/snake_neon/"
	install -Dm755 bin/snake-neon "$(BIN_DIR)/snake-neon"
	install -Dm644 assets/snake-neon.desktop "$(DESKTOP_DIR)/snake-neon.desktop"
	install -Dm644 assets/snake-neon.svg "$(ICON_DIR)/snake-neon.svg"

uninstall:
	rm -f "$(BIN_DIR)/snake-neon"
	rm -f "$(DESKTOP_DIR)/snake-neon.desktop"
	rm -f "$(ICON_DIR)/snake-neon.svg"
	rm -rf "$(APP_DIR)"
