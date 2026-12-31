<div align="center">

<img src="art/images/hero-tr.webp" alt="Açık bir karton kutunun yanında Pouch penceresi" width="100%">

<h1>Pouch.</h1>

<p>Linux'ta paketleri terminal açmadan kur.</p>

<p><a href="README.md">English</a> &nbsp;·&nbsp; <b>Türkçe</b> &nbsp;·&nbsp; <a href="README.zh-CN.md">中文</a> &nbsp;·&nbsp; <a href="README.hi.md">हिन्दी</a></p>

</div>

Pakete çift tıkla, ne olduğuna bak, tek düğmeye bas. Pouch başlamadan önce uygulamanın simgesini, sürümünü ve onunla birlikte kurulacak ya da kaldırılacakları gösterir.

<table>
<tr>
<td width="33%" align="center"><img src="art/images/deb.webp" alt=""><br><b>.deb</b><br>Bağımlılıklarıyla birlikte apt ile kurulur</td>
<td width="33%" align="center"><img src="art/images/flatpak.webp" alt=""><br><b>.flatpak</b><br>Flatpak ile kurulur, <code>.flatpakref</code> da olur</td>
<td width="33%" align="center"><img src="art/images/appimage.webp" alt=""><br><b>.AppImage</b><br>Simgesiyle birlikte menüne eklenir</td>
</tr>
</table>

Uygulama zaten kuruluysa düğmede dosyaya göre **Güncelle**, **Yeniden kur** ya da **Eski sürüme dön** yazar.

<picture>
<source media="(prefers-color-scheme: dark)" srcset="art/images/screens-tr-dark.webp">
<img src="art/images/screens-tr-light.webp" alt="Dosya seçme, güncelleme ve bitiş ekranları" width="100%">
</picture>

## Kurulum

```sh
curl -fsSL https://raw.githubusercontent.com/emreakdik/pouch/main/install.sh | sh
```

wget ile:

```sh
wget -qO- https://raw.githubusercontent.com/emreakdik/pouch/main/install.sh | sh
```

Güncellemek için aynı komutu yeniden çalıştır.

Pouch'u yalnızca senin kullanıcına kurar ve bu dosyaların varsayılan uygulaması yapar. Root gerekmez; `.deb` kurarken apt parolanı sorar.

Debian ya da Ubuntu tabanlı bir sistem, GTK 4.12+ ve libadwaita 1.4+ gerekir. elementary OS 8'de geliştirildi. Eksik varsa:

```sh
sudo apt install python3-gi gir1.2-gtk-4.0 gir1.2-adw-1
```

Pouch'u kaldırmak için:

```sh
~/.local/share/pouch/install.sh --uninstall
```

## Diller

Türkçe, İngilizce, Çince ve Hintçe. Pouch sistem dilini izler, pencerenin köşesinden de değiştirebilirsin.

## Lisans

[MIT](LICENSE)
