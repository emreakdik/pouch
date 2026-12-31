#!/usr/bin/python3
"""Pouch: install .deb, .flatpak, .flatpakref and .AppImage files without a terminal."""
import base64
import configparser
import ctypes
import filecmp
import gzip
import hashlib
import html
import json
import os
import re
import shutil
import struct
import subprocess
import sys
import tarfile
import tempfile
import threading
from dataclasses import dataclass, field

import gi

gi.require_version("Gtk", "4.0")
gi.require_version("Adw", "1")
from gi.repository import Adw, Gdk, Gio, GLib, Gtk, Pango  # noqa: E402

VERSION = "0.1.0"
APP_ID = "io.github.emreakdik.Pouch"
KINDS = {".deb": "deb", ".flatpak": "flatpak", ".flatpakref": "flatpakref", ".appimage": "appimage"}
KIND_LABEL = {"deb": "DEB", "flatpak": "Flatpak",
              "flatpakref": "Flatpak", "appimage": "AppImage"}
APPIMAGE_DIR = os.path.expanduser("~/Applications")
USER_APPS = os.path.join(GLib.get_user_data_dir(), "applications")
USER_ICONS = os.path.join(GLib.get_user_data_dir(), "pouch", "icons")
CACHE = os.path.join(GLib.get_user_cache_dir(), "pouch")
C_ENV = {**os.environ, "LC_ALL": "C.UTF-8"}
APT_OPTS = ["-o", "DPkg::Lock::Timeout=60",
            "-o", "Dpkg::Options::=--force-confdef", "-o", "Dpkg::Options::=--force-confold"]
MAX_ICON = 2 * 1024 * 1024

# Colors come from the theme, so light and dark both work.
CSS = """
.pk-title { font-size: 20px; font-weight: 700; letter-spacing: -0.3px; }
@keyframes pk-breathe { from { opacity: 1; } to { opacity: .45; } }
.pk-skeleton { background: alpha(@window_fg_color, .1); border-radius: 21px; animation: pk-breathe 900ms ease-in-out infinite alternate; }
.pk-meta { font-size: 13px; color: alpha(@window_fg_color, .6); font-feature-settings: "tnum"; }
.pk-button { min-height: 42px; min-width: 200px; padding: 0 20px; border-radius: 10px; font-weight: 600;
  transition: background-color 140ms ease-out, transform 140ms cubic-bezier(.16, 1, .3, 1); }
.pk-button:active { transform: scale(.98); }
.pk-button:focus:focus-visible { outline: 2px solid alpha(@window_fg_color, .55); outline-offset: 2px; }
.pk-main { background: @window_fg_color; color: @window_bg_color; }
.pk-main:hover { background: alpha(@window_fg_color, .86); }
.pk-quiet { background: none; font-weight: 500; color: alpha(@window_fg_color, .7); }
.pk-quiet:hover { background: alpha(@window_fg_color, .06); }
.pk-drop { border: 1px dashed alpha(@window_fg_color, .28); border-radius: 14px; padding: 32px 20px; }
.pk-drop.over { border: 1px solid alpha(@window_fg_color, .7); background: alpha(@window_fg_color, .04); }
.pk-lang > button { font-size: 11px; font-weight: 600; color: alpha(@window_fg_color, .6); }
.pk-warn { border-left: 3px solid @warning_color; padding: 2px 0 2px 12px; }
.pk-phase { font-weight: 600; font-feature-settings: "tnum"; }
.pk-log { font-size: 11px; padding: 10px; }
progressbar.pk-bar > trough { min-height: 42px; min-width: 240px; border-radius: 10px; background: alpha(@window_fg_color, .07); }
progressbar.pk-bar > trough > progress { min-height: 42px; border-radius: 10px; background: alpha(@window_fg_color, .16); }
"""


# ---------- Languages ----------

