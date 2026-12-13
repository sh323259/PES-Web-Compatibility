"""Offline validation of matched heavy-load runs and guest/host interval distributions."""
from bisect import bisect_left
import json
from math import ceil
from statistics import median
from zipfile import ZipFile, ZIP_DEFLATED
if __package__:
    from .run_endurance415 import ROOT, PLAN
    from .report_cpu414 import cpu_cost
else:
    from run_endurance415 import ROOT, PLAN
    from report_cpu414 import cpu_cost


def intervals(times, start, stop):
    """Select gaps by endpoint; retain a gap crossing a window boundary."""
    i = max(1, bisect_left(times, times[0]+start*1000000))
    end = bisect_left(times, times[0]+stop*1000000)
    gaps = [times[k]-times[k-1] for k in range(i,end)]
    if not gaps or min(gaps)<0:
        raise ValueError("No intervals or clock moved backwards")
    ordered = sorted(gaps)
    def pct(p):
        return ordered[ceil(len(gaps)*p/100)-1]/1000
    return dict(n=len(gaps),p50=pct(50),p95=pct(95),p99=pct(99),maximum=pct(100),
                worstAtSec=(times[i+gaps.index(ordered[-1])]-times[0])/1e6,
                over33=sum(v*30>1000000 for v in gaps),over50=sum(v>50000 for v in gaps),
                over100=sum(v>100000 for v in gaps))


def segment(samples, times, start, stop):
    mem = [s for s in samples if "privateMiB" in s]
    bounds = [min(range(len(mem)),key=lambda i:abs(mem[i]["t"]-t*1000)) for t in (start,stop)]
    points = mem[bounds[0]:bounds[1]+1]
    if len(points)<2 or any(abs(p["t"]/1000-t)>2 for p,t in zip((points[0],points[-1]),(start,stop))):
        raise ValueError("Incomplete CPU or memory window")
    a,b=points[0],points[-1]
    frames=b["frames"]-a["frames"]
    rate=1000*frames/(b["t"]-a["t"])
    cpu=cpu_cost(points)
    out=dict(start=start,stop=stop,frames=frames,rate=rate,cpuMs=cpu,
             cpuPerSec=cpu*rate/1000 if cpu is not None else None,
             medianMiB=median(s["privateMiB"] for s in points),
             peakMiB=max(s["privateMiB"] for s in points),endMiB=b["privateMiB"])
    for key, ts in times.items():
        out[key]=intervals(ts,start,stop)
    return out


def validate(r, spec, times):
    seconds,name,profile,mode=spec
    flags=profile=="flags"
    if (r["seconds"],r["bundle"],r["flags"],r["mode"],r["mask"])!=(seconds,name,flags,mode,7):
        raise ValueError("Unexpected trial")
    exits=[(e["boot"],e["code"],e["crashed"]) for e in r["events"] if e["type"]=="process_exit"]
    if not r["pass"] or not r["continuous"] or exits!=[(0,0,False),(1,0,False)] or r["jitChecks"]!=[int(flags)]*4:
        raise ValueError("Abnormal exit or JIT configuration")
    rows=r["samples"]
    reloaded=[s for s in rows if s["boot"]==1]
    expected=1+seconds//60
    if (not reloaded or reloaded[0]["gen"]!=expected or r["restored"]!=expected or
            [s["gen"] for s in rows if s["pressed"]]!=list(range(1,expected+2))):
        raise ValueError("Save progression or restore failed")
    if any(s["peak"]<=-80 or abs(s["hz"]-441)>=10 for s in rows):
        raise ValueError("Audio lost")
    samples=[s for s in rows if s["boot"]==0 and s["t"]>0]
    if (samples[-1]["t"]<seconds*1000 or len(set(s["gridHash"] for s in samples))<3 or
            any(b["frames"]<=a["frames"] or b["t"]<=a["t"] for a,b in zip(samples,samples[1:]))):
        raise ValueError("No progress or incomplete window")
    if mode=="trace":
        if set(times)!={"present","raf"} or r["counts"]!=[len(times[k]) for k in ("present","raf")]:
            raise ValueError("Incorrect trace counts")
        for ts in times.values():
            if any(b<a for a,b in zip(ts,ts[1:])) or abs((ts[-1]-ts[0])/1e6-seconds)>3:
                raise ValueError("Trace coverage")
        if abs(len(times["present"])-r["rate"]*seconds)>max(100,seconds*r["rate"]*.01):
            raise ValueError("Present count inconsistent with pixel counter")
    whole=segment(samples,times,0,seconds)
    if abs(whole["rate"]-r["rate"])>.01:
        raise ValueError("Rate mismatch")
    windows=[segment(samples,times,t,min(t+600,seconds)) for t in range(0,seconds,600)]
    return dict(bundle=name,flags=flags,mode=mode,restored=expected,whole=whole,windows=windows,
                memory=[[s["t"],s["privateMiB"]] for s in samples if "privateMiB" in s])


