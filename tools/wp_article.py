"""オリジナル記事（articles/<名前>/article.md）を公式サイト（WordPress）の「最新情報」に写真付きで投稿する。

usage:
  python3 -I tools/wp_article.py articles/<名前> [--dry-run]

article.md : 1行目「# タイトル」。## 見出し、### 小見出し、- 箇条書き、![キャプション](images/x.jpg)、[文字](URL) に対応。
meta.json  : {"status": "publish" | "draft", "featured": "images/x.jpg"}
同じタイトルの記事がすでにあれば上書きする。写真は同名のものがあれば再アップロードしない。
"""
import argparse, html, json, os, re, sys
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import wp_digest as wp
import uuid

RAW = "https://raw.githubusercontent.com/ebikanifes/ebikani-news/main/"


def upload(path, alt):
    """メディアにアップロード（ブラウザと同じ multipart 形式）。サーバーに断られたら GitHub 上の画像URLを使う。"""
    name = os.path.basename(path)
    try:
        found = wp.find_media(name)
        if found:
            return found
        b = uuid.uuid4().hex
        data = open(path, "rb").read()
        body = (f"--{b}\r\nContent-Disposition: form-data; name=\"file\"; filename=\"{name}\"\r\n"
                f"Content-Type: image/jpeg\r\n\r\n").encode() + data + f"\r\n--{b}--\r\n".encode()
        m = wp.req("POST", "/media", raw=body, headers={"Content-Type": f"multipart/form-data; boundary={b}"})
        try:
            wp.req("POST", f"/media/{m['id']}", data={"alt_text": alt})
        except Exception:
            pass
        return m["id"], m["source_url"]
    except Exception as err:
        print(f"写真のアップロードができなかったため、GitHub上の画像を表示します：{name}（{err}）", file=sys.stderr)
        return None, RAW + os.path.relpath(path, wp.ROOT)

IMG = re.compile(r"^!\[(.*?)\]\((.+?)\)$")
LINK = re.compile(r"\[([^\]]+)\]\((https?://[^)]+)\)")


def inline(t):
    out, pos = [], 0
    for m in LINK.finditer(t):
        out.append(html.escape(t[pos:m.start()]))
        out.append(f'<a href="{html.escape(m.group(2))}" target="_blank" rel="noopener">{html.escape(m.group(1))}</a>')
        pos = m.end()
    out.append(html.escape(t[pos:]))
    return "".join(out)


def render(lines, img_url):
    parts, items = [], []
    def flush():
        if items:
            parts.append("<ul>" + "".join(f"<li>{inline(i)}</li>" for i in items) + "</ul>")
            items.clear()
    for line in lines:
        s = line.strip()
        if not s:
            flush(); continue
        if s.startswith("- "):
            items.append(s[2:]); continue
        flush()
        m = IMG.match(s)
        if m:
            cap, src = m.groups()
            parts.append(f'<figure><img src="{html.escape(img_url(src))}" alt="{html.escape(cap)}" />'
                         f'<figcaption>{html.escape(cap)}</figcaption></figure>')
        elif s.startswith("### "):
            parts.append(f"<h3>{inline(s[4:])}</h3>")
        elif s.startswith("## "):
            parts.append(f"<h2>{inline(s[3:])}</h2>")
        else:
            parts.append(f"<p>{inline(s)}</p>")
    flush()
    return "\n".join(parts)


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("dir")
    ap.add_argument("--dry-run", action="store_true")
    a = ap.parse_args()
    d = os.path.join(wp.ROOT, a.dir) if not os.path.isabs(a.dir) else a.dir
    lines = open(os.path.join(d, "article.md"), encoding="utf-8").read().splitlines()
    meta = json.load(open(os.path.join(d, "meta.json"), encoding="utf-8"))
    assert lines[0].startswith("# "), "1行目は「# タイトル」にしてください"
    title, body = lines[0][2:].strip(), lines[1:]
    media = {}

    def img_url(src):
        if a.dry_run:
            return "https://raw.githubusercontent.com/ebikanifes/ebikani-news/main/" + os.path.relpath(os.path.join(d, src), wp.ROOT)
        if src not in media:
            alt = next((m.group(1) for m in map(IMG.match, (l.strip() for l in body)) if m and m.group(2) == src), title)
            media[src] = upload(os.path.join(d, src), alt)
        return media[src][1]

    content = render(body, img_url)
    if a.dry_run:
        print(title); print(content); return
    post = {"title": title, "content": content, "status": meta.get("status", "draft")}
    if meta.get("featured"):
        img_url(meta["featured"])
        if media[meta["featured"]][0]:
            post["featured_media"] = media[meta["featured"]][0]
    same, _ = wp.find_digests(title)
    if same:
        r = wp.req("POST", f"/news/{same}", data=post)
        print(f"更新しました：{title} {r.get('link')} ({r.get('status')})")
    else:
        r = wp.req("POST", "/news", data=post)
        print(f"投稿しました：{title} {r.get('link')} ({r.get('status')})")


if __name__ == "__main__":
    main()