LANGS = {"en": "English", "tr": "Türkçe", "zh": "中文", "hi": "हिन्दी"}
SETTINGS = os.path.join(GLib.get_user_config_dir(), "pouch", "settings.json")
TEXT = {
    "install": ("Install", "Kur", "安装", "इंस्टॉल करें"),
    "update": ("Update", "Güncelle", "更新", "अपडेट करें"),
    "reinstall": ("Reinstall", "Yeniden kur", "重新安装", "फिर से इंस्टॉल करें"),
    "downgrade": ("Go back to older version", "Eski sürüme dön", "降级到旧版本", "पुराने संस्करण पर लौटें"),
    "installing": ("Installing…", "Kuruluyor…", "正在安装…", "इंस्टॉल हो रहा है…"),
    "updating": ("Updating…", "Güncelleniyor…", "正在更新…", "अपडेट हो रहा है…"),
    "preparing": ("Preparing…", "Hazırlanıyor…", "正在准备…", "तैयारी हो रही है…"),
    "downloading": ("Downloading…", "İndiriliyor…", "正在下载…", "डाउनलोड हो रहा है…"),
    "waiting": ("Waiting for your approval…", "Onayın bekleniyor…", "正在等待授权…", "आपकी अनुमति की प्रतीक्षा है…"),
    "installed": ("Installed and ready to use.", "Kuruldu, kullanıma hazır.", "安装完成，可以使用了。",
                  "इंस्टॉल हो गया, उपयोग के लिए तैयार।"),
    "updated": ("Updated and ready to use.", "Güncellendi, kullanıma hazır.", "更新完成，可以使用了。",
                "अपडेट हो गया, उपयोग के लिए तैयार।"),
    "open": ("Open", "Aç", "打开", "खोलें"),
    "close": ("Close", "Kapat", "关闭", "बंद करें"),
    "drop": ("Drop a package here", "Paketi buraya bırak", "将软件包拖到这里", "पैकेज यहाँ छोड़ें"),
    "or_pick": ("or pick one from your computer", "ya da bilgisayarından seç", "或从电脑中选择", "या अपने कंप्यूटर से चुनें"),
    "choose": ("Choose file", "Dosya seç", "选择文件", "फ़ाइल चुनें"),
    "choose_other": ("Choose another file", "Başka dosya seç", "选择其他文件", "दूसरी फ़ाइल चुनें"),
    "packages": ("Packages", "Paketler", "软件包", "पैकेज"),
    "reading": ("Reading package…", "Pakete bakılıyor…", "正在读取软件包…", "पैकेज पढ़ा जा रहा है…"),
    "installed_version": ("Installed version: {v}", "Kurulu sürüm: {v}", "已安装版本：{v}", "इंस्टॉल किया गया संस्करण: {v}"),
    "extras": ("Also installs {n} more package(s)", "Yanında {n} paket daha kurulacak", "还将安装 {n} 个软件包",
               "साथ में {n} और पैकेज इंस्टॉल होंगे"),
    "removes": ("Careful, this removes: {names}", "Dikkat, şunlar kaldırılacak: {names}", "注意，将移除：{names}",
                "ध्यान दें, ये हटाए जाएँगे: {names}"),
    "trust": ("Only install from sources you trust.", "Yalnızca güvendiğin kaynaklardan kur.", "请只安装来源可信的软件包。",
              "केवल भरोसेमंद स्रोतों से इंस्टॉल करें।"),
    "busy": ("Still installing. You can close this when it's done.", "Kurulum sürüyor, bitince kapatabilirsin.",
             "正在安装，完成后即可关闭。", "इंस्टॉल जारी है, पूरा होने पर बंद कर सकते हैं।"),
    "cancelled": ("Installation cancelled.", "Kurulum iptal edildi.", "已取消安装。", "इंस्टॉलेशन रद्द किया गया।"),
    "error": ("Couldn't install", "Kurulamadı", "无法安装", "इंस्टॉल नहीं हो सका"),
    "details": ("Details", "Ayrıntılar", "详细信息", "विवरण"),
    "stale": ("Your package lists may be out of date. Check for system updates, then try again.",
              "Paket listesi eski olabilir. Sistem güncellemelerini denetleyip yeniden dene.",
              "软件包列表可能已过期。请检查系统更新后重试。",
              "पैकेज सूची पुरानी हो सकती है। सिस्टम अपडेट जाँचें और फिर कोशिश करें।"),
    "bad_type": ("Pouch doesn't know this file type.", "Bu dosya türünü tanımıyorum.", "不支持此文件类型。",
                 "यह फ़ाइल प्रकार समर्थित नहीं है।"),
    "not_found": ("File not found.", "Dosya bulunamadı.", "找不到文件。", "फ़ाइल नहीं मिली।"),
    "unreadable": ("This {kind} file can't be read. It may be damaged or only partly downloaded.",
                   "Bu {kind} dosyası okunamadı. Eksik inmiş veya bozuk olabilir.",
                   "无法读取此 {kind} 文件，它可能已损坏或下载不完整。",
                   "यह {kind} फ़ाइल पढ़ी नहीं जा सकी। यह ख़राब या अधूरी हो सकती है।"),
    "bad_arch": ("This package is for {arch} processors and can't be installed on this computer.",
                 "Bu paket {arch} işlemciler için, bu bilgisayara kurulamaz.", "此软件包适用于 {arch} 处理器，无法安装在这台电脑上。",
                 "यह पैकेज {arch} प्रोसेसर के लिए है और इस कंप्यूटर पर इंस्टॉल नहीं हो सकता।"),
    "bad_deps": ("Something this package needs isn't available.\n{detail}", "Gereken bağımlılıklar karşılanamıyor.\n{detail}",
                 "无法满足此软件包的依赖关系。\n{detail}", "इस पैकेज की ज़रूरी निर्भरताएँ उपलब्ध नहीं हैं।\n{detail}"),
    "no_admin": ("Administrator permission was not granted.", "Yönetici izni alınamadı.", "未获得管理员权限。",
                 "व्यवस्थापक की अनुमति नहीं मिली।"),
    "failed": ("{tool} couldn't finish the installation.", "{tool} kurulumu tamamlayamadı.", "{tool} 未能完成安装。",
               "{tool} इंस्टॉलेशन पूरा नहीं कर सका।"),
    "cannot_open": ("Couldn't open: {e}", "Açılamadı: {e}", "无法打开：{e}", "नहीं खुल सका: {e}"),
    "unexpected": ("Unexpected error: {e}", "Beklenmeyen hata: {e}", "意外错误：{e}", "अप्रत्याशित त्रुटि: {e}"),
    "language": ("Language", "Dil", "语言", "भाषा"),
}


def initial_language():
    try:
        with open(SETTINGS, encoding="utf-8") as f:
            saved = json.load(f).get("language")
        if saved in LANGS:
            return saved
    except (OSError, ValueError, AttributeError):
        pass
    for name in GLib.get_language_names():
        if name[:2] in LANGS:
            return name[:2]
    return "en"


def save_language(code):
    global language
    language = code
    try:
        os.makedirs(os.path.dirname(SETTINGS), exist_ok=True)
        with open(SETTINGS, "w", encoding="utf-8") as f:
            json.dump({"language": code}, f)
    except OSError:
        pass


language = initial_language()


class tr:
    """Lazy text: resolved when shown, so a screen can be redrawn in another language."""

    def __init__(self, key, **values):
        self.key, self.values = key, values

    def __str__(self):
        return TEXT[self.key][list(LANGS).index(language)].format(**self.values)