def collect():
    folders=json.loads((ROOT/"runs.json").read_text())
    if len(folders)!=len(PLAN) or len(set(folders))!=len(PLAN):
        raise ValueError("Incomplete batch")
    results=[]
    versions=set()
    with ZipFile(ROOT/"data.zip","w",compression=ZIP_DEFLATED) as out:
        for i,(folder,spec) in enumerate(zip(folders,PLAN)):
            trial=ROOT/folder
            r=json.loads((trial/"report.json").read_text())
            versions.add(r["edge"])
            times={}
            if spec[-1]=="trace":
                times=json.loads((trial/"timing.json").read_text())
                out.write(trial/"timing.json",f"{i}/timing.json")
            results.append(validate(r,spec,times))
            out.write(trial/"report.json",f"{i}/report.json")
    if len(versions)!=1:
        raise ValueError("Edge versions differ")
    return dict(edge=versions.pop(),runs=results)

def render(data):
    base, paced, optimized = data["runs"][2:]
    first = [r["windows"][0] for r in (base,paced,optimized)]
    long=optimized["whole"]
    names=["고정 16ms","가변 대기","가변 + flags"]
    def fmt(x, places=2):
        return "—" if x is None else f"{x:,.{places}f}"
    def table(labels, records):
        return ("<section><table><thead><tr>"+"".join(f"<th>{s}</th>" for s in labels)+
                "</tr></thead><tbody>"+"".join("<tr>"+"".join(f"<td>{v}</td>" for v in row)+
                "</tr>" for row in records)+"</tbody></table></section>")
    def performance(names,rows):
        return table(["조건 / 분","진행량/초","CPU ms/장","CPU 초/초","메모리 중앙 MiB","최고 MiB"],
                     [[n,fmt(w["rate"]),fmt(w["cpuMs"]),fmt(w["cpuPerSec"],3),
                       fmt(w["medianMiB"],0),fmt(w["peakMiB"],0)] for n,w in zip(names,rows)])
    def gaps(names,rows,key):
        body=[]
        for n,w in zip(names,rows):
            g=w[key]
            body.append([n,*[fmt(g[k]) for k in ("p50","p95","p99","maximum")],
                         g["over33"],g["over50"],g["over100"]])
        return table(["조건 / 분","중앙값","P95","P99","최장","1/30초 초과","50ms 초과","100ms 초과"],body)
    page=f"""<!doctype html><html lang="ko"><meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1"><title>4.15 장시간 고부하 검사</title>
<style>body{{background:#f2f5f8;color:#19314b;font:16px/1.7 system-ui;max-width:1040px;margin:3em auto;padding:0 4%}}
h2{{margin:2em 0 .6em;font-size:1.25em}}h3{{font-size:1em}}strong{{color:#006a64}}
section{{overflow:auto}}table{{border-collapse:collapse;background:white;width:100%;white-space:nowrap}}
th,td{{text-align:right;padding:9px;border-bottom:1px solid #d8e2e8;font-variant-numeric:tabular-nums}}
td:first-child,th:first-child{{text-align:left}}th{{background:#1b3752;color:white}}
small{{color:#466175}}svg{{background:white;font-size:14px;fill:#385061}}</style>
<small>PHASE 4.15 · Edge {data["edge"]} · 640×480 Windows x86 합성 예제</small>
<h1>복합 부하의 장시간 안정성</h1>
<p>가변 대기와 flagLocals를 적용해 60분 동안 <strong>{long["frames"]:,}프레임</strong> 진행했다.
평균은 초당 {long["rate"]:.2f}프레임이다. 재시작 후 저장 번호 {optimized["restored"]}을 확인했다.</p>
<p>초당 진행량은 게스트 화면의 카운터로 측정했다. Present는 D3D9 호출 진입, rAF는 브라우저의
requestAnimationFrame 콜백을 기록한다. 물리 디스플레이의 표시 FPS와 실제 경기 성능은 측정하지 않았다.</p>
<h2>동일한 첫 10분 비교</h2>{performance(names,first)}
<small>CPU는 Edge 렌더러 전체 스레드의 누적 시간이다. 초당 값은 동시 실행에 따라 1을 넘을 수 있다. 프로세스 구성이 달라지면 —로 표시한다.</small>
<h3>게스트 Present 간격 · ms 및 지연 횟수</h3>{gaps(names,first,"present")}
<h3>호스트 rAF 간격 · ms 및 지연 횟수</h3>{gaps(names,first,"raf")}"""
    labels=[f"{w['start']//60}–{w['stop']//60}" for w in optimized["windows"]]+["전체"]
    windows=optimized["windows"]+[long]
    page+="<h2>최적화 설정 · 60분 경과</h2>"+performance(labels,windows)
    page+="<h3>렌더러 전용 메모리 · MiB</h3>"
    memory=optimized["memory"]
    lo=min(v for _,v in memory)//100*100
    hi=(max(v for _,v in memory)//100+1)*100
    page+='<svg viewBox="0 0 900 255" width="100%" role="img" aria-label="60분간 15초 간격의 메모리 변화">'
    for i in range(5):
        y=20+48*i
        page+=f'<text x="8" y="{y+5}">{hi-(hi-lo)*i/4:.0f}</text><path d="M60 {y}H870" stroke="#d6e1e9"/>'
    for i in range(7):
        page+=f'<text x="{53+i*135}" y="238">{i*10}분</text>'
    points=" ".join(f"{60+810*t/3600000:.1f},{20+192*(hi-v)/(hi-lo):.1f}" for t,v in memory)
    page+=f'<polyline points="{points}" fill="none" stroke="#008578" stroke-width="1.8"/></svg>'
    page+="<h3>게스트 Present 간격 · ms 및 지연 횟수</h3>"+gaps(labels,windows,"present")
    page+="<h3>호스트 rAF 간격 · ms 및 지연 횟수</h3>"+gaps(labels,windows,"raf")
    a,b=data["runs"][:2]
    return page+f"""<p>간격은 각 시계의 첫 표본을 기준으로 종료 시점이 해당 구간에 속하는 쌍에서 계산한다.
P95와 P99는 각각 간격의 95%, 99%가 이 값 이하임을 뜻한다.</p>
<h2>측정 조건</h2><p>동일 설정에서 30초씩 기록을 끄고 켠 결과는 각각 초당 {a["whole"]["rate"]:.2f}와
{b["whole"]["rate"]:.2f}였다. 한 번씩 비교해 측정 오차를 배제할 수 없다.</p>
<p>프레임마다 정수 연산 150만 회, 입체 블록 512개, 파일 2 MiB 읽기를 함께 수행했다. 약 5초 간격으로 화면과 음향을 표본 검사하고
15초 간격으로 메모리를 수집했다. 1분마다 가상 패드와 키보드로 저장을 갱신했다. 다섯 실행에서 재시작 전후 모두 정상 종료했다.</p></html>"""


if __name__=="__main__":
    data=collect()
    (ROOT/"summary.json").write_text(json.dumps(data,indent=2))
    (ROOT/"report.html").write_text(render(data),encoding="utf8")
    for trial in data["runs"]:
        print(trial["bundle"],trial["flags"],trial["whole"])
