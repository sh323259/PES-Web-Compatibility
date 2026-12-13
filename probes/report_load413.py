"""Validate matched Edge runs and produce portable JSON and offline HTML."""
import base64
import json
from pathlib import Path
from statistics import mean, median

NAMES = {0:"대조군", 1:"그래픽", 2:"CPU", 4:"파일 읽기", 7:"복합"}
PLAN = [(30,mask) for mask in [*NAMES,*reversed(NAMES)]] + [(120,7)]


def measure(run):
    samples = run["samples"]
    timed = [r for r in samples if r["boot"] == 0 and r["t"] > 0]
    exits = [e for e in run["events"] if e["type"] == "process_exit"]
    if not run["pass"] or len(exits)!=2 or any(e["code"] or e["crashed"] for e in exits):
        raise ValueError("Both clean exits required")
    if not timed or timed[-1]["t"] < run["seconds"]*1000:
        raise ValueError("Incomplete window")
    if any(b["frames"]<=a["frames"] or b["t"]<=a["t"] for a,b in zip(timed,timed[1:])):
        raise ValueError("No forward progress")
    expected = 1 + run["seconds"]//10
    reboot = [r for r in samples if r["boot"]==1]
    if (not reboot or run["restored"]!=expected or reboot[0]["gen"]!=expected or
            [r["gen"] for r in samples if r["pressed"]]!=list(range(1,expected+2))):
        raise ValueError("Save sequence mismatch")
    if any(abs(s["hz"]-441)>=10 or s["peak"]<=-80 for s in samples):
        raise ValueError("Tone lost")
    if run["mask"] & 1 and len({s["gridHash"] for s in timed})<3:
        raise ValueError("Grid not moving")
    memory = [s["privateMiB"] for s in timed if "privateMiB" in s]
    frames = timed[-1]["frames"]-timed[0]["frames"]
    elapsed = timed[-1]["t"]-timed[0]["t"]
    rate = frames*1000/elapsed
    if abs(rate-run["rate"])>0.001:
        raise ValueError("Rate mismatch")
    return dict(mask=run["mask"],seconds=run["seconds"],rate=rate,frames=frames,elapsedMs=elapsed,
                peakMiB=max(memory),medianMiB=median(memory),memorySamples=len(memory),
                restored=expected,samples=len(timed),maxGapMs=max(b["t"]-a["t"] for a,b in zip(timed,timed[1:])),
                logicalMiB=frames*2 if run["mask"] & 4 else 0)


def compare(runs):
    if [(r["seconds"],r["mask"]) for r in runs]!=PLAN or len({r["edge"] for r in runs})!=1:
        raise ValueError("Mixed versions or incomplete matched experiment")
    rows=[measure(r) for r in runs]
    groups=[]
    for mask,name in NAMES.items():
        pair=[row for row in rows[:-1] if row["mask"]==mask]
        rates=[r["rate"] for r in pair]
        avg=mean(rates)
        if mask==0:
            baseline=avg
        groups.append(dict(mask=mask,name=name,rates=rates,mean=avg,
                           deltaPct=100*(avg/baseline-1),peakMiB=max(r["peakMiB"] for r in pair)))
    memory=[s for s in runs[-1]["samples"] if s["boot"]==0 and "privateMiB" in s]
    marks=[min(memory,key=lambda s:abs(s["t"]-t)) for t in range(0,120001,30000)]
    segments=[]
    for start,end in zip(marks,marks[1:]):
        rate=1000*(end["frames"]-start["frames"])/(end["t"]-start["t"])
        segments.append(dict(endMs=end["t"],rate=rate,endMiB=end["privateMiB"]))
    return dict(edge=runs[0]["edge"],groups=groups,runs=rows,combinedSegments=segments)