def with_percent(text, value):
    if value is None:
        return str(text)
    n = int(min(value, 1) * 100)
    return f"{str(text).rstrip('…')}  " + (f"%{n}" if language == "tr" else f"{n}%")


class PackageError(Exception):
    """An error to show to the user."""


class Cancelled(Exception):
    """The user dismissed the password prompt."""


@dataclass
class Package:
    path: str
    kind: str
    name: str
    ident: str = ""
    version: str = ""
    summary: str = ""
    installed: str = ""
    action: str = "install"
    extras: list = field(default_factory=list)
    removes: list = field(default_factory=list)
    problem: str = ""
    launcher: str = ""   # .desktop file when already installed
    icon: bytes = b""    # icon that is quick to read from the file
    scope: str = "--user"

    @property
    def doing(self):
        return tr("updating" if self.action == "update" else "installing")


def kind_of(path):
    return KINDS.get(os.path.splitext(path)[1].lower())


def run(*cmd, **kw):
    return subprocess.run(cmd, capture_output=True, text=True, errors="replace",
                          env=C_ENV, stdin=subprocess.DEVNULL, **kw)


def pick_action(new, installed):
    """Action for two different builds; unknown versions count as an update."""
    if new and installed and run("dpkg", "--compare-versions", new, "lt", installed).returncode == 0:
        return "downgrade"
    return "update"


def parse_desktop(text):
    cp = configparser.RawConfigParser(strict=False, interpolation=None)
    cp.optionxform = str
    try:
        cp.read_string(text)
        return dict(cp["Desktop Entry"])
    except (configparser.Error, KeyError):
        return {}


# ---------- Reading the file ----------

def inspect(path):
    kind = kind_of(path)
    if not kind:
        raise PackageError(tr("bad_type"))
    if not os.path.isfile(path):
        raise PackageError(tr("not_found"))
    return {"deb": inspect_deb, "flatpak": inspect_bundle, "flatpakref": inspect_flatpakref,
            "appimage": inspect_appimage}[kind](path)


def flatpak_installed(pkg):
    """Return the installed commit and record its version and scope on pkg."""
    for scope in ("--user", "--system"):
        r = run("flatpak", "info", scope, "--show-commit", pkg.ident)
        if r.returncode == 0:
            info = run("flatpak", "info", scope, pkg.ident).stdout
            m = re.search(r"^\s*Version: (\S+)", info, re.M)
            pkg.scope, pkg.installed = scope, m[1] if m else ""
            pkg.launcher = flatpak_launcher(pkg)
            return r.stdout.strip()
    return ""


def flatpak_launcher(pkg):
    base = (os.environ.get("FLATPAK_USER_DIR") or os.path.join(GLib.get_user_data_dir(), "flatpak")
            if pkg.scope == "--user" else "/var/lib/flatpak")
    f = os.path.join(base, "exports/share/applications", pkg.ident + ".desktop")
    return f if pkg.ident and os.path.exists(f) else ""


def inspect_flatpakref(path):
    cp = configparser.RawConfigParser(strict=False, interpolation=None)
    try:
        cp.read(path, encoding="utf-8")
        ref = cp["Flatpak Ref"]
        ident = ref["Name"]
    except (configparser.Error, KeyError, UnicodeDecodeError):
        raise PackageError(tr("unreadable", kind=".flatpakref"))
    pkg = Package(path, "flatpakref", ref.get("Title") or ident, ident, summary=ref.get("Comment", ""))
    commit = flatpak_installed(pkg)
    if commit:
        # A ref always installs the latest build, so compare with the remote.
        origin = run("flatpak", "info", pkg.scope, "--show-origin", ident).stdout.strip()
        try:
            latest = run("flatpak", "remote-info", pkg.scope, "--show-commit", origin, ident, timeout=12)
            same = latest.returncode == 0 and latest.stdout.strip() == commit
        except subprocess.TimeoutExpired:
            same = False
        pkg.action = "reinstall" if same else "update"
    return pkg


def read_bundle(path):
    """Read a .flatpak with libflatpak: (id, commit, appstream xml, icon)."""
    fp, gio = ctypes.CDLL("libflatpak.so.0"), ctypes.CDLL("libgio-2.0.so.0")
    glib, gobj = ctypes.CDLL("libglib-2.0.so.0"), ctypes.CDLL("libgobject-2.0.so.0")
    ptr, text = ctypes.c_void_p, ctypes.c_char_p

    def fn(lib, name, res, *args):
        f = getattr(lib, name)
        f.restype, f.argtypes = res, args
        return f
    unref = fn(gobj, "g_object_unref", None, ptr)

    def take(gbytes):
        if not gbytes:
            return b""
        size = ctypes.c_size_t()
        data = fn(glib, "g_bytes_get_data", ptr, ptr, ptr)(gbytes, ctypes.byref(size))
        out = ctypes.string_at(data, size.value) if data else b""
        fn(glib, "g_bytes_unref", None, ptr)(gbytes)
        return out
    gfile = fn(gio, "g_file_new_for_path", ptr, text)(os.fsencode(path))
    bundle = fn(fp, "flatpak_bundle_ref_new", ptr, ptr, ptr)(gfile, None)
    unref(gfile)
    if not bundle:
        raise PackageError(tr("unreadable", kind=".flatpak"))
    ident = fn(fp, "flatpak_ref_get_name", text, ptr)(bundle).decode()
    commit = (fn(fp, "flatpak_ref_get_commit", text, ptr)(bundle) or b"").decode()
    meta = take(fn(fp, "flatpak_bundle_ref_get_appstream", ptr, ptr)(bundle))
    icon = take(fn(fp, "flatpak_bundle_ref_get_icon", ptr, ptr, ctypes.c_int)(bundle, 128))
    unref(bundle)
    try:
        meta = gzip.decompress(meta).decode("utf-8", "replace") if meta else ""
    except (OSError, EOFError):
        meta = ""
    return ident, commit, meta, icon


