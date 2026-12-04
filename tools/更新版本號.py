# -*- coding: utf-8 -*-
"""
更新網頁引用 CSS／JS 時的版本號（避免瀏覽器用到舊的快取檔）。

為什麼需要這個：
    瀏覽器會把 .css 和 .js 暫存起來（GitHub Pages 預設存 10 分鐘），
    所以改完程式推上去之後，使用者有可能拿到「新的 HTML ＋ 舊的 JS」，
    畫面就會壞掉（例如篩選鈕消失）。
    解法是在網址後面加一段版本號，例如 assets/site.js?v=a1b2c3d4，
    內容一變版本號就變，瀏覽器就知道要重新抓。

什麼時候要跑：
    改過 assets/ 或 data/ 裡的檔案之後，推上 GitHub 之前跑一次。
    最後會順便產生每隻貓的網頁（cat/<id>.html）和 sitemap.xml，見 tools/產生貓咪頁.py；
    再把首頁、列表頁的貓咪卡片等內容預先寫進 HTML，見 tools/預先寫入內容.py。

怎麼跑（在專案資料夾開終端機）：
    python tools/更新版本號.py

版本號是檔案內容的 hash，內容沒變就不會變，
所以沒改到的檔案，使用者的快取會繼續沿用，不會白白重抓。
"""
import hashlib
import io
import os
import re
import sys

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))


def file_hash(path):
    """取檔案內容的前 8 碼 hash 當版本號。"""
    with open(path, "rb") as f:
        return hashlib.sha1(f.read()).hexdigest()[:8]


def check_font():
    """順便檢查網站有沒有字沒收進精簡字型裡。

    精簡字型的代價是「加了新字可能要重做」，所以這裡自動幫忙盯著：
    有缺字就提醒該跑 tools/產生字型.py，沒缺字就不用管。
    缺字不會讓網站壞掉，只是那幾個字會用電腦內建的字型顯示。
    """
    font_path = os.path.join("assets", "fonts", "huninn-subset.woff2")
    if not os.path.exists(font_path):
        return
    try:
        from fontTools.ttLib import TTFont
    except ImportError:
        return

    try:
        have = set()
        f = TTFont(font_path, lazy=True)
        for table in f["cmap"].tables:
            have.update(table.cmap.keys())
        f.close()
    except Exception:
        return

    import glob as _glob
    import re as _re

    need = set()
    for pat in ("*.html", "data/*.js"):
        for path in _glob.glob(pat):
            s = io.open(path, encoding="utf-8", errors="replace").read()
            if path.endswith(".html"):
                s = _re.sub(r"<(script|style)[^>]*>.*?</\1>", " ", s, flags=_re.S | _re.I)
                s = _re.sub(r"<[^>]+>", " ", s)
            need.update(s)

    def is_chinese(c):
        """只看中文字與中文標點。
        emoji（🐾 這類）本來就不該收進中文字型，電腦會用自己的 emoji 字型顯示，
        所以不算缺字。"""
        o = ord(c)
        return (0x3000 <= o <= 0x303F      # 中文標點
                or 0x3400 <= o <= 0x4DBF   # 擴充 A 區
                or 0x4E00 <= o <= 0x9FFF   # 常用漢字
                or 0xFF00 <= o <= 0xFF65)  # 全形英數標點

    missing = sorted(c for c in need if is_chinese(c) and ord(c) not in have)
    if missing:
        print()
        print("⚠️  有 " + str(len(missing)) + " 個字不在精簡字型裡：")
        print("    " + "".join(missing[:60]) + ("…" if len(missing) > 60 else ""))
        print("    這幾個字會用電腦內建的字型顯示（不會壞，只是看起來不一樣）。")
        print("    想讓它們也用圓體，跑一次：python tools/產生字型.py")
    else:
        print()
        print("字型檢查：網站用到的字都有收錄，不用重做字型。")


