"""Compare wall time and renderer CPU cost separately for the 4.14 experiment."""
import json
from statistics import mean
if __package__:
    from .run_cpu414 import PLAN, ROOT, validate
else:
    from run_cpu414 import PLAN, ROOT, validate


def cpu_cost(samples):
    points = [s for s in samples if not s["boot"] and "rendererCPU" in s]
    if len(points) < 2 or any(s["rendererIds"] != points[0]["rendererIds"] for s in points):
        return None
    delta = points[-1]["rendererCPU"] - points[0]["rendererCPU"]
    frames = points[-1]["frames"] - points[0]["frames"]
    return 1000*delta/frames if delta > 0 and frames > 0 else None


def summarize(rows):
    if (len(rows) != len(PLAN) or len({r["folder"] for r in rows}) != len(rows)
            or len({r["edge"] for r in rows}) != 1):
        raise ValueError("Incomplete, duplicated or mixed batch")
    groups = {}
    for row, spec in zip(rows, PLAN):
        metrics = validate(row, spec)
        groups.setdefault(spec, []).append(dict(rate=metrics["rate"],cpu=cpu_cost(row["samples"]),
                                               peak=metrics["peakMiB"],restored=metrics["restored"]))
    result = []
    for (name,flags), trials in groups.items():
        cpu = [t["cpu"] for t in trials if t["cpu"] is not None]
        usage = [t["cpu"]*t["rate"]/1000 for t in trials if t["cpu"] is not None]
        rate = mean(t["rate"] for t in trials)
        result.append(dict(name=name, flags=flags, rate=rate, wallMs=1000/rate,
                           cpuMs=mean(cpu) if cpu else None, cpuCount=len(cpu), cpuSecondsPerSecond=mean(usage) if usage else None, trials=trials))
    memory = next(r for r in rows if r["mask"] == 4)
    trace = [[s["t"],s["privateMiB"]] for s in memory["samples"] if "privateMiB" in s]
    if len(trace)<10:
        raise ValueError("Incomplete memory trace")
    return dict(edge=rows[0]["edge"],count=len(rows),groups=result,fileMiB=trace)


def html(report):
    by_key = {(g["name"],g["flags"]):g for g in report["groups"]}
    base = by_key["load413-7",False]
    tuned = by_key["paced414-7",True]
    gain = 100*(tuned["rate"]/base["rate"]-1)
    page = f"""<!doctype html><html lang="ko"><meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<title>4.14 CPU 부하 분석</title><style>
body{{margin:3em auto;max-width:960px;padding:0 4%;background:#f3f6fa;color:#1a3248;font:16px/1.65 system-ui}}
section{{overflow:auto}}table{{background:white;border-collapse:collapse;width:100%;white-space:nowrap}}
td,th{{padding:8px;text-align:right;border-bottom:1px solid #dfe6ea}}th{{background:#193750;color:white}}
td:first-child{{text-align:left}}strong{{color:#007965}}i{{display:block;background:#108477;height:5px}}
small{{color:#466175}}h2{{font-size:1.25em;margin-top:2em}}</style>
<small>PHASE 4.14 · Edge {report["edge"]} · 합성 프로그램 {report["count"]}회</small>
<h1>CPU 부하와 프레임 대기 시간</h1>
<p>복합 부하에서 고정 16ms 대기와 기본 JIT로 초당 {base["rate"]:.2f}프레임을 진행했다.
작업 시간에 맞춰 대기를 줄이고 flagLocals를 적용한 결과는 <strong>초당 {tuned["rate"]:.2f}프레임 ({gain:+.1f}%)</strong>이었다.</p>
<p>진행량은 화면에서 읽은 프로그램 내부 프레임 번호로 계산했다. 실제 표시 FPS와 게임 성능은 측정하지 않았다.</p>"""
    for title, prefix in [("정수 연산량과 고정 대기","cpu"),("150만 회 연산과 가변 대기","paced414-2"),
                          ("그래픽·CPU·파일 복합 부하","combined")]:
        rows = [g for g in report["groups"] if (g["name"] in ("load413-7","paced414-7")
                if prefix=="combined" else g["name"].startswith(prefix))]
        def order(g):
            name = g["name"]
            if name.startswith("cpu"):
                _,k,ms = name.split("-")
                return (-int(ms),int(k),g["flags"])
            return (name,g["flags"])
        page+=f"""<h2>{title}</h2><section><table><tr><th>조건</th><th>JIT</th><th>실행별 진행량/초</th>
<th>평균/초</th><th>경과 ms/장</th><th>CPU ms/장</th><th>CPU 초/초</th></tr>"""
        for g in sorted(rows,key=order):
            label="가변" if g["name"].startswith("paced") else "16ms"
            if prefix=="cpu":
                _,k,ms=g["name"].split("-")
                label=f"{int(k)//10}만 회 · {ms}ms"
            cpu="—" if not g["cpuCount"] else f'{g["cpuMs"]:.2f}'
            if g["cpuCount"]!=len(g["trials"]):
                cpu+="*"
            usage="—" if not g["cpuCount"] else f'{g["cpuSecondsPerSecond"]:.3f}'
            rates=" / ".join(f'{t["rate"]:.2f}' for t in g["trials"])
            page+=f"""<tr><td>{label}</td><td>{"flags" if g["flags"] else "기본"}</td><td>{rates}</td>
<td>{g["rate"]:.2f}<i style="width:{100*g["rate"]/max(r["rate"] for r in rows):.1f}%"></i></td>
<td>{g["wallMs"]:.2f}</td><td>{cpu}</td><td>{usage}</td></tr>"""
        page+="</table></section>"
    page+="""<p>CPU 시간은 동일한 Edge 렌더러들의 전 스레드 누적 CPU 시간 차이를 진행량으로 나눴다.
CPU 초/초는 경과 1초 동안 사용한 렌더러 CPU 시간으로 여러 스레드가 겹치면 1을 넘을 수 있다. 별표는 CPU 지표가 있는 회차만 집계했다. flags는 v86의 flagLocals 옵션이다. 가변 대기는 60Hz를 목표로 프레임 작업 시간을 차감한다.</p>
<h2>파일 읽기 단독 · 예열 후 렌더러 전용 메모리</h2><section><table><tr><th>초</th><th>MiB</th></tr>"""
    for ms,mib in report["fileMiB"]:
        page+=f'<tr><td>{ms/1000:.2f}</td><td>{mib:,.1f}<i style="width:{100*mib/max(v for _,v in report["fileMiB"]):.1f}%"></i></td></tr>'
    return page+"</table></section><p>각 조건은 2초 예열 후 10초 측정했다. 입력, 오디오, 저장 복구와 재시작 전후 정상 종료를 확인했다.</p></html>"


if __name__=="__main__":
    report=summarize(json.loads((ROOT/"matrix.json").read_text()))
    (ROOT/"summary.json").write_text(json.dumps(report,indent=2))
    (ROOT/"report.html").write_text(html(report),encoding="utf8")
    for g in report["groups"]:
        print(g["name"],g["flags"],round(g["rate"],2),round(g["cpuMs"] or 0,2),g["cpuCount"])
