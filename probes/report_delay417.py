"""Derive matched frame, stage and memory statistics from raw Edge trials."""
from zipfile import ZipFile, ZIP_DEFLATED
import json
if __package__:
    from .run_delay417 import ROOT, PLAN, read_trial, validate
    from .report_endurance415 import intervals
    from .report_cpu414 import cpu_cost
else:
    from run_delay417 import ROOT, PLAN, read_trial, validate
    from report_endurance415 import intervals
    from report_cpu414 import cpu_cost


def breakdown(streams, gap):
    end=round(gap["worstAtSec"]*1e6)
    start=end-round(gap["maximum"]*1000)
    guest=next(s["events"] for s in streams if s["kind"]=="guest")
    # Guest and page timeOrigin are rounded independently.
    selected=[r for r in guest if start-100<=r[1]<end-100]
    markers={}
    for row in selected:
        markers.setdefault(row[0],row[1])
    if "enter" not in markers or abs(markers["enter"]-start)>100:
        raise ValueError("Mismatched worker clocks")
    def elapsed(a,b):
        if a in markers and b in markers:
            return (markers[b]-markers[a])/1000
    def count(kind,event):
        return sum(1 for s in streams if s["kind"]==kind for row in s["events"]
                   if row[0]==event and start<=row[1]<end)
    pairs=[(a,b) for a,b in zip(selected,selected[1:]) if a[0]=="read" and b[0]=="copied"]
    return dict(backlog=elapsed("enter","backlog"),permit=elapsed("backlog","permit"),
                untilPermit=elapsed("enter","permit"),submit=elapsed("permit","submit"),
                reads=len(pairs),readMs=sum(b[1]-a[1] for a,b in pairs)/1000,
                reused=sum(int(b[2]) for _,b in pairs),renderSubmits=count("other","submit"),
                hostCallbacks=count("page","raf"),sleepRequest=next((x[2] for x in selected if x[0]=="sleep"),None))


def measure(r,t,streams=None):
    n=r["seconds"]
    present=t["present"]
    if any(b<=a for a,b in zip(present,present[1:])) or (present[-1]-present[0])<n*1000000:
        raise ValueError("Invalid Present trace")
    rows=[s for s in r["samples"] if s["boot"]==0 and s["t"]>0]
    mem=[(s["t"],s["privateMiB"]) for s in rows if "privateMiB" in s]
    if not rows or rows[-1]["t"]<n*1000 or len(mem)<n-2:
        raise ValueError("Incomplete samples")
    rate=(rows[-1]["frames"]-rows[0]["frames"])*1000/(rows[-1]["t"]-rows[0]["t"])
    if abs(rate-r["rate"])>.001 or abs(len(present)/n-rate)>2:
        raise ValueError("Inconsistent pixel and Present counts")
    whole=intervals(present,0,n)
    cpu=cpu_cost(rows)
    return dict(seconds=n,mask=r["mask"],save=r["delay417"],policy=r["policy417"],reuse=r["reuse"],
                restored=r["restored"],whole=whole,rate=rate,cpuMs=cpu,cpuSec=cpu*rate/1000 if cpu else None,
                peakMiB=max(x[1] for x in mem),memory=mem,raf=intervals(t["raf"],0,n),
                detail=breakdown(streams,whole) if streams else None,
                windows=[intervals(present,i,min(n,i+30)) for i in range(0,n,30)])


def collect():
    folders=json.loads((ROOT/"runs.json").read_text())
    if len(set(folders))!=len(PLAN) or len(folders)!=len(PLAN):
        raise ValueError("Incomplete or duplicate trials")
    runs=[]
    versions=set()
    with ZipFile(ROOT/"data.zip","w",compression=ZIP_DEFLATED) as archive:
        for i,(name,spec) in enumerate(zip(folders,PLAN),1):
            p=ROOT/name
            r=read_trial(p)
            validate(r,spec)
            versions.add(r["edge"])
            streams=None
            if r["detailed"]:
                streams=json.loads((p/"stages.json").read_text())
                archive.write(p/"stages.json",f"{i}/stages.json")
            runs.append(measure(r,json.loads((p/"timing.json").read_text()),streams))
            archive.writestr(f"{i}/report.json",json.dumps(r))
            archive.write(p/"timing.json",f"{i}/timing.json")
    if len(versions)!=1:
        raise ValueError("Mixed browsers")
    return dict(edge=versions.pop(),runs=runs)


