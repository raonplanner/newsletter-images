#!/usr/bin/env python3
"""블로그 글 -> 인스타 릴스 1건. 사용: python3 -I tools/blog_reel.py [저장소경로] [YYYYMMDD]
입력: blog/YYYYMMDD/reel.json (블로그 작업이 글과 함께 저장)
  {"time":"2026-11-30T12:00:00+09:00","q":"직접적인 질문","cards":[["핵심1",["줄1","줄2"]],["핵심2",["줄1"]]],
   "note":"면책 한 줄","tags":"#태그1 #태그2","calm":false}
출력: social/YYYYMMDD/blog1.mp4 + 같은 폴더 queue.json 에 id=blog1 추가(ig-publish 가 게시)."""
import sys, os, json, datetime as dt, importlib.util
repo=os.path.abspath(sys.argv[1] if len(sys.argv)>1 else ".")
here=os.path.dirname(os.path.abspath(__file__))
KST=dt.timezone(dt.timedelta(hours=9))
ymd=sys.argv[2] if len(sys.argv)>2 else dt.datetime.now(KST).strftime("%Y%m%d")
src=os.path.join(repo,"blog",ymd,"reel.json")
if not os.path.exists(src): print("reel.json 없음 -> 종료"); sys.exit(0)
out=os.path.join(repo,"social",ymd); os.makedirs(out,exist_ok=True)
qf=os.path.join(out,"queue.json")
queue=json.load(open(qf,encoding="utf8")) if os.path.exists(qf) else []
if any(x.get("id")=="blog1" for x in queue): print("이미 blog1 대기열 있음 -> 종료"); sys.exit(0)
it=json.load(open(src,encoding="utf8"))
cards=it["cards"][:2]
assert it.get("q") and len(cards)>=2 and it.get("tags") and it.get("time"), "reel.json 필수 항목 누락"
sc=[{"style":"q","lines":[it["q"]]}]+[{"style":"card","head":h,"lines":l} for h,l in cards]
sc.append({"style":"close","line":"이렇게 확인해 보는 게 좋아요","sub":"전체 내용은 블로그에서 확인하세요","note":it.get("note","참고용 정보이며 개인별로 달라질 수 있어요")})
sp=importlib.util.spec_from_file_location("rs",os.path.join(here,"reel_scenes.py")); rs=importlib.util.module_from_spec(sp); sp.loader.exec_module(rs)
rs.render({"label":"블로그","calm":bool(it.get("calm")),"scenes":sc},os.path.join(out,"blog1.mp4"))
tags=" ".join(dict.fromkeys(["#생명보험","#비과세","#연금"]+it["tags"].split()))
cap=(it["q"]+"\n"+"\n".join("✔ "+h for h,_ in cards)+"\n"+it.get("note","참고용 정보이며 개인별로 달라질 수 있어요")+".\n"
     "📖 전체 글은 프로필 링크(블로그)에서 확인하세요.\n💬 궁금한 점은 DM으로 남겨주세요\n"+tags)
queue.append({"id":"blog1","time":it["time"],"type":"REELS",
  "media":["https://raw.githubusercontent.com/raonplanner/newsletter-images/main/social/%s/blog1.mp4"%ymd],"caption":cap})
json.dump(queue,open(qf,"w",encoding="utf8"),ensure_ascii=False,indent=1)
print("blog1 추가:",it["time"],it["q"])