def inspect_bundle(path):
    base = os.path.splitext(os.path.basename(path))[0]
    try:
        ident, commit, meta, icon = read_bundle(path)
    except (OSError, AttributeError):  # no libflatpak: we can still install
        return Package(path, "flatpak", base)

    def find(pattern):
        m = re.search(pattern, meta, re.S)
        return html.unescape(m[1]).strip() if m else ""
    pkg = Package(path, "flatpak", find(r"<name>([^<]+)</name>") or ident.split(".")[-1], ident,
                  find(r"<release\b[^>]*\bversion=[\"']([^\"']+)"), find(r"<summary>([^<]+)</summary>"), icon=icon)
    old = flatpak_installed(pkg)
    if old:
        pkg.action = "reinstall" if old == commit else pick_action(pkg.version, pkg.installed)
    return pkg


def split_appimage_name(path):
    """'Uygulama-1.2.3-x86_64 (1).AppImage' -> ('Uygulama', '1.2.3')"""
    base = os.path.splitext(os.path.basename(path))[0]
    base = re.sub(r"\s*\(\d+\)$", "", base)
    base = re.sub(r"[-_. ](x86[-_]64|x64|amd64|aarch64|arm64|armhf|i[36]86)(?=$|[-_. ])", "", base, flags=re.I)
    m = re.match(r"(.+?)[-_ ]v?(\d+(?:\.\w+)+.*|\d+)$", base)
    return (m[1], m[2]) if m else (base, "")


def appimage_paths(name):
    slug = re.sub(r"[^A-Za-z0-9]+", "-", name).strip("-").lower() or "app"
    return slug, os.path.join(APPIMAGE_DIR, slug + ".AppImage"), os.path.join(USER_APPS, f"appimage-{slug}.desktop")


def inspect_appimage(path):
    name, version = split_appimage_name(path)
    pkg = Package(path, "appimage", name, name, version)
    _, target, dest = appimage_paths(name)
    if not (os.path.isfile(target) and os.path.isfile(dest)):
        return pkg
    with open(dest, encoding="utf-8") as f:
        pkg.installed = parse_desktop(f.read()).get("X-Pouch-Version", "")
    pkg.launcher = dest
    if filecmp.cmp(path, target, shallow=False):
        pkg.action = "reinstall"
        pkg.version = version or pkg.installed
    else:
        pkg.action = pick_action(version, pkg.installed)
    return pkg


def inspect_deb(path):
    r = run("dpkg-deb", "-f", path)
    if r.returncode:
        raise PackageError(tr("unreadable", kind=".deb"))
    info = {}
    key = None
    for line in r.stdout.splitlines():
        if line[:1].isspace():
            if key == "description" and not info[key]:
                info[key] = line.strip()  # some packages leave the first line empty
            continue
        key, _, value = line.partition(":")
        key = key.lower()
        info[key] = value.strip()
    pkg = Package(path, "deb", info.get("package", ""), info.get("package", ""),
                  info.get("version", ""), info.get("description", ""))
    q = run("dpkg-query", "-W", "-f", "${db:Status-Status} ${Version}", pkg.ident)
    if q.returncode == 0 and q.stdout.startswith("installed "):
        pkg.installed = q.stdout.split()[1]
        if pkg.installed == pkg.version:
            pkg.action = "reinstall"
        else:
            pkg.action = pick_action(pkg.version, pkg.installed)
        pkg.launcher = deb_launcher(pkg.ident) or ""
    arch = info.get("architecture", "all")
    ours = (run("dpkg", "--print-architecture").stdout
            + run("dpkg", "--print-foreign-architectures").stdout).split()
    if arch != "all" and arch not in ours:
        pkg.problem = tr("bad_arch", arch=arch)
        return pkg
    sim = run("apt-get", "-s", *deb_install_args(pkg))
    if sim.returncode:
        errors = [x for x in (sim.stdout + sim.stderr).splitlines()
                  if x.startswith(("E:", " ")) and x.strip()]
        pkg.problem = tr("bad_deps", detail="\n".join(x.strip() for x in errors[:5]))
        return pkg
    inst = re.findall(r"^Inst (\S+)", sim.stdout, re.M)
    pkg.extras = [x for x in inst if x.split(":")[0] != pkg.ident]
    pkg.removes = re.findall(r"^(?:Remv|Purg) (\S+)", sim.stdout, re.M)
    return pkg


def deb_install_args(pkg):
    args = [*APT_OPTS, "install", "-y"]
    if pkg.action == "reinstall":
        args.append("--reinstall")
    elif pkg.action == "downgrade":
        args.append("--allow-downgrades")
    return [*args, pkg.path]