def render(data):
    runs=data["runs"]
    def number(n):
        return "—" if n is None else f"{n:.2f}"
    def table(head,rows):
        return ("<section><table><thead><tr>"+"".join(f"<th>{h}</th>" for h in head)+
                "</tr></thead><tbody>"+"".join("<tr>"+"".join(f"<td>{cell}</td>" for cell in row)+
                "</tr>" for row in rows)+"</tbody></table></section>")
    labels={"base":"기존","local":"한 워커","park":"대기 변경","limit":"재그리기 제한","both":"두 변경"}
    page=f"""<!doctype html><html lang="ko"><meta charset="utf-8"><meta name="viewport" content="width=device-width, initial-scale=1">
<title>4.17 프레임 지연 분석</title><style>
body{{margin:3em auto;max-width:1120px;padding:0 4%;font:16px/1.65 system-ui;color:#19344d;background:#f1f5f8}}
section{{overflow:auto}}table{{background:white;border-collapse:collapse;width:100%;white-space:nowrap}}
th,td{{font-variant-numeric:tabular-nums;text-align:right;padding:9px;border-bottom:1px solid #d9e3eb}}
th{{background:#173751;color:white}}td:first-child,th:first-child{{text-align:left}}
small{{color:#485f75}}h2{{margin-top:2em;font-size:1.3em}}i{{display:block;height:4px;background:#047d77}}
b{{color:#ae410c}}button{{padding:.5em .9em;border:1px solid #9fb6c2;background:white;color:#16354f;cursor:pointer}}
button[aria-pressed=true]{{background:#086e68;color:white}}</style>
<small>PHASE 4.17 · Edge {data["edge"]} · Windows x86 합성 프로그램</small>
<h1>긴 프레임 간격은 언제 나타날까?</h1>
<p>측정 도중 저장을 생략한 경우와 저장 주기를 바꾼 경우 모두 지연이 발생했다.
첫 입력·저장과 2초 예열 뒤의 D3D9 Present 호출 간격을 기록했다. 프로그램의 초당 진행량은 화면 카운터로 측정했다.</p>
<h2>전체 실행 비교</h2>"""
    before,after=runs[9:11]
    page+=f"""<p><strong>180초 대조 실험 · 10회차와 11회차</strong><br>
같은 부하와 파일 버퍼 재사용 조건에서 대기와 재그리기 방식을 바꿨다.
최장 간격은 {before["whole"]["maximum"]:.3f}ms에서 {after["whole"]["maximum"]:.3f}ms,
50ms 초과는 {before["whole"]["over50"]}회에서 {after["whole"]["over50"]}회,
초당 진행량은 {before["rate"]:.2f}에서 {after["rate"]:.2f}로 바뀌었다. 각 설정을 한 번씩 측정했다.</p>"""
    rows=[]
    for i,r in enumerate(runs,1):
        g=r["whole"]
        label={3:"파일 제외",6:"추가 그래픽 제외"}.get(r["mask"],labels[r["policy"]])
        m=g["maximum"]
        rows.append([f"{i} · {label}",r["seconds"],r["save"] or "없음","켬" if r["reuse"] else "끔",
                     number(r["rate"]),number(g["p99"]),f"{m:.3f}"+f'<i style="width:{100*m/max(x["whole"]["maximum"] for x in runs):.1f}%"></i>',
                     number(g["worstAtSec"]),g["over50"],g["over100"],number(r["cpuMs"]),round(r["peakMiB"])])
    page+=table(["회차 / 변경","초","저장 간격(초)","버퍼 재사용","진행/초","P99 ms","최장 ms","발생 초",
                 ">50ms",">100ms","CPU ms/장","최대 MiB"],rows)
    page+="""<small>재그리기 제한은 새 프레임이 없을 때의 중복 출력을 줄인다. 대기 변경은 실행 가능한 게스트 스레드가 없을 때의 반복 예약을 줄인다.
최대 메모리는 약 1초 간격으로 기록한 렌더러 전용 메모리 합계다. 실행 시간이 서로 다르므로 아래에서 동일한 시간대도 비교할 수 있다.</small>
<h2>30초 구간별 최장 간격</h2><div id="tabs"></div><section id="segments"></section>
<small>마지막 구간이 30초보다 짧으면 남은 시간 전체를 집계한다. 색은 50ms 초과를 나타낸다.</small>"""
    for i,r in enumerate(runs,1):
        body=[]
        for k,g in enumerate(r["windows"]):
            val=f'{g["maximum"]:.3f}'
            if g["over50"]:
                val=f"<b>{val}</b>"
            body.append([f'{30*k}–{min(30*k+30,r["seconds"])}',g["n"],number(g["p50"]),number(g["p99"]),val,
                         number(g["worstAtSec"]),g["over50"]])
        page+=f'<template id="r{i}">'+table(["초","간격 수","중앙 ms","P99 ms","최장 ms","발생 초",">50ms"],body)+"</template>"
    page+="""<script>
const tabs=document.querySelector('#tabs');
for(const t of document.querySelectorAll('template')){
 const b=document.createElement('button');b.textContent=t.id.slice(1)+'회차';tabs.append(b);
 b.onclick=()=>{for(const c of tabs.children)c.setAttribute('aria-pressed',String(c===b));
 document.querySelector('#segments').replaceChildren(t.content.cloneNode(true))};
}tabs.lastChild.click();
</script><h2>가장 긴 간격의 세부 계측</h2>"""
    body=[]
    for i,r in enumerate(runs,1):
        d=r["detail"]
        if d:
            body.append([i,number(r["whole"]["maximum"]),number(d["backlog"]),number(d["permit"]),
                         number(d["untilPermit"]),number(d["readMs"]),d["renderSubmits"],d["hostCallbacks"]])
    page+=table(["회차","최장 ms","대기열 ms","갱신 대기 ms","허가까지 합계 ms","동기 읽기 ms","별도 워커 제출","페이지 rAF"],body)
    return page+"""<p>대기에는 워커 실행이 멈춘 시간도 포함된다. 2회차는 허가까지의 합계만 수집했다. rAF는 페이지 콜백 횟수다.
파일 읽기는 해당 간격 안에서 시작과 반환이 모두 확인된 동기 범위 읽기만 더했다. 표의 열이 전체 간격을 모두 설명하지는 않는다.</p>
<small>실제 디스플레이 FPS, 게임 플레이, 다른 기기에서의 결과는 검증하지 않았다.</small></html>"""


if __name__=="__main__":
    data=collect()
    (ROOT/"summary.json").write_text(json.dumps(data,indent=2))
    (ROOT/"report.html").write_text(render(data),encoding="utf8")
    for i,r in enumerate(data["runs"],1):
        print(i,round(r["rate"],2),r["whole"]["maximum"],r["whole"]["over50"])
