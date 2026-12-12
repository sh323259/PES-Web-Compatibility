"""Render the local combined probe results and sampled frames without network access."""
import base64
import json
from html import escape
from pathlib import Path

root = Path("build/phase411")
data = json.loads((root / "report.json").read_text(encoding="utf-8"))
labels = dict(idle="입력 대기", connected="패드 연결", keyboard="키보드", both="동시 입력과 저장",
              pad="패드", released="입력 해제", steady="진행 확인", exit="종료")
page = """<!doctype html><html lang="ko"><meta charset="utf-8"><meta name="viewport" content="width=device-width, initial-scale=1">
<title>Phase 4.11 통합 검사</title><style>
body{background:#edf3f6;color:#16324a;max-width:900px;margin:4vh auto;padding:0 4%;font:16px/1.65 system-ui}
section{background:white;border-radius:14px;padding:18px;margin:18px 0}b{color:#076851}
summary{cursor:pointer;border-top:1px solid #dce4ec;padding:10px 0}img{width:100%;max-width:720px}
h2{margin:0}small{color:#4a5e70}</style><b>PHASE 4.11　/　Windows x86</b>
<h1>그래픽·입력·소리·저장 통합 검사</h1>"""
page += f"Edge {escape(data['edge'])} · " + ("통과" if data["pass"] else "실패")
page += "<p>단계를 펼치면 실제 화면을 볼 수 있다. 상단 네 칸은 키보드, 가상 패드, 현재 저장, 이전 저장을 표시한다. 주황은 입력 중, 초록은 성공, 회색은 없음이다. 하단은 프레임 번호다.</p>"
for run in data["runs"]:
    index = run["index"]
    page += "<section><h2>" + ("재실행" if index else "첫 실행") + "</h2>"
    for sample in run["samples"]:
        phase = sample["phase"]
        name = labels[phase]
        page += (f'<details><summary>{name} · 프레임 {sample["frame"]} · '
                 f'{sample["sound"]["hz"]:.2f} Hz · {sample["ms"]} ms</summary>')
        img = root / f"{index}-{phase}.png"
        if img.is_file():
            src = base64.b64encode(img.read_bytes()).decode()
            page += f'<img alt="{name}" src="data:image/png;base64,{src}">'
        page += "</details>"
    for event in run["events"]:
        if event["stage"] == "process_exit":
            page += f'<p>종료 코드 {event["code"]} · 충돌 ' + ("있음" if event["crashed"] else "없음") + "</p>"
    if run.get("failed"):
        page += "<p>실패 단계 " + labels[run["failed"]] + " · 미실행 " + ", ".join(labels[x] for x in run["pending"]) + "</p>"
    page += "</section>"
page += "<small>페이지 준비부터 경과한 시간이다. 프레임 번호는 게스트 진행을 나타낸다. 실제 경기 FPS나 장시간 오디오 안정성은 측정하지 않았다.</small></html>"
(root / "report.html").write_text(page, encoding="utf-8")
