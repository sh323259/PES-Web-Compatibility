"""Validate startup observations and correlate guest gaps with worker events."""
import json
from zipfile import ZipFile,ZIP_DEFLATED
if __package__:
    from .run_startup416 import ROOT,PLAN
    from .report_endurance415 import intervals
else:
    from run_startup416 import ROOT,PLAN
    from report_endurance415 import intervals


def inspect(r,t,events,spec):
    seconds,mask,mode,reuse=spec
    if (r["seconds"],r["mask"],r["mode"],r.get("reuse",False))!=spec or r["bundle"]!=f"start416-{mask}":
        raise ValueError("Unexpected condition")
    exits=[(e["boot"],e["code"],e["crashed"]) for e in r["events"] if e["type"]=="process_exit"]
    if not r["pass"] or exits!=[(0,0,False),(1,0,False)] or r["jitChecks"]!=[1]*4:
        raise ValueError("Abnormal exit or JIT")
    expected=seconds//60+1
    if r["restored"]!=expected or [s["gen"] for s in r["samples"] if s["pressed"]]!=list(range(1,expected+2)):
        raise ValueError("Save mismatch")
    if any(s["peak"]<=-80 or abs(s["hz"]-441)>=10 for s in r["samples"]):
        raise ValueError("Audio lost")
    times=t["present"]
    # CDP drains events after the measurement while Present keeps running.
    # Require complete coverage, then use fixed windows ending at the requested time.
    if not times or times[-1]-times[0]<seconds*1000000 or any(a>=b for a,b in zip(times,times[1:])):
        raise ValueError("Invalid timing series")
    early=intervals(times,0,min(seconds,30))
    late=intervals(times,30,60) if seconds>=60 else None
    windows=[intervals(times,start,start+30) for start in range(0,seconds-29,30)]
    mem=[[s["t"],s["privateMiB"]] for s in r["samples"] if "privateMiB" in s and s["t"]<=seconds*1000]
    if mode!="quiet" and len(mem)<seconds-1:
        raise ValueError("Missing memory samples")
    io=events.get("io")
    if mode!="plain" and mask&4:
        key="reused" if reuse else "standalone"
        if not io or io["source"]!="SyncAccessHandleSource" or io["reads"]<100 or io[key]!=io["reads"]:
            raise ValueError("Expected OPFS path not observed")
    end=round(early["worstAtSec"]*1e6)
    start=end-round(early["maximum"]*1000)
    major=[(at,d) for name,at,d in events.get("log",[]) if name=="MajorGC" and 0<=at<seconds*1000000]
    overlap=[name for name,at,d in events.get("log",[]) if at<end and at+d>start]
    worst=intervals(times,0,seconds)
    finish=round(worst["worstAtSec"]*1e6)
    whole_events=[[name,at,d] for name,at,d in events.get("log",[])
                  if at<finish and at+d>finish-round(worst["maximum"]*1000)]
    return dict(traceSeconds=(times[-1]-times[0])/1e6,wholeEvents=whole_events if events else None,seconds=seconds,mask=mask,mode=mode,reuse=reuse,early=early,late=late,windows=windows,whole=worst,
                rate=r.get("rate"),memory=mem,io=io,majorGC=major if events else None,
                overlap=overlap if events else None,restored=r["restored"])


def collect():
    folders=json.loads((ROOT/"runs.json").read_text())
    if len(set(folders))!=len(PLAN) or len(folders)!=len(PLAN):
        raise ValueError("Incomplete or repeated runs")
    rows=[]
    versions=set()
    with ZipFile(ROOT/"data.zip","w",compression=ZIP_DEFLATED) as archive:
        for i,(name,spec) in enumerate(zip(folders,PLAN)):
            files={}
            for file in ("report","timing","events"):
                path=ROOT/name/(file+".json")
                if file=="events" and spec[2]=="plain":
                    continue
                files[file]=json.loads(path.read_text())
                archive.write(path,f"{i+1}/{path.name}")
            versions.add(files["report"]["edge"])
            rows.append(inspect(files["report"],files["timing"],files.get("events",{}),spec))
    if len(versions)!=1:
        raise ValueError("Mixed Edge versions")
    return {"edge":versions.pop(),"runs":rows}


