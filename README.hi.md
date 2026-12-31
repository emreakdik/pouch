<div align="center">

<img src="art/images/hero-hi.webp" alt="खुले गत्ते के डिब्बे के पास Pouch की विंडो" width="100%">

<h1>Pouch.</h1>

<p>टर्मिनल खोले बिना Linux पर पैकेज इंस्टॉल करें।</p>

<p><a href="README.md">English</a> &nbsp;·&nbsp; <a href="README.tr.md">Türkçe</a> &nbsp;·&nbsp; <a href="README.zh-CN.md">中文</a> &nbsp;·&nbsp; <b>हिन्दी</b></p>

</div>

पैकेज पर डबल-क्लिक करें, देखें कि वह क्या है और एक बटन दबाएँ। शुरू करने से पहले Pouch ऐप का आइकन, संस्करण और साथ में इंस्टॉल होने या हटने वाली चीज़ें दिखाता है।

<table>
<tr>
<td width="33%" align="center"><img src="art/images/deb.webp" alt=""><br><b>.deb</b><br>apt से, ज़रूरी निर्भरताओं के साथ इंस्टॉल होता है</td>
<td width="33%" align="center"><img src="art/images/flatpak.webp" alt=""><br><b>.flatpak</b><br>Flatpak से इंस्टॉल होता है, <code>.flatpakref</code> भी</td>
<td width="33%" align="center"><img src="art/images/appimage.webp" alt=""><br><b>.AppImage</b><br>आइकन के साथ आपके मेनू में जुड़ता है</td>
</tr>
</table>

अगर ऐप पहले से इंस्टॉल है, तो फ़ाइल के अनुसार बटन पर **अपडेट करें**, **फिर से इंस्टॉल करें** या **पुराने संस्करण पर लौटें** लिखा होता है।

<picture>
<source media="(prefers-color-scheme: dark)" srcset="art/images/screens-hi-dark.webp">
<img src="art/images/screens-hi-light.webp" alt="फ़ाइल चुनना, अपडेट और पूरा होने की स्क्रीन" width="100%">
</picture>

## इंस्टॉलेशन

```sh
curl -fsSL https://raw.githubusercontent.com/emreakdik/pouch/main/install.sh | sh
```

या wget से:

```sh
wget -qO- https://raw.githubusercontent.com/emreakdik/pouch/main/install.sh | sh
```

अपडेट करने के लिए वही कमांड दोबारा चलाएँ।

Pouch केवल आपके उपयोगकर्ता के लिए इंस्टॉल होता है और इन फ़ाइलों का डिफ़ॉल्ट ऐप बन जाता है। root की ज़रूरत नहीं है; `.deb` इंस्टॉल करते समय apt आपका पासवर्ड पूछता है।

Debian या Ubuntu आधारित सिस्टम, GTK 4.12+ और libadwaita 1.4+ चाहिए। इसे elementary OS 8 पर विकसित किया गया है। अगर कुछ कम हो:

```sh
sudo apt install python3-gi gir1.2-gtk-4.0 gir1.2-adw-1
```

Pouch हटाने के लिए:

```sh
~/.local/share/pouch/install.sh --uninstall
```

## भाषाएँ

हिन्दी, अंग्रेज़ी, तुर्की और चीनी। Pouch आपके सिस्टम की भाषा अपनाता है, और आप इसे विंडो के कोने से बदल सकते हैं।

## लाइसेंस

[MIT](LICENSE)
