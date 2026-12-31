<div align="center">

<img src="art/images/hero-en.webp" alt="Pouch window next to an open cardboard box" width="100%">

<h1>Pouch.</h1>

<p>Install packages on Linux without opening a terminal.</p>

<p><b>English</b> &nbsp;·&nbsp; <a href="README.tr.md">Türkçe</a> &nbsp;·&nbsp; <a href="README.zh-CN.md">中文</a> &nbsp;·&nbsp; <a href="README.hi.md">हिन्दी</a></p>

</div>

Double-click a package, check what it is, press one button. Pouch shows the icon, version and anything else that will be installed or removed before you start.

<table>
<tr>
<td width="33%" align="center"><img src="art/images/deb.webp" alt=""><br><b>.deb</b><br>Installs through apt, with its dependencies</td>
<td width="33%" align="center"><img src="art/images/flatpak.webp" alt=""><br><b>.flatpak</b><br>Installs through Flatpak, <code>.flatpakref</code> too</td>
<td width="33%" align="center"><img src="art/images/appimage.webp" alt=""><br><b>.AppImage</b><br>Added to your menu with its icon</td>
</tr>
</table>

If the app is already installed, the button says **Update**, **Reinstall** or **Go back to older version**, depending on the file.

<picture>
<source media="(prefers-color-scheme: dark)" srcset="art/images/screens-en-dark.webp">
<img src="art/images/screens-en-light.webp" alt="Choosing a file, updating, and done" width="100%">
</picture>

## Install

```sh
curl -fsSL https://raw.githubusercontent.com/emreakdik/pouch/main/install.sh | sh
```

Or with wget:

```sh
wget -qO- https://raw.githubusercontent.com/emreakdik/pouch/main/install.sh | sh
```

Run the same command again to update.

This installs Pouch for your user only and makes it the default app for these files. No root needed; apt asks for your password when you install a `.deb`.

Needs a Debian or Ubuntu based system with GTK 4.12+ and libadwaita 1.4+. Developed on elementary OS 8. If something is missing:

```sh
sudo apt install python3-gi gir1.2-gtk-4.0 gir1.2-adw-1
```

To remove Pouch:

```sh
~/.local/share/pouch/install.sh --uninstall
```

## Languages

English, Turkish, Chinese and Hindi. Pouch follows your system language, and you can switch from the corner of the window.

## License

[MIT](LICENSE)