def check_css_braces():
    """檢查 CSS 的大括號有沒有成對。

    多一個或少一個 }，瀏覽器不會報錯，只會「默默丟掉下一條規則」，
    畫面就少了某個樣式卻找不到原因（2026-10-13 真的遇過：
    一個多餘的 } 把單隻貓頁的白卡片整條吃掉）。
    """
    for path in ("assets/style.css",):
        if not os.path.exists(path):
            continue
        s = io.open(path, encoding="utf-8").read()
        body = re.sub(r"/\*.*?\*/", lambda m: re.sub(r"[^\n]", " ", m.group(0)), s, flags=re.S)
        depth, line, problems = 0, 1, []
        for ch in body:
            if ch == "\n":
                line += 1
            elif ch == "{":
                depth += 1
            elif ch == "}":
                depth -= 1
                if depth < 0:
                    problems.append("第 %d 行多了一個 }" % line)
                    depth = 0
        if depth > 0:
            problems.append("檔案結尾還有 %d 個 { 沒有關起來" % depth)
        if problems:
            print()
            print("⚠️  " + path + " 的大括號不成對，會讓後面的樣式失效：")
            for p in problems:
                print("    " + p)


def stamp_photos():
    """貓咪照片的網址是 site.js 組出來的，HTML 裡看不到，加不了版本號。

    換照片時檔名不變（cream-1.jpg 永遠叫 cream-1.jpg），
    所以把 images/cats、images/adopted、images/tips 的內容算成一個 hash，
    寫進 site.js 的 PHOTO_V，換圖後使用者才會重新抓。
    """
    h = hashlib.sha1()
    # images/tips 底下是一篇一個資料夾（養貓小知識的圖解手冊），所以要往下找
    for name in sorted(os.listdir("images")):
        if name.startswith(("game-", "shop-")) and os.path.isfile(os.path.join("images", name)):
            with open(os.path.join("images", name), "rb") as f:
                h.update(name.encode("utf-8"))
                h.update(f.read())
    for folder in ("images/cats", "images/adopted", "images/tips"):
        if not os.path.isdir(folder):
            continue
        for root, dirs, files in os.walk(folder):
            dirs.sort()
            for name in sorted(files):
                with open(os.path.join(root, name), "rb") as f:
                    h.update(name.encode("utf-8"))
                    h.update(f.read())
    ver = h.hexdigest()[:8]
    path = os.path.join("assets", "site.js")
    s = io.open(path, encoding="utf-8").read()
    new = re.sub(r"var PHOTO_V = '\?v=[0-9a-zA-Z_]+'",
                 "var PHOTO_V = '?v=" + ver + "'", s)
    if new != s:
        io.open(path, "w", encoding="utf-8").write(new)
        print("貓咪照片版本號 →", ver)


def stamp_hero():
    """頁首橫幅的網址是 site.js 組出來的，HTML 裡看不到，加不了版本號。

    橫幅換新圖時檔名不變（snow-d.jpg 永遠叫 snow-d.jpg），
    所以這裡把 images/hero/ 全部檔案的內容算成一個 hash，
    寫進 site.js 的 '?v=...'，換圖後使用者才會重新抓。
    """
    folder = os.path.join("images", "hero")
    if not os.path.isdir(folder):
        return
    h = hashlib.sha1()
    for name in sorted(os.listdir(folder)):
        with open(os.path.join(folder, name), "rb") as f:
            h.update(name.encode("utf-8"))
            h.update(f.read())
    ver = h.hexdigest()[:8]

    path = os.path.join("assets", "site.js")
    s = io.open(path, encoding="utf-8").read()
    new = re.sub(r"var HERO_V = '\?v=[0-9a-zA-Z_]+'",
                 "var HERO_V = '?v=" + ver + "'", s)
    if new != s:
        io.open(path, "w", encoding="utf-8").write(new)
    print("頁首橫幅版本號：v=" + ver)


def check_data_js():
    """data/*.js 有語法錯誤時，網頁那一區會整個空白，但不會有任何錯誤提示，
    所以每次先用 node 讀一遍（2026-12-04 news.js 內文多了一個真的換行，最新消息整個消失才加的）。
    有錯就停下來，不要把壞掉的資料上傳。"""
    import subprocess
    bad = []
    for name in sorted(os.listdir("data")):
        if not name.endswith(".js"):
            continue
        r = subprocess.run(["node", "-e", "global.window={};require('./data/" + name + "')"],
                           capture_output=True, text=True, encoding="utf-8", errors="replace")
        if r.returncode != 0:
            lines = [l for l in r.stderr.splitlines() if l.strip()]
            bad.append("data/" + name + "：" + " / ".join(lines[:3]))
    if bad:
        print("⚠️  資料檔有語法錯誤，網頁讀不到，先修好再跑：")
        for b in bad:
            print("    " + b)
        print("    常見原因：字串裡有真的換行（要寫成 \\n）、少了逗號或引號")
        sys.exit(1)