def scan_deb(path):
    """Find the display name and icon inside the package."""
    entry, icons = {}, []
    proc = subprocess.Popen(["dpkg-deb", "--fsys-tarfile", path],
                            stdout=subprocess.PIPE, stderr=subprocess.DEVNULL)
    try:
        with tarfile.open(fileobj=proc.stdout, mode="r|") as tar:
            for m in tar:
                if not m.isfile():
                    continue
                n = m.name.lstrip("./")
                if n.startswith("usr/share/applications/") and n.endswith(".desktop") and m.size < 1 << 20:
                    d = parse_desktop(tar.extractfile(m).read().decode("utf-8", "replace"))
                    if d.get("NoDisplay", "").lower() != "true" and not entry:
                        entry = d
                elif (n.endswith((".png", ".svg")) and 0 < m.size < MAX_ICON and len(icons) < 80
                      and ("/icons/hicolor/" in n or "/pixmaps/" in n or "product_logo" in n)
                      and "symbolic" not in n):
                    icons.append((n, tar.extractfile(m).read()))
    except (tarfile.TarError, OSError):
        pass
    finally:
        proc.stdout.close()
        proc.wait()
    want = os.path.splitext(os.path.basename(entry.get("Icon", "")))[0]

    def score(item):
        n, data = item
        stem = os.path.splitext(os.path.basename(n))[0]
        size = re.search(r"(\d+)x\d+", n) or re.search(r"_(\d+)\.png$", n)
        px = 256 if n.endswith(".svg") else int(size.group(1)) if size else 64
        return (stem == want or "product_logo" in n, "/apps/" in n or "product_logo" in n, min(px, 256), -len(data))

    return entry.get("Name", ""), max(icons, key=score)[1] if icons else None


def look_of_deb(path):
    """Cached scan_deb: unpacking a large package takes seconds."""
    st = os.stat(path)
    key = hashlib.sha256(f"{path}|{st.st_size}|{st.st_mtime_ns}".encode()).hexdigest()
    file = os.path.join(CACHE, key + ".json")
    try:
        with open(file, encoding="utf-8") as f:
            d = json.load(f)
        return d["name"], base64.b64decode(d["icon"]) or None
    except (OSError, ValueError, KeyError):
        pass
    name, icon = scan_deb(path)
    try:
        os.makedirs(CACHE, exist_ok=True)
        with open(file + ".part", "w", encoding="utf-8") as f:
            json.dump({"name": name, "icon": base64.b64encode(icon or b"").decode()}, f)
        os.replace(file + ".part", file)
        old = sorted((e for e in os.scandir(CACHE) if e.name.endswith(".json")), key=lambda e: e.stat().st_mtime)
        for e in old[:-30]:
            os.unlink(e.path)
    except OSError:
        pass
    return name, icon


def deb_launcher(ident):
    """The installed package's visible .desktop file."""
    for f in run("dpkg", "-L", ident).stdout.splitlines():
        if f.startswith("/usr/share/applications/") and f.endswith(".desktop"):
            app = load_app(f)
            if app and not app.get_nodisplay():
                return f
    return None


# ---------- Installing ----------

def stream(cmd, on_line):
    proc = subprocess.Popen(cmd, stdin=subprocess.DEVNULL, stdout=subprocess.PIPE,
                            stderr=subprocess.STDOUT, text=True, errors="replace", env=C_ENV)
    for line in proc.stdout:
        on_line(line.rstrip("\n"))
    return proc.wait()


def install(pkg, progress, log):
    """Install and return a .desktop file to launch, or None."""
    if pkg.kind == "deb":
        return install_deb(pkg, progress, log)
    if pkg.kind == "appimage":
        return install_appimage(pkg, progress, log)
    return install_flatpak(pkg, progress, log)


def install_deb(pkg, progress, log):
    args = deb_install_args(pkg)
    if not pkg.removes:
        # If the preview showed no removals, do not let apt remove anything.
        args.insert(-1, "--no-remove")
    downloaded = False

    def on_line(line):
        nonlocal downloaded
        m = re.search(r"(pm|dl)status:.*?:(\d+(?:\.\d+)?):", line)
        if not m:
            if line.strip():
                log(line)
            return
        value = float(m[2]) / 100
        if m[1] == "dl":
            downloaded = True
            progress(value * .5, tr("downloading"))
        else:
            progress(.5 + value * .5 if downloaded else value, pkg.doing)

    progress(None, tr("waiting"))
    code = stream(["pkexec", "/usr/bin/apt-get", "-o", "APT::Status-Fd=1", *args], on_line)
    if code == 126:
        raise Cancelled
    if code == 127:
        raise PackageError(tr("no_admin"))
    if code:
        raise PackageError(tr("failed", tool="apt"))
    return deb_launcher(pkg.ident)


def install_flatpak(pkg, progress, log):
    progress(None, pkg.doing)
    mode = "--reinstall" if pkg.action == "reinstall" else "--or-update"
    if pkg.kind == "flatpak":
        args = ["install", mode, "--bundle", pkg.path]
    elif pkg.action == "install":
        args = ["install", "--from", pkg.path]
    elif pkg.action == "update":
        args = ["update", pkg.ident]
    else:  # flatpak refuses a .flatpakref for an installed app, so go through its remote
        origin = run("flatpak", "info", pkg.scope, "--show-origin", pkg.ident).stdout.strip()
        args = ["install", mode, origin, pkg.ident]
    if stream(["flatpak", args[0], pkg.scope, "--noninteractive", *args[1:]], log):
        raise PackageError(tr("failed", tool="Flatpak"))
    return flatpak_launcher(pkg) or None


def needs_libfuse2(path):
    """Old AppImages are dynamically linked and need libfuse2; new ones are static."""
    try:
        with open(path, "rb") as f:
            head = f.read(64)
            if head[:5] != b"\x7fELF\x02":
                return False
            offset, = struct.unpack_from("<Q", head, 32)
            size, count = struct.unpack_from("<HH", head, 54)
            f.seek(offset)
            table = f.read(size * count)
        dynamic = any(struct.unpack_from("<I", table, i * size)[0] == 3 for i in range(count))
    except (OSError, struct.error):
        return False
    return dynamic and "libfuse.so.2" not in run("/sbin/ldconfig", "-p").stdout


