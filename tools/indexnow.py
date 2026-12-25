"""Avvisa Bing (IndexNow) delle pagine nuove o modificate.

Uso:
  python3 tools/indexnow.py <commit_da> <commit_a>   pagine cambiate tra due commit
  python3 tools/indexnow.py --tutte                  tutte le pagine della sitemap
"""
import json, re, subprocess, sys, urllib.request
from pathlib import Path
from urllib.parse import quote

HOST = "prosperialfonso.com"
BASE = f"https://{HOST}/"
KEY = "5d1e61d6852814cf177169f6a1a42371"


def url_da_file(path):
    if not path.endswith(".html") or path.startswith((".", "tools/", "_")):
        return None
    if not Path(path).exists():
        return None
    if path == "index.html":
        return BASE
    if path.endswith("/index.html"):
        path = path[: -len("index.html")]
    return BASE + quote(path)


def pagine_cambiate(da, a):
    out = subprocess.run(["git", "diff", "--name-only", da, a],
                         capture_output=True, text=True, check=True).stdout
    urls = {url_da_file(p.strip()) for p in out.splitlines()}
    if "sitemap.xml" in out:
        urls.add(BASE + "sitemap.xml")
    return sorted(u for u in urls if u)


def pagine_sitemap():
    return re.findall(r"<loc>([^<]+)</loc>", Path("sitemap.xml").read_text())


def main():
    if sys.argv[1:] == ["--tutte"]:
        urls = pagine_sitemap()
    elif len(sys.argv) == 3:
        urls = pagine_cambiate(sys.argv[1], sys.argv[2])
    else:
        sys.exit(__doc__)
    urls = [u for u in urls if not u.endswith("sitemap.xml")]
    if not urls:
        print("Nessuna pagina da segnalare")
        return
    body = json.dumps({"host": HOST, "key": KEY,
                       "keyLocation": f"{BASE}{KEY}.txt",
                       "urlList": urls[:10000]}).encode()
    req = urllib.request.Request("https://api.indexnow.org/indexnow", data=body,
                                 headers={"Content-Type": "application/json; charset=utf-8"})
    with urllib.request.urlopen(req, timeout=30) as r:
        print(f"IndexNow: {r.status}, {len(urls)} pagine")
    for u in urls:
        print(" ", u)


if __name__ == "__main__":
    main()
