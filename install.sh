#!/bin/sh
# Installs or updates Pouch for the current user only. No root needed.
#   curl -fsSL https://raw.githubusercontent.com/emreakdik/pouch/main/install.sh | sh
# To remove: ~/.local/share/pouch/install.sh --uninstall
set -eu

ID=io.github.emreakdik.Pouch
URL="${POUCH_URL:-https://raw.githubusercontent.com/emreakdik/pouch/main}"
DATA="${XDG_DATA_HOME:-$HOME/.local/share}"
CONF="${XDG_CONFIG_HOME:-$HOME/.config}/mimeapps.list"
MIMES="application/vnd.debian.binary-package application/vnd.flatpak application/vnd.flatpak.ref application/vnd.appimage application/x-iso9660-appimage"

refresh() {
  update-desktop-database "$DATA/applications" 2>/dev/null || true
  gtk-update-icon-cache -qtf "$DATA/icons/hicolor" 2>/dev/null || true
}

fetch() {
  if command -v curl >/dev/null; then curl -fsSL "$URL/$1" -o "$2"
  elif command -v wget >/dev/null; then wget -qO "$2" "$URL/$1"
  else echo "Pouch needs curl or wget to download." >&2; return 1
  fi
}

uninstall() {
  rm -f "$DATA/pouch/pouch.py" "$DATA/pouch/install.sh" \
    "$DATA/applications/$ID.desktop" "$DATA/icons/hicolor/scalable/apps/$ID.svg"
  [ ! -f "$CONF" ] || sed -i "/=$ID\.desktop;*$/d" "$CONF"
  refresh
  echo "Pouch was removed."
}

check() {
  if ! /usr/bin/python3 - 2>/dev/null <<'END'
import gi
gi.require_version("Gtk", "4.0")
gi.require_version("Adw", "1")
from gi.repository import Adw, Gtk
ok = (Gtk.MAJOR_VERSION, Gtk.MINOR_VERSION) >= (4, 12) and (Adw.MAJOR_VERSION, Adw.MINOR_VERSION) >= (1, 4)
raise SystemExit(not ok)
END
  then
    echo "Pouch needs Python 3, GTK 4.12+ and libadwaita 1.4+. Install them, then run this again:" >&2
    echo "  sudo apt install python3-gi gir1.2-gtk-4.0 gir1.2-adw-1" >&2
    exit 1
  fi
}

# Everything runs from here, so a download cut off halfway does nothing.
main() {
  if [ "${1:-}" = "--uninstall" ]; then uninstall; return; fi
  check

  # Use the files next to this script in a checkout, download them otherwise.
  src=
  case "$0" in */install.sh | install.sh) src=$(cd "$(dirname "$0")" && pwd) ;; esac
  if [ -z "$src" ] || [ ! -f "$src/pouch.py" ] || [ ! -f "$src/icon.svg" ]; then
    src=$(mktemp -d)
    trap 'rm -rf "$src"' EXIT
    echo "Downloading Pouch..."
    for f in pouch.py icon.svg install.sh; do fetch "$f" "$src/$f"; done
  fi

  install -Dm755 "$src/pouch.py" "$DATA/pouch/pouch.py"
  install -Dm755 "$src/install.sh" "$DATA/pouch/install.sh"
  install -Dm644 "$src/icon.svg" "$DATA/icons/hicolor/scalable/apps/$ID.svg"
  mkdir -p "$DATA/applications" "$(dirname "$CONF")"
  cat > "$DATA/applications/$ID.desktop" <<END
[Desktop Entry]
Type=Application
Name=Pouch
GenericName=Package Installer
GenericName[tr]=Paket Yükleyici
GenericName[zh_CN]=软件包安装器
GenericName[hi]=पैकेज इंस्टॉलर
Comment=Install packages without the terminal
Comment[tr]=Paketleri terminal açmadan kur
Comment[zh_CN]=无需终端即可安装软件包
Comment[hi]=टर्मिनल के बिना पैकेज इंस्टॉल करें
Exec=/usr/bin/python3 "$DATA/pouch/pouch.py" %F
Icon=$ID
Terminal=false
StartupNotify=true
Categories=System;PackageManager;
Keywords=deb;flatpak;appimage;paket;package;install;
MimeType=$(echo "$MIMES" | tr ' ' ';');
END
  refresh
  [ ! -f "$CONF" ] || [ -f "$CONF.pouch-backup" ] || cp "$CONF" "$CONF.pouch-backup"
  for m in $MIMES; do gio mime "$m" "$ID.desktop" >/dev/null; done
  echo "Pouch is installed and set as the default package installer."
}

main "$@"
