# -*- coding: utf-8 -*-
"""
把首頁、列表頁「由 JavaScript 填進去的內容」預先寫進 HTML。

為什麼需要這個（2026-11-30）：
    首頁的「等家的貓咪」「找到家的貓」「最新消息」「養貓小知識」和那兩個數字，
    原本 HTML 裡只有空框框，要等瀏覽器跑 assets/site.js 才會填上。
    人看起來沒差，但不跑程式的訪客（Bing、AI 搜尋、各種預覽工具）只看到空框框；
    Google 雖然會跑程式，也比較慢、不保證。
    這支程式讓 Chrome 在背景（無頭模式）把網頁畫好，再把畫好的那幾塊存回 HTML。
    訪客打開時 site.js 還是會照原樣重畫一次，所以畫面跟以前一模一樣。

什麼時候要跑：
    不用自己跑。tools/更新版本號.py 最後會自動呼叫這支。

怎麼知道要寫哪幾塊：
    下面的 TARGETS。HTML 裡會用註解把那一塊包起來：
        <!--預先寫入 cat-list--> ...畫好的內容... <!--/預先寫入-->
    之後每次都只換註解中間那段。註解和中間內容不要手改，下次跑會被蓋掉。
    第一次遇到沒有註解的頁面，會自動找到那個 id 的區塊包起來。

需要電腦裡有 Chrome 或 Edge；找不到就略過（網站照樣能用，只是沒有預先寫入）。
"""
import functools
import http.server
import io
import os
import re
import shutil
import subprocess
import tempfile
import threading

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))

# 哪一頁、哪幾個 id 要預先寫入
TARGETS = {
    "index.html":   ["stat-wait", "stat-adopted", "cat-list", "adopted-strip", "news-list", "tip-list"],
    "cats.html":    ["stat-wait", "stat-adopted", "cat-list", "adopted-strip"],
    "adopted.html": ["adopted-years", "adopted-list"],
    "news.html":    ["news-list"],
    "tips.html":    ["tip-featured", "tip-list"],
    "games.html":   ["game-list"],
}

BROWSERS = [
    r"C:\Program Files\Google\Chrome\Application\chrome.exe",
    r"C:\Program Files (x86)\Google\Chrome\Application\chrome.exe",
    r"C:\Program Files (x86)\Microsoft\Edge\Application\msedge.exe",
    r"C:\Program Files\Microsoft\Edge\Application\msedge.exe",
]

MARK = re.compile(r'<!--預先寫入 ([\w-]+)-->(.*?)<!--/預先寫入-->', re.S)


def find_element(s, el_id):
    """在 HTML 字串裡找 id=el_id 的元素，回傳 (開始, 結束) 位置；找不到回傳 None。
    靠數同名標籤的開、關來找結尾，所以裡面再包 div 也沒關係。"""
    m = re.search(r'<([a-zA-Z0-9]+)\b[^>]*\bid="' + re.escape(el_id) + r'"[^>]*>', s)
    if not m:
        return None
    tag = m.group(1).lower()
    tok = re.compile(r'<(/?)' + tag + r'\b[^>]*>', re.I)
    depth, pos = 1, m.end()
    while depth:
        t = tok.search(s, pos)
        if not t:
            return None
        depth += -1 if t.group(1) else 1
        pos = t.end()
    return m.start(), pos


def serve():
    """在本機開一個暫時的小網站（跟 python -m http.server 一樣），回傳 (伺服器, 網址開頭)。"""
    class Quiet(http.server.SimpleHTTPRequestHandler):
        def log_message(self, *a):
            pass
    h = functools.partial(Quiet, directory=ROOT)
    srv = http.server.ThreadingHTTPServer(("127.0.0.1", 0), h)
    threading.Thread(target=srv.serve_forever, daemon=True).start()
    return srv, "http://127.0.0.1:%d/" % srv.server_address[1]


def render(browser, url, profile):
    """讓 Chrome 在背景打開網頁、跑完 JavaScript，回傳畫好的 HTML。
    視窗寬度用電腦版（等家的貓咪頁電腦版會一次列出全部的貓）。"""
    r = subprocess.run(
        [browser, "--headless=new", "--disable-gpu", "--no-first-run",
         "--user-data-dir=" + profile, "--window-size=1280,900",
         "--virtual-time-budget=5000", "--dump-dom", url],
        capture_output=True, timeout=90)
    return r.stdout.decode("utf-8", "replace")


def main():
    os.chdir(ROOT)
    browser = next((b for b in BROWSERS if os.path.exists(b)), None)
    if not browser:
        print("預先寫入內容：找不到 Chrome／Edge，這次略過（網站照樣能用）")
        return

    srv, base = serve()
    profile = tempfile.mkdtemp(prefix="prerender-")
    changed, problems = 0, []
    try:
        for page, ids in TARGETS.items():
            src = io.open(page, encoding="utf-8", newline="").read()

            # 第一次：還沒有註解的區塊，先包起來
            new = src
            for el_id in ids:
                if ("<!--預先寫入 " + el_id + "-->") in new:
                    continue
                span = find_element(new, el_id)
                if not span:
                    problems.append(page + " 找不到 id=" + el_id)
                    continue
                a, b = span
                new = new[:a] + "<!--預先寫入 " + el_id + "-->" + new[a:b] + "<!--/預先寫入-->" + new[b:]

            dom = render(browser, base + page, profile)
            if "</html>" not in dom:
                problems.append(page + " Chrome 沒有畫出來，這頁這次略過")
                continue

            def swap(m):
                el_id = m.group(1)
                span = find_element(dom, el_id)
                if not span:
                    problems.append(page + " 畫好的網頁裡找不到 id=" + el_id + "（保留原本的）")
                    return m.group(0)
                html = dom[span[0]:span[1]]
                return "<!--預先寫入 " + el_id + "-->" + html + "<!--/預先寫入-->"

            new = MARK.sub(swap, new)
            if new != src:
                io.open(page, "w", encoding="utf-8", newline="").write(new)
                changed += 1
    finally:
        srv.shutdown()
        shutil.rmtree(profile, ignore_errors=True)

    print("預先寫入內容：更新了 " + str(changed) + " 個網頁（首頁、列表頁的貓咪、消息、小知識）")
    for p in problems:
        print("  ⚠️  " + p)


if __name__ == "__main__":
    import sys
    sys.stdout.reconfigure(encoding="utf-8", errors="replace")
    main()