def install_appimage(pkg, progress, log):
    with open(pkg.path, "rb") as f:
        if f.read(4) != b"\x7fELF":
            raise PackageError(tr("unreadable", kind=".AppImage"))
    progress(None, pkg.doing)
    os.makedirs(APPIMAGE_DIR, exist_ok=True)
    os.makedirs(USER_APPS, exist_ok=True)
    os.makedirs(USER_ICONS, exist_ok=True)
    slug, target, dest = appimage_paths(pkg.ident)
    if os.path.realpath(pkg.path) != os.path.realpath(target):
        # Copy next to it first, so a running old version is replaced safely.
        shutil.copyfile(pkg.path, target + ".part")
        os.replace(target + ".part", target)
    os.chmod(target, 0o755)
    log(f"-> {target}")

    entry, icon = {}, "application-x-executable"
    with tempfile.TemporaryDirectory(prefix="pouch-") as tmp:
        for pattern in ("*.desktop", ".DirIcon", "*.png", "*.svg", "usr/share/icons/hicolor/*/apps/*"):
            try:
                run(target, "--appimage-extract", pattern, cwd=tmp, timeout=60)
            except (OSError, subprocess.TimeoutExpired) as e:
                log(str(e))
                break
        root = os.path.join(tmp, "squashfs-root")
        names = sorted(os.listdir(root)) if os.path.isdir(root) else []
        for n in names:
            if n.endswith(".desktop") and os.path.isfile(os.path.join(root, n)):
                with open(os.path.join(root, n), encoding="utf-8", errors="replace") as f:
                    entry = parse_desktop(f.read())
                break
        wanted = [entry.get("Icon", "") + ext for ext in (".svg", ".png")] + [".DirIcon"]
        for n in wanted:
            src = os.path.realpath(os.path.join(root, n))
            if src.startswith(os.path.realpath(root) + os.sep) and os.path.isfile(src):
                with open(src, "rb") as f:
                    ext = ".png" if f.read(4) == b"\x89PNG" else ".svg"
                icon = os.path.join(USER_ICONS, slug + ext)
                shutil.copyfile(src, icon)
                break

    def clean(value):
        return value.replace("\n", " ").replace("\r", " ")

    pkg.name = clean(entry.get("Name", "") or pkg.name)
    env = "env APPIMAGE_EXTRACT_AND_RUN=1 " if needs_libfuse2(target) else ""
    quoted = '"' + target.replace("%", "%%") + '"'
    lines = ["[Desktop Entry]", "Type=Application", f"Name={pkg.name}", f"Exec={env}{quoted} %U",
             f"Icon={icon}", "Terminal=" + ("true" if entry.get("Terminal") == "true" else "false")]
    lines += [f"{k}={clean(entry[k])}" for k in ("Comment", "Categories", "StartupWMClass", "MimeType") if entry.get(k)]
    lines.append(f"X-Pouch-Version={clean(pkg.version)}")
    with open(dest, "w", encoding="utf-8") as f:
        f.write("\n".join(lines) + "\n")
    run("update-desktop-database", USER_APPS)
    return dest


def load_app(path):
    try:
        return Gio.DesktopAppInfo.new_from_filename(path)
    except TypeError:  # invalid or missing executable
        return None


# ---------- Interface ----------

def texture(data):
    try:
        return Gdk.Texture.new_from_bytes(GLib.Bytes.new(data)) if data else None
    except GLib.Error:
        return None


def localize(widget):
    """Pick the right glyph variants, e.g. Simplified Chinese on a non-Chinese system."""
    attrs = Pango.AttrList()
    attrs.insert(Pango.attr_language_new(Pango.Language.from_string("zh-cn" if language == "zh" else language)))
    widget.set_attributes(attrs)


def label(text, *classes, **props):
    w = Gtk.Label(label=str(text), wrap=True, wrap_mode=Pango.WrapMode.WORD_CHAR,
                  justify=Gtk.Justification.CENTER, **props)
    localize(w)
    for c in classes:
        w.add_css_class(c)
    return w


def button(text, callback, *classes):
    b = Gtk.Button(label=str(text), halign=Gtk.Align.CENTER)
    localize(b.get_child())
    for c in ("pk-button", *(classes or ("pk-quiet",))):
        b.add_css_class(c)
    b.connect("clicked", lambda *_: callback())
    return b


