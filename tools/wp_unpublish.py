"""公式サイトの「エビカニニュース｜…のまとめ」記事を、すべて下書き（非公開）に戻す。削除はしない。
環境変数 WP_USER / WP_APP_PASSWORD（GitHub Actions の Secrets）を使う。"""
import os, sys, urllib.parse
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from wp_digest import req
q = urllib.parse.urlencode({"search": "エビカニニュース", "status": "publish", "context": "edit",
                            "per_page": 100, "_fields": "id,title,status,link"})
posts = [p for p in req("GET", "/news?" + q) if p["title"].get("raw", "").startswith("エビカニニュース｜")]
print(f"対象 {len(posts)} 件")
for p in posts:
    req("POST", f"/news/{p['id']}", data={"status": "draft"})
    print("下書きに戻しました:", p["id"], p["title"]["raw"])