def render(data):
    runs=data["runs"]
    page=f"""<!doctype html><html lang="ko"><meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1"><title>4.16 초기 프레임 지연</title>
<style>body{{background:#f3f5f8;color:#1a3350;font:16px/1.7 system-ui;max-width:1060px;margin:3em auto;padding:0 4%}}
h2{{margin:2em 0 .5em;font-size:1.25em}}section{{overflow:auto}}table{{border-collapse:collapse;width:100%;white-space:nowrap;background:white}}
td,th{{padding:9px;text-align:right;border-bottom:1px solid #d8e2e8;font-variant-numeric:tabular-nums}}
td:first-child,th:first-child{{text-align:left}}th{{background:#183850;color:white}}
strong{{color:#007467}}small{{color:#4b6174}}svg{{background:white;fill:#405775;font:14px system-ui}}
i{{display:block;height:5px;background:#be562c}}tr.on i{{background:#008274}}tr.on{{background:#e8f6f3}}</style>
<small>PHASE 4.16 · Edge {data["edge"]} · 640×480 Windows x86 합성 예제</small>
<h1>파일 읽기 버퍼와 초기 프레임 지연</h1>
<p>그래픽·CPU·파일 부하를 유지하고, 동기 파일 읽기 직후 데이터를 복사하는 경우에 512 KiB 버퍼를 재사용했다.
아래 값은 게스트 D3D9 Present 호출 간격이다. 실제 경기나 디스플레이의 표시 FPS는 측정하지 않았다.</p>
<h2>65초 실행 · 첫 30초와 다음 30초</h2>
<section><table><tr><th>회차 / 버퍼</th><th>초기 P99 ms</th><th>초기 최장 ms</th>
<th>초기 50ms 초과</th><th>후반 최장 ms</th><th>후반 50ms 초과</th><th>전체 최장 ms</th><th>발생 초</th><th>진행량/초</th></tr>"""
    for i,r in enumerate(runs,1):
        if r["seconds"]!=65:
            continue
        e,l=r["early"],r["late"]
        page+=f"""<tr class="{'on' if r['reuse'] else ''}"><td>{i} · {'재사용' if r['reuse'] else '기존'}</td>
<td>{e["p99"]:.2f}</td><td>{e["maximum"]:.2f}<i style="width:{min(100,e["maximum"])}%"></i></td>
<td>{e["over50"]}</td><td>{l["maximum"]:.2f}</td><td>{l["over50"]}</td><td>{r["whole"]["maximum"]:.2f}</td><td>{r["whole"]["worstAtSec"]:.2f}</td><td>{r["rate"]:.2f}</td></tr>"""
    page+="""</table></section><small>상세 추적은 껐다. 매초 화면과 메모리를 측정했다. 초기와 후반은 각각 0~30초와 30~60초다. 전체 최장값에는 마지막 5초도 포함했다. 진행량은 전체 측정 구간의 평균이다.</small>
<h2>초기 렌더러 전용 메모리 · MiB</h2>
<p style="color:#be562c">● 기존 <strong>　● 재사용</strong>　복합 부하 상세 측정 전체 · 점은 각 실행의 최장 간격 발생 시점</p>"""
    traces=[r for r in runs if r["mode"]=="detail" and r["mask"]==7 and r["seconds"]==14]
    lo=min(v for r in traces for _,v in r["memory"])//100*100
    hi=(max(v for r in traces for _,v in r["memory"])//100+1)*100
    page+='<svg viewBox="0 0 900 280" width="100%" role="img" aria-label="초기 14초 메모리 변화">'
    for i in range(5):
        page+=f'<text x="6" y="{25+i*52}">{hi-(hi-lo)*i/4:.0f}</text><path d="M60 {20+i*52}H870" stroke="#d8e2e8"/>'
    for i in range(8):
        page+=f'<text x="{50+i*115}" y="264">{2*i}초</text>'
    for r in traces:
        color="#008274" if r["reuse"] else "#be562c"
        points=[(60+t*.0575,20+(hi-m)*208/(hi-lo)) for t,m in r["memory"]]
        line=" ".join(f"{x:.1f},{y:.1f}" for x,y in points)
        page+=f'<polyline points="{line}" fill="none" stroke="{color}" stroke-width="1.8"/>'
        x=60+r["early"]["worstAtSec"]*57.5
        for (a,b),(c,d) in zip(points,points[1:]):
            if a<=x<=c:
                page+=f'<circle cx="{x}" cy="{b+(d-b)*(x-a)/(c-a)}" r="4" fill="{color}"/>'
                break
    page+="""</svg><small>메모리는 1초 표본을 직선으로 이었다. 점의 높이는 보간값이다. 시각은 각 측정 시작 기준으로 근사했다.</small>
<h2>14초 진단 · 부하별 비교</h2><section><table><tr><th>회차 / 조건</th><th>버퍼</th><th>최장 ms</th><th>발생 초</th><th>MajorGC 횟수</th><th>최장 간격과 겹침</th><th>최고 MiB</th></tr>"""
    for i,r in enumerate(runs,1):
        if r["seconds"]!=14:
            continue
        name={3:"파일 제외",5:"CPU 제외",6:"그래픽 제외",7:"복합"}[r["mask"]]
        if r["mode"]=="quiet":
            name+=" · 중간 조회 생략"
        peak=f'{max(v for _,v in r["memory"]):,.0f}' if r["memory"] else "—"
        e=r["early"]
        page+=f"""<tr class="{'on' if r['reuse'] else ''}"><td>{i} · {name}</td><td>{'재사용' if r['reuse'] else '기존'}</td>
<td>{e["maximum"]:.2f}</td><td>{e["worstAtSec"]:.2f}</td><td>{len(r["majorGC"])}</td>
<td>{'예' if 'MajorGC' in r['overlap'] else '아니요'}</td><td>{peak}</td></tr>"""
    page+="""</table></section><p>MajorGC는 V8의 큰 메모리 회수 이벤트다. 동시 발생만으로 지연 전체를 설명할 수 없다.
압축을 풀지 않고 직접 읽을 수 있는 로컬 파일에서 시험했다. 다른 저장 장치와 실제 경기에는 별도 검증이 필요하다.</p>"""
    long=next(r for r in runs if r["seconds"]==180)
    page+="""<h2>재사용 설정 · 3분 연속 확인</h2>
<section><table><tr><th>초</th><th>P99 ms</th><th>최장 ms</th><th>50ms 초과</th><th>메모리 최저 ~ 최고 MiB</th></tr>"""
    for i,w in enumerate(long["windows"]):
        memory=[v for t,v in long["memory"] if i*30000<=t<(i+1)*30000]
        page+=f"""<tr><td>{30*i}–{30*(i+1)}</td><td>{w["p99"]:.2f}</td><td>{w["maximum"]:.2f}</td>
<td>{w["over50"]}</td><td>{min(memory):,.0f} ~ {max(memory):,.0f}</td></tr>"""
    follow=runs[-1]["whole"]
    return page+f"""</table></section><h2>장시간 지연 재확인</h2>
<p>75초 상세 추적에서 가장 긴 간격은 {follow["worstAtSec"]:.2f}초에 {follow["maximum"]:.2f}ms였다.
초기 구간의 개선만으로 전체 실행이 더 부드러워졌다고 볼 수 없다. 버퍼 재사용은 실험 옵션으로 유지했다.</p></html>"""


if __name__=="__main__":
    data=collect()
    (ROOT/"summary.json").write_text(json.dumps(data,indent=2))
    (ROOT/"report.html").write_text(render(data),encoding="utf8")
    for i,r in enumerate(data["runs"],1):
        print(i,r["mask"],r["reuse"],r["early"]["maximum"],(r["late"] or {}).get("maximum"))