def memory_plot(runs):
    colors=["#34495e","#2475cf","#9f408d","#ce630a","#068474"]
    memory=[[r for r in run["samples"] if "privateMiB" in r] for run in runs]
    low=min(r["privateMiB"] for rows in memory for r in rows)//100*100
    high=(max(r["privateMiB"] for rows in memory for r in rows)//100+1)*100
    plot='<h2>렌더러 전용 메모리 변화 · MiB</h2><p>'
    for name,color in zip(NAMES.values(),colors):
        plot+=f'<span style="color:{color}">● {name}　</span>'
    plot+='</p><svg viewBox="0 0 760 300" width="100%" aria-label="30초 실행 10회의 메모리 표본">'
    for i in range(5):
        y=18+i*61
        plot+=f'<text x="2" y="{y+5}">{high-(high-low)*i/4:.0f}</text><path d="M52 {y}H747" stroke="#dce4ee"/>'
    for sec in range(0,31,5):
        plot+=f'<text x="{45+sec*22.5}" y="288">{sec}초</text>'
    for i,rows in enumerate(memory):
        color=colors[list(NAMES).index(runs[i]["mask"])]
        points=" ".join(f'{52+22.5*r["t"]/1000:.1f},{18+244*(high-r["privateMiB"])/(high-low):.1f}' for r in rows)
        dash='stroke-dasharray="6 5"' if i>=5 else ""
        plot+=f'<polyline {dash} points="{points}" stroke="{color}" fill="none" stroke-width="2.4"/>'
    return plot+'</svg><small>실선은 정순, 점선은 역순 실행이다. 선은 관측 지점을 연결한다.</small>'


def render(result,root,runs):
    page="""<!doctype html><html lang=ko><meta charset=utf-8><meta name=viewport content="width=device-width,initial-scale=1">
<title>Phase 4.13 부하 비교</title><style>
body{background:#edf2f6;color:#132f48;font:16px/1.7 system-ui;max-width:940px;margin:5vh auto;padding:0 4%}
main{background:white;padding:4%;border-radius:16px}b{color:#006e60}small{color:#476278}section{overflow:auto}
table{border-collapse:collapse;width:100%;white-space:nowrap}th,td{padding:9px;text-align:right;border-bottom:1px solid #dde6ec}
th{background:#183952;color:white}td:first-child{text-align:left}i{display:block;height:7px;background:#048575;border-radius:6px}
img{width:100%;max-width:720px}summary{cursor:pointer;padding:8px}h2{font-size:1.2em}</style>
<b>PHASE 4.13 · WINDOWS x86</b><h1>통합 예제 부하 비교</h1><main>
<p>같은 640×480 화면과 저장·입력 조건에서 30초씩 두 번 실행했다. 숫자는 초당 게스트 진행 프레임이다. 표시 FPS와는 차이가 있다.</p>
<section><table><tr><th>부하</th><th>정순</th><th>역순</th><th>평균</th><th>대조군 대비</th><th>최대 MiB</th></tr>"""
    top=max(x["mean"] for x in result["groups"])
    for g in result["groups"]:
        page+=f"""<tr><td>{g["name"]}<i style="width:{100*g["mean"]/top:.1f}%"></i></td>
<td>{g["rates"][0]:.2f}</td><td>{g["rates"][1]:.2f}</td><td>{g["mean"]:.2f}</td>
<td>{g["deltaPct"]:+.1f}%</td><td>{g["peakMiB"]:,.1f}</td></tr>"""
    long=result["runs"][-1]
    segments="".join(f'<tr><td>{s["endMs"]/1000:.1f}</td><td>{s["rate"]:.2f}</td><td>{s["endMiB"]:,.1f}</td></tr>'
                     for s in result["combinedSegments"])
    page+=f"""</table></section><small>메모리는 약 5초마다 관측한 Edge 렌더러 전용 메모리 합계 중 최대값이다.</small>
{memory_plot(runs[:-1])}
<h2>추가 복합 부하 · 120초</h2>
<p>진행량 {long["frames"]:,}프레임 · 초당 {long["rate"]:.2f} · 최고 {long["peakMiB"]:,.1f} MiB · 논리 읽기 {long["logicalMiB"]/1024:.2f} GiB</p>
<section><table><tr><th>구간 종료(초)</th><th>구간 진행량(프레임/초)</th><th>구간 끝 메모리(MiB)</th></tr>{segments}</table></section>
<p>브라우저를 다시 열어 저장 번호 {long["restored"]}을 확인했다. 전체 11개 실행에서 재시작 전후 모두 종료 코드 0을 확인했다.</p>
<h2>실제 실행 화면</h2>"""
    for run in runs[:5]:
        image=root/run["folder"]/"boot0-saved.png"
        if image.exists():
            uri=base64.b64encode(image.read_bytes()).decode()
            page+=f'<details><summary>{NAMES[run["mask"]]}</summary><img alt="입력과 저장 검사 화면" src="data:image/png;base64,{uri}"></details>'
    return page+"""<p>그래픽은 입체 블록 512개, 두 텍스처와 SM3 셰이더를 사용한다. CPU는 프레임당 xorshift32 150만 회, 파일은 128 MiB 합성 파일에서 2 MiB씩 읽는다.</p>
<small>16ms Sleep과 캐시, 브라우저 스케줄링이 포함된 합성 실험이다. 물리 디스크 속도, 실제 경기 성능 및 Android를 평가하지 않았다.</small></main></html>"""


if __name__=="__main__":
    root=Path("build/phase413")
    runs=json.loads((root/"matrix.json").read_text(encoding="utf-8"))
    result=compare(runs)
    (root/"summary.json").write_text(json.dumps(result,ensure_ascii=False,indent=2),encoding="utf-8")
    (root/"report.html").write_text(render(result,root,runs),encoding="utf-8")
    print(result["groups"],result["runs"][-1])
