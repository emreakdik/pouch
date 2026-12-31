<div align="center">

<img src="art/images/hero-zh.webp" alt="打开的纸箱旁边的 Pouch 窗口" width="100%">

<h1>Pouch.</h1>

<p>在 Linux 上安装软件包，无需打开终端。</p>

<p><a href="README.md">English</a> &nbsp;·&nbsp; <a href="README.tr.md">Türkçe</a> &nbsp;·&nbsp; <b>中文</b> &nbsp;·&nbsp; <a href="README.hi.md">हिन्दी</a></p>

</div>

双击软件包，确认内容，按一个按钮即可。开始之前，Pouch 会显示应用的图标、版本，以及将一并安装或移除的内容。

<table>
<tr>
<td width="33%" align="center"><img src="art/images/deb.webp" alt=""><br><b>.deb</b><br>通过 apt 安装，并自动处理依赖</td>
<td width="33%" align="center"><img src="art/images/flatpak.webp" alt=""><br><b>.flatpak</b><br>通过 Flatpak 安装，也支持 <code>.flatpakref</code></td>
<td width="33%" align="center"><img src="art/images/appimage.webp" alt=""><br><b>.AppImage</b><br>连同图标一起添加到应用菜单</td>
</tr>
</table>

如果应用已经安装，按钮会根据文件显示**更新**、**重新安装**或**降级到旧版本**。

<picture>
<source media="(prefers-color-scheme: dark)" srcset="art/images/screens-zh-dark.webp">
<img src="art/images/screens-zh-light.webp" alt="选择文件、更新和完成界面" width="100%">
</picture>

## 安装

```sh
curl -fsSL https://raw.githubusercontent.com/emreakdik/pouch/main/install.sh | sh
```

或使用 wget：

```sh
wget -qO- https://raw.githubusercontent.com/emreakdik/pouch/main/install.sh | sh
```

再次运行同一命令即可更新。

Pouch 只为当前用户安装，并成为这些文件的默认打开方式。无需 root 权限；安装 `.deb` 时 apt 会要求输入密码。

需要基于 Debian 或 Ubuntu 的系统，以及 GTK 4.12+ 和 libadwaita 1.4+。在 elementary OS 8 上开发。如果缺少依赖：

```sh
sudo apt install python3-gi gir1.2-gtk-4.0 gir1.2-adw-1
```

卸载 Pouch：

```sh
~/.local/share/pouch/install.sh --uninstall
```

## 语言

支持中文、英语、土耳其语和印地语。Pouch 默认跟随系统语言，也可以在窗口右上角切换。

## 许可证

[MIT](LICENSE)
