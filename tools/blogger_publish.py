#!/usr/bin/env python3
"""Blogger API 로 블로그 글을 예약 게시한다.

대기열: blog/YYYYMMDD/queue.json
  [{"id": "p1", "title": "...", "labels": ["연금"], "html_file": "p1.html",
    "publish_at": "2026-11-30T10:00:00+09:00"}]
결과: blog/YYYYMMDD/published.json  (id -> {post_id, url, status})
환경변수: BLOGGER_CLIENT_ID, BLOGGER_CLIENT_SECRET, BLOGGER_REFRESH_TOKEN
          BLOGGER_BLOG_ID(기본 7784030428288542541), BLOGGER_CHECK=1 이면 점검만
"""
import json, os, sys, urllib.parse, urllib.request, urllib.error
from datetime import datetime, timedelta, timezone

BLOG_ID = os.environ.get("BLOGGER_BLOG_ID", "7784030428288542541")
API = "https://www.googleapis.com/blogger/v3"
KST = timezone(timedelta(hours=9))


def call(url, data=None, headers=None, method=None):
    req = urllib.request.Request(url, data=data, headers=headers or {}, method=method)
    try:
        with urllib.request.urlopen(req, timeout=60) as r:
            return json.loads(r.read().decode() or "{}")
    except urllib.error.HTTPError as e:
        body = e.read().decode()[:300]
        raise SystemExit(f"HTTP {e.code} {url.split('?')[0]}: {body}")


def access_token():
    d = urllib.parse.urlencode({
        "client_id": os.environ["BLOGGER_CLIENT_ID"],
        "client_secret": os.environ["BLOGGER_CLIENT_SECRET"],
        "refresh_token": os.environ["BLOGGER_REFRESH_TOKEN"],
        "grant_type": "refresh_token"}).encode()
    return call("https://oauth2.googleapis.com/token", d,
                {"Content-Type": "application/x-www-form-urlencoded"})["access_token"]


def main(root):
    tok = access_token()
    auth = {"Authorization": f"Bearer {tok}"}
    info = call(f"{API}/blogs/{BLOG_ID}", headers=auth)
    print("블로그:", info.get("name"), info.get("url"))
    if os.environ.get("BLOGGER_CHECK") == "1":
        print("점검 OK (토큰·블로그 접근 정상)")
        return 0
    existing = set()
    q = urllib.parse.urlencode({"status": ["live", "scheduled", "draft"], "maxResults": 50,
                                "fields": "items(title)"}, doseq=True)
    for p in call(f"{API}/blogs/{BLOG_ID}/posts?{q}", headers=auth).get("items", []):
        existing.add(p["title"])
    failed = 0
    base = os.path.join(root, "blog")
    for day in sorted(os.listdir(base)) if os.path.isdir(base) else []:
        qf = os.path.join(base, day, "queue.json")
        if not os.path.exists(qf):
            continue
        pf = os.path.join(base, day, "published.json")
        done = json.load(open(pf)) if os.path.exists(pf) else {}
        for it in json.load(open(qf)):
            if it["id"] in done:
                continue
            if it["title"] in existing:  # 중복 방지
                done[it["id"]] = {"status": "already-exists"}
                continue
            html = open(os.path.join(base, day, it["html_file"]), encoding="utf-8").read()
            when = datetime.fromisoformat(it["publish_at"]).astimezone(timezone.utc)
            body = {"kind": "blogger#post", "title": it["title"], "content": html,
                    "labels": it.get("labels", [])}
            if when > datetime.now(timezone.utc):
                body["published"] = when.strftime("%Y-%m-%dT%H:%M:%S.000Z")
            try:
                r = call(f"{API}/blogs/{BLOG_ID}/posts", json.dumps(body).encode(),
                         {**auth, "Content-Type": "application/json"}, "POST")
                done[it["id"]] = {"post_id": r["id"], "url": r.get("url"), "status": r.get("status")}
                print("등록:", it["title"], r.get("status"), r.get("url"))
            except SystemExit as e:
                failed += 1
                print("실패:", it["title"], e)
        json.dump(done, open(pf, "w"), ensure_ascii=False, indent=1)
    return 1 if failed else 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1] if len(sys.argv) > 1 else "."))
