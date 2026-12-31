#!/bin/sh
# Installs Pouch for the current user only. To remove: ./install.sh --uninstall
set -eu
ID=io.github.emreakdik.Pouch
DATA="${XDG_DATA_HOME:-$HOME/.local/share}"
CONF="${XDG_CONFIG_HOME:-$HOME/.config}/mimeapps.list"
MIMES="application/vnd.debian.binary-package application/vnd.flatpak application/vnd.flatpak.ref application/vnd.appimage application/x-iso9660-appimage"
refresh() {
  update-desktop-database "$DATA/applications"
  gtk-update-icon-cache -qtf "$DATA/icons/hicolor" 2>/dev/null || true
}
if [ "${1:-}" = "--uninstall" ]; then
  rm -f "$DATA/pouch/pouch.py" "$DATA/pouch/install.sh" \
    "$DATA/applications/$ID.desktop" "$DATA/icons/hicolor/scalable/apps/$ID.svg"
  [ ! -f "$CONF" ] || sed -i "/=$ID\.desktop;*$/d" "$CONF"
  refresh
  echo "Pouch was removed."
  exit 0
fi
cd "$(dirname "$0")"
install -Dm755 pouch.py "$DATA/pouch/pouch.py"
install -Dm755 install.sh "$DATA/pouch/install.sh"
install -Dm644 icon.svg "$DATA/icons/hicolor/scalable/apps/$ID.svg"
mkdir -p "$DATA/applications"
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