def main():
    os.chdir(ROOT)
    check_data_js()
    check_css_braces()
    stamp_hero()
    stamp_photos()

    # 要加版本號的檔案：CSS、JS、字型，還有圖片
    # 圖片也要，因為換圖時常常沿用同一個檔名（例如重做設計稿後換掉 step-5.jpg），
    # 沒有版本號的話使用者會繼續看到舊圖。
    targets = {}
    for folder in ("assets", "data", "assets/fonts", "images", "images/bg"):
        if not os.path.isdir(folder):
            continue
        for name in sorted(os.listdir(folder)):
            if name.endswith((".css", ".js", ".woff2", ".jpg", ".jpeg", ".png", ".webp", ".svg")):
                rel = folder + "/" + name
                targets[rel] = file_hash(rel)

    if not targets:
        print("找不到要處理的檔案")
        return

    # 字型是在 CSS 裡用 url() 引用的，HTML 看不到，所以先處理 CSS。
    # 順序很重要：先把字型版本號寫進 CSS，CSS 的 hash 才會跟著變，
    # 這樣瀏覽器重抓 CSS 時就會看到新的字型網址。
    for css in [p for p in targets if p.endswith(".css")]:
        s = io.open(css, encoding="utf-8").read()
        new = s
        for font in [p for p in targets if p.endswith(".woff2")]:
            name = os.path.basename(font)
            new = re.sub(
                r'(url\("fonts/' + re.escape(name) + r')(\?v=[0-9a-f]+)?(")',
                lambda m: m.group(1) + "?v=" + targets[font] + m.group(3),
                new,
            )
        # CSS 裡用到的背景插畫（url("../images/bg/xxx.jpg")）也要加版本號，
        # 重做插畫沿用同一個檔名時，使用者才不會看到舊圖
        for img in [p for p in targets if p.startswith("images/")]:
            new = re.sub(
                r'(url\("\.\./' + re.escape(img) + r')(\?v=[0-9a-f]+)?(")',
                lambda m, img=img: m.group(1) + "?v=" + targets[img] + m.group(3),
                new,
            )
        if new != s:
            io.open(css, "w", encoding="utf-8").write(new)
            targets[css] = file_hash(css)       # 內容變了，重算一次

    pattern = re.compile(
        r'((?:src|href)=")(' + "|".join(re.escape(p) for p in targets) + r')(\?v=[0-9a-f]+)?(")'
    )

    changed = 0
    for name in sorted(os.listdir(".")):
        if not name.endswith(".html"):
            continue
        s = io.open(name, encoding="utf-8").read()
        new = pattern.sub(
            lambda m: m.group(1) + m.group(2) + "?v=" + targets[m.group(2)] + m.group(4), s
        )
        if new != s:
            io.open(name, "w", encoding="utf-8").write(new)
            changed += 1

    print("版本號：")
    for path, h in targets.items():
        print("  " + path.ljust(28) + " v=" + h)
    print()
    print("更新了 " + str(changed) + " 個網頁")

    check_font()

    # 每隻貓自己的網頁（cat/<id>.html）和 sitemap.xml 是照 cat.html 和 data/cats.js 產生的，
    # 要在上面把 cat.html 的版本號更新完之後才做，產生出來的頁面版本號才會是新的。
    print()
    import importlib.util
    spec = importlib.util.spec_from_file_location(
        "gen_cat_pages", os.path.join(ROOT, "tools", "產生貓咪頁.py"))
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    mod.main()

    # 首頁、列表頁由 JavaScript 填的內容（貓咪卡片、數字、消息、小知識），
    # 也預先寫進 HTML，不跑程式的搜尋引擎、AI 也讀得到（2026-11-30，見 tools/預先寫入內容.py）。
    # 要放在最後：用的是上面更新完版本號的網頁和資料。
    print()
    spec = importlib.util.spec_from_file_location(
        "prerender", os.path.join(ROOT, "tools", "預先寫入內容.py"))
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    mod.main()


if __name__ == "__main__":
    sys.stdout.reconfigure(encoding="utf-8", errors="replace")
    main()
