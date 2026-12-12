"""Render the local Phase 4.9 diagnostic run as a standalone Korean HTML file."""
import json
from html import escape
from pathlib import Path

data = json.loads(Path("build/diag49.json").read_text(encoding="utf-8"))
labels = {"exit": "정상 종료", "crash": "게스트 충돌", "waiting": "워커 응답 중 · 첫 화면 대기",
          "present": "첫 프레임 제출", "no_reply": "응답 미확인", "nonzero_exit": "오류 코드로 종료"}
page = """<!doctype html><html lang="ko"><meta charset="utf-8">
<meta name="viewport" content="width=device-width,initial-scale=1"><title>Phase 4.9 실행 진단</title>
<style>body{max-width:860px;margin:4vh auto;background:#f3f6fa;color:#14324a;font:16px/1.6 system-ui;padding:0 4%}
article{background:white;padding:18px;margin:16px 0;border-left:5px solid #087b70}
article.bad{border-color:#bf3422}h2{font-size:19px;margin:0}code{overflow-wrap:anywhere}
small{color:#406078}summary{cursor:pointer}</style><b>PHASE 4.9　/　Windows x86</b>"""
runs = data["runs"]
page += f"<h1>예상 결과와 일치한 사례 {sum(r['pass'] for r in runs)} / {len(runs)}</h1>"
page += "Edge " + escape(data["edge"]) + " · 자체 제작 게스트에서 충돌과 대기를 의도적으로 재현했다."
for r in runs:
    label = labels.get(r["outcome"], r["outcome"])
    diff = {True: "이전과 다름", False: "이전과 동일", None: "첫 기록"}[r["changed"]]
    style = "" if r["pass"] else "bad"
    page += f'<article class="{style}"><h2>{escape(r["name"])} · {escape(label)}</h2>'
    page += f'<small>마지막 진행 단계 {escape(r["last"])} · 응답 {r["replies"]}회 · {diff}</small>'
    for e in r["events"]:
        fields = [f"{k}={v}" for k, v in e.items() if k not in ("ms","stage") and v not in ("",None)]
        line = f"{e['ms']:5d} ms  {e['stage']} " + " ".join(fields)
        page += "<br><code>" + escape(line) + "</code>"
    page += "</article>"
page += "<p>시간은 페이지 준비를 포함한다. 응답만으로 게스트의 진행 여부를 알 수 없다. 첫 프레임 제출 이후는 관측하지 않는다.</p></html>"
Path("build/diag49.html").write_text(page, encoding="utf-8")
