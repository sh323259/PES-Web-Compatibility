"""Summarize the soak window separately from restart and focus probes."""
import argparse
import json
import statistics
from pathlib import Path


def summarize(data):
    end = data["seconds"] * 1000
    rows = []
    for s in data["samples"]:
        if s["boot"] != 0 or s["t"] <= 0:
            continue
        rows.append(s)
        if s["t"] >= end and "privateMiB" in s:
            break
    if not rows:
        raise ValueError("No timed samples yet")
    memory = [r for r in rows if "privateMiB" in r]
    blocks = []
    for minute in sorted(set([10, 30, 60, data["seconds"]/60])):
        if minute > data["seconds"]/60 or minute * 60 not in data["milestones"]:
            continue
        stop = next(r for r in memory if r["t"] >= minute * 60000)
        window = [r for r in rows if r["t"] <= stop["t"]]
        mem = [r["privateMiB"] for r in window if "privateMiB" in r]
        blocks.append(dict(minutes=minute, elapsedMs=stop["t"], samples=len(window),
                           frames=stop["frames"]-rows[0]["frames"], generation=stop["gen"],
                           privateMiB=stop["privateMiB"], maxMiB=max(mem)))
    diffs = [(b["frame"]-a["frame"]) % 65536 for a,b in zip(rows,rows[1:])]
    verified = [s["inputObservedMs"] for s in rows if "inputObservedMs" in s]
    hz = [s["hz"] for s in rows]
    mem = [s["privateMiB"] for s in memory]
    if not mem:
        raise ValueError("Missing memory samples")
    result = dict(milestones=blocks, timedSamples=len(rows), memorySamples=len(mem),
                  progress=all(0 < d < 32768 for d in diffs),
                  wraps=sum(b["frame"]<a["frame"] for a,b in zip(rows,rows[1:])),
                  longestGapMs=max((b["t"]-a["t"] for a,b in zip(rows,rows[1:])), default=0),
                  minHz=min(hz),maxHz=max(hz),minPeakDb=min(s["peak"] for s in rows),
                  maxInputObservedMs=max(verified,default=None), timedWrites=len(verified),
                  initialMiB=mem[0],lastMiB=mem[-1],maxMiB=max(mem),
                  rendererCounts=sorted(set(r["renderers"] for r in memory)),
                  restored=data.get("restored"), passed=data.get("pass",False))
    if result["passed"]:
        exits = [e for e in data["events"] if e["type"] == "process_exit"]
        if (len(exits) != 2 or any(e.get("code") != 0 or e.get("crashed") for e in exits)
                or not result["progress"] or data["seconds"] not in data["milestones"]
                or rows[-1]["t"] < end or not result["restored"]
                or len(verified) != data["seconds"]//60
                or result["restored"] != 2+len(verified)):
            raise ValueError("Reported success conflicts with run history")
    if rows[-1]["t"] >= 1800000:
        early = [s["privateMiB"] for s in memory if 300000<=s["t"]<600000]
        late = [s["privateMiB"] for s in memory if s["t"]>rows[-1]["t"]-300000]
        if early and late:
            result.update(earlyMedian=statistics.median(early),lateMedian=statistics.median(late),
                          medianDelta=statistics.median(late)-statistics.median(early))
    return result,memory