class Window(Adw.ApplicationWindow):
    def __init__(self, app, path=None):
        super().__init__(application=app, title="Pouch", default_width=400, default_height=500)
        self.pkg = None
        self.busy = False
        self.icon = None
        self.icon_pending = False
        self.icon_slot = None
        self.redraw = lambda: None
        self.log_lines = []
        self.last_toast = None
        self.drop_area = None
        self.job = 0
        view = Adw.ToolbarView()
        header = Adw.HeaderBar(title_widget=Gtk.Label(label=""), decoration_layout="close:")
        header.pack_end(self.language_menu())
        view.add_top_bar(header)
        self.toasts = Adw.ToastOverlay()
        self.stack = Gtk.Stack(transition_type=Gtk.StackTransitionType.CROSSFADE, vhomogeneous=False)
        self.toasts.set_child(self.stack)
        view.set_content(self.toasts)
        self.set_content(view)
        drop = Gtk.DropTarget.new(Gdk.FileList, Gdk.DragAction.COPY)
        drop.connect("drop", self.on_drop)
        drop.connect("enter", self.on_hover, True)
        drop.connect("leave", self.on_hover, False)
        self.add_controller(drop)
        self.connect("close-request", self.on_close)
        if path:
            self.load(path)
        else:
            self.show_welcome()

    def show(self, *widgets):
        self.drop_area = None
        box = Gtk.Box(orientation=Gtk.Orientation.VERTICAL, spacing=14, valign=Gtk.Align.CENTER,
                      margin_start=28, margin_end=28, margin_top=8, margin_bottom=28)
        for w in widgets:
            box.append(w)
        page = Gtk.ScrolledWindow(hscrollbar_policy=Gtk.PolicyType.NEVER, child=box, vexpand=True)
        old = self.stack.get_visible_child()
        self.stack.add_child(page)
        self.stack.set_visible_child(page)
        if old:
            GLib.timeout_add(400, lambda: self.stack.remove(old))

    def language_menu(self):
        box = Gtk.Box(orientation=Gtk.Orientation.VERTICAL)
        popover = Gtk.Popover(child=box)
        popover.add_css_class("menu")
        self.menu = Gtk.MenuButton(label=language.upper(), popover=popover, tooltip_text=str(tr("language")))
        self.menu.add_css_class("flat")
        self.menu.add_css_class("pk-lang")

        def pick(_button, code):
            popover.popdown()
            save_language(code)
            self.menu.set_label(code.upper())
            self.menu.set_tooltip_text(str(tr("language")))
            self.redraw()
        for code, name in LANGS.items():
            item = Gtk.Button(label=name)
            item.add_css_class("flat")
            item.connect("clicked", pick, code)
            box.append(item)
        return self.menu

    def picture(self, size=96):
        """Package icon, or a neutral placeholder while it is being found."""
        img = Gtk.Image(pixel_size=size)
        slot = Gtk.Stack(transition_type=Gtk.StackTransitionType.CROSSFADE, transition_duration=220,
                         halign=Gtk.Align.CENTER)
        slot.add_named(img, "icon")
        if self.icon_pending:
            skeleton = Gtk.Box(width_request=size, height_request=size)
            skeleton.add_css_class("pk-skeleton")
            slot.add_named(skeleton, "skeleton")
            slot.set_visible_child_name("skeleton")
        else:
            self.fill(img)
        self.icon_slot = slot
        return slot

    def fill(self, img):
        if isinstance(self.icon, Gdk.Paintable):
            img.set_from_paintable(self.icon)
        elif self.icon:
            img.set_from_gicon(self.icon)
        else:
            img.set_from_icon_name(APP_ID)

    def toast(self, text):
        self.clear_toast()
        self.last_toast = Adw.Toast(title=str(text), use_markup=False, timeout=3)
        self.toasts.add_toast(self.last_toast)

    def clear_toast(self):
        if self.last_toast:
            self.last_toast.dismiss()
            self.last_toast = None

    def on_close(self, *_):
        if self.busy:
            self.toast(tr("busy"))
        return self.busy

    def on_hover(self, _target, *args):
        if self.drop_area:
            (self.drop_area.add_css_class if args[-1] else self.drop_area.remove_css_class)("over")
        return Gdk.DragAction.COPY

    def on_drop(self, _target, value, _x, _y):
        files = value.get_files()
        if self.busy or not files or not files[0].get_path():
            return False
        self.load(files[0].get_path())
        return True

    def show_welcome(self):
        self.job += 1  # drop results of a running scan
        self.icon = None
        self.icon_pending = False
        drop = Gtk.Box(orientation=Gtk.Orientation.VERTICAL, spacing=14)
        drop.add_css_class("pk-drop")
        for w in (self.picture(88), label(tr("drop"), "pk-title"),
                  label(tr("or_pick"), "pk-meta"),
                  button(tr("choose"), self.choose, "pk-main")):
            drop.append(w)
        self.redraw = self.show_welcome
        self.show(drop, label("deb, flatpak, flatpakref, AppImage", "pk-meta"))
        self.drop_area = drop

    def choose(self):
        flt = Gtk.FileFilter(name=str(tr("packages")))
        for ext in KINDS:
            flt.add_suffix(ext[1:])
        filters = Gio.ListStore.new(Gtk.FileFilter)
        filters.append(flt)
        dialog = Gtk.FileDialog(title=str(tr("choose")), filters=filters, default_filter=flt)

        def done(d, result):
            try:
                self.load(d.open_finish(result).get_path())
            except GLib.Error:
                pass
        dialog.open(self, None, done)

    def load(self, path):
        self.job += 1
        job = self.job
        self.icon = None
        self.icon_pending = False
        spinner = Gtk.Spinner(spinning=True, width_request=28, height_request=28, halign=Gtk.Align.CENTER)
        self.redraw = lambda: None
        self.show(spinner, label(tr("reading"), "pk-meta"))

        def current(fn, *args):
            GLib.idle_add(lambda: fn(*args) and False if job == self.job else False)

        def work():
            try:
                pkg = inspect(path)
            except PackageError as e:
                current(self.show_error, e.args[0])
                return
            except Exception as e:
                current(self.show_error, tr("unexpected", e=e))
                return
            app = load_app(pkg.launcher) if pkg.launcher else None
            if app and app.get_icon():
                pkg.name = app.get_name()
                current(self.show_info, pkg, app.get_icon())
                return
            if pkg.kind != "deb":
                current(self.show_info, pkg, texture(pkg.icon))
                return
            current(self.show_info, pkg, None, True)
            try:
                name, icon = look_of_deb(path)
            except OSError:
                name, icon = "", None
            current(self.decorate, name, icon)
        threading.Thread(target=work, daemon=True).start()

    def decorate(self, name, icon):
        """Icon and name arrive late; put them on whichever screen is showing."""
        self.icon_pending = False
        self.icon = texture(icon)
        self.fill(self.icon_slot.get_child_by_name("icon"))
        self.icon_slot.set_visible_child_name("icon")
        if name:
            self.pkg.name = name
            self.info_title.set_label(name)

    def meta(self, pkg):
        return label("  ".join(x for x in (KIND_LABEL[pkg.kind], pkg.version) if x), "pk-meta")

    def show_info(self, pkg, icon=None, pending=False):
        self.pkg = pkg
        self.icon = icon or self.icon
        self.icon_pending = pending or self.icon_pending
        self.redraw = lambda: self.show_info(pkg)
        self.info_title = label(pkg.name, "pk-title")
        widgets = [self.picture(), self.info_title, self.meta(pkg)]
        if pkg.summary:
            widgets.append(label(pkg.summary, lines=3, ellipsize=Pango.EllipsizeMode.END))
        if pkg.installed and pkg.version and pkg.installed != pkg.version:
            widgets.append(label(tr("installed_version", v=pkg.installed), "pk-meta"))
        if pkg.extras:
            extra = label(tr("extras", n=len(pkg.extras)), "pk-meta")
            extra.set_tooltip_text(", ".join(pkg.extras[:40]))
            widgets.append(extra)
        if pkg.problem:
            widgets += [label(pkg.problem, "pk-warn"), button(tr("choose_other"), self.show_welcome, "pk-main")]
        else:
            if pkg.removes:
                widgets.append(label(tr("removes", names=", ".join(pkg.removes)), "pk-warn"))
            self.action = Gtk.Box(halign=Gtk.Align.CENTER, margin_top=10)
            self.action.append(button(tr(pkg.action), self.start, "pk-main"))
            widgets += [self.action, label(tr("trust"), "pk-meta")]
        self.show(*widgets)

    def start(self):
        if self.busy:
            return
        self.busy = True
        self.menu.set_sensitive(False)
        pkg = self.pkg
        self.log_lines = []
        # Progress fills in place of the button, so nothing else moves.
        bar = Gtk.ProgressBar(pulse_step=.06)
        bar.add_css_class("pk-bar")
        phase = label(tr("preparing"), valign=Gtk.Align.CENTER)
        phase.add_css_class("pk-phase")
        slot = Gtk.Overlay(child=bar)
        slot.add_overlay(phase)
        self.action.remove(self.action.get_first_child())
        self.action.append(slot)
        state = {"value": None}

        def pulse():
            if self.busy and state["value"] is None:
                bar.pulse()
            return self.busy
        GLib.timeout_add(110, pulse)

        def set_progress(value, text):
            state["value"] = value
            if value is not None:
                bar.set_fraction(min(value, 1))
            phase.set_label(with_percent(text, value))
            return False

        def finish(fn, *args):
            self.busy = False
            self.menu.set_sensitive(True)
            self.clear_toast()
            fn(*args)
            return False

        def work():
            try:
                launcher = install(pkg, lambda v, t: GLib.idle_add(set_progress, v, t), self.log_lines.append)
            except Cancelled:
                GLib.idle_add(finish, self.cancelled)
            except PackageError as e:
                GLib.idle_add(finish, self.show_error, e.args[0])
            except Exception as e:
                GLib.idle_add(finish, self.show_error, tr("unexpected", e=e))
            else:
                GLib.idle_add(finish, self.show_done, launcher)
        threading.Thread(target=work, daemon=True).start()

    def cancelled(self):
        self.show_info(self.pkg)
        self.toast(tr("cancelled"))

    def show_done(self, launcher):
        self.redraw = lambda: self.show_done(launcher)
        self.info_title = label(self.pkg.name, "pk-title")
        widgets = [self.picture(), self.info_title, self.meta(self.pkg),
                   label(tr("updated" if self.pkg.action == "update" else "installed"), margin_bottom=10)]
        app = load_app(launcher) if launcher else None
        if app:
            def open_app():
                try:
                    app.launch([], self.get_display().get_app_launch_context())
                    self.close()
                except GLib.Error as e:
                    self.toast(tr("cannot_open", e=e.message))
            widgets.append(button(tr("open"), open_app, "pk-main"))
        widgets.append(button(tr("close"), self.close))
        self.show(*widgets)

    def show_error(self, text, log=None):
        if log is None:
            log = "\n".join(self.log_lines[-200:])
        self.redraw = lambda: self.show_error(text, log)
        if "404 " in log:
            hint = [label(tr("stale"))]
        else:
            hint = []
        widgets = [Gtk.Image(icon_name="dialog-warning-symbolic", pixel_size=48), label(tr("error"), "pk-title"), label(text), *hint]
        if log:
            body = Gtk.Label(label=log, wrap=True, wrap_mode=Pango.WrapMode.CHAR, selectable=True, xalign=0)
            body.add_css_class("monospace")
            body.add_css_class("pk-log")
            scroll = Gtk.ScrolledWindow(child=body, min_content_height=150)
            widgets.append(Gtk.Expander(label=str(tr("details")), child=scroll))
        widgets.append(button(tr("choose_other"), self.show_welcome, "pk-main"))
        self.log_lines = []
        self.show(*widgets)


class App(Adw.Application):
    def __init__(self):
        super().__init__(application_id=APP_ID, flags=Gio.ApplicationFlags.HANDLES_OPEN)

    def do_startup(self):
        Adw.Application.do_startup(self)
        css = Gtk.CssProvider()
        css.load_from_string(CSS)
        Gtk.StyleContext.add_provider_for_display(
            Gdk.Display.get_default(), css, Gtk.STYLE_PROVIDER_PRIORITY_APPLICATION)

    def do_activate(self):
        Window(self).present()

    def do_open(self, files, _count, _hint):
        for f in files:
            Window(self, f.get_path() or "").present()


if __name__ == "__main__":
    if "--version" in sys.argv[1:]:
        print("Pouch", VERSION)
        sys.exit()
    sys.exit(App().run(sys.argv))