def html(result,memory,tab,audio):
    low = min(s["privateMiB"] for s in memory)-20
    high = result["maxMiB"]+20
    limit = memory[-1]["t"]
    points = " ".join(f'{50+690*s["t"]/limit:.1f},{185-155*(s["privateMiB"]-low)/(high-low):.1f}' for s in memory)
    page = """<!doctype html><html lang=ko><meta charset=utf-8><meta name=viewport content="width=device-width,initial-scale=1">
<title>Phase 4.12 장시간 검사</title><style>body{font:16px/1.7 system-ui;color:#15324b;background:#f1f6fa;max-width:880px;margin:4vh auto;padding:0 4%}main{background:white;padding:4%;border-radius:16px}
b{color:#057264}table,svg{width:100%;border-collapse:collapse}td,th{text-align:right;border-bottom:1px solid #d5e4eb;padding:8px}th{background:#14324b;color:white}small{color:#4b6375}div{overflow:auto}</style>
<b>PES WEB　/　PHASE 4.12</b><h1>통합 예제 장시간 검사</h1><main>"""
    page += "<b>" + ("실행 및 재시작 통과" if result["passed"] else "미완료 또는 실패") + "</b>"
    page += "<div><table><tr><th>경과</th><th>진행 프레임</th><th>저장 번호</th><th>메모리</th></tr>"
    for r in result["milestones"]:
        page += f'<tr><td>{r["minutes"]:g}분</td><td>{r["frames"]:,}</td><td>{r["generation"]}</td><td>{r["privateMiB"]:,.1f} MiB</td></tr>'
    page += f"""</table></div><h2>렌더러 전용 메모리 합계 · MiB</h2>
<svg viewBox="0 0 760 220" aria-label="시간별 메모리"><path d="M50 20V185H740" stroke="#9eb2be" fill="none"/>
<text x="1" y="34">{high:.0f}</text><text x="1" y="185">{low:.0f}</text><text x="50" y="210">0분</text><text x="690" y="210">{limit/60000:.1f}분</text>
<polyline points="{points}" fill="none" stroke="#008574" stroke-width="3"/></svg>
<p>30초 간격 {len(memory)}개 표본 · 최대 {result["maxMiB"]:,.1f} MiB</p>"""
    if "medianDelta" in result:
        page += f'<p>5~10분 중앙값 {result["earlyMedian"]:.1f} MiB · 마지막 5분 중앙값 {result["lateMedian"]:.1f} MiB · 차이 {result["medianDelta"]:+.1f} MiB</p>'
    page += f"""<h2>화면·소리·저장</h2><p>진행 표본 {result["timedSamples"]}개 · 16비트 카운터 순환 {result["wraps"]}회 · 최장 관측 간격 {result["longestGapMs"]/1000:.2f}초</p>
<p>관측된 주파수 {result["minHz"]:.2f}~{result["maxHz"]:.2f} Hz · 구간 중 저장 {result["timedWrites"]}회 · 브라우저 재시작 후 읽은 번호 {result["restored"]}</p>"""
    page += "<p>별도 탭 전환 검사 " + ("통과 · 표시 → 숨김 → 표시" if tab and tab.get("pass") else "통과 미확인") + "</p>"
    if audio and "clockDeltaMs" in audio:
        page += (f'<p>별도 오디오 검사 {audio["hostMs"]/1000:.2f}초 · 20ms 이상 무음 {audio["gaps20ms"]}회 · '
                 f'오디오와 호스트 시계의 경과 차이 {audio["clockDeltaMs"]:+.2f}ms</p>')
    return page + """<small>자체 x86 앱, Windows용 Edge. 프레임 수는 게스트 진행량이다. 성공 표본 사이의 짧은 끊김과 시청각 동기 오차는 측정하지 않았다. 렌더러 전용 메모리만으로 누수 여부를 확정할 수 없다.</small></main></html>"""


if __name__ == "__main__":
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument("run",type=Path)
    parser.add_argument("--tab",type=Path)
    parser.add_argument("--audio",type=Path)
    args=parser.parse_args()
    audio=json.loads(args.audio.read_text(encoding="utf-8")) if args.audio else None
    data=json.loads((args.run/"report.json").read_text(encoding="utf-8"))
    result,memory=summarize(data)
    tab=json.loads(args.tab.read_text(encoding="utf-8")) if args.tab else None
    (args.run/"summary.json").write_text(json.dumps(result,indent=2),encoding="utf-8")
    (args.run/"report.html").write_text(html(result,memory,tab,audio),encoding="utf-8")
    print(json.dumps(result,indent=2))
