"""Local boot probe. No installation data is served by an HTTP server."""
import argparse
import io
import json
from pathlib import Path
import re
import tempfile
import secrets
import time
import zipfile
from PIL import Image
from playwright.sync_api import sync_playwright
from folder50 import FolderView

ORIGIN = "http://127.0.0.1:5174"
URL = "/__wgb/?path=memory50.wgb"


def run(view, fixture, seconds=75, lookup_trace=False, *, continue_gpu=False, sample_seconds=0,
        session_setup=None, on_sample=None, trace_interval=0, save_path=None, audio_meter=False, visible=False):
    if trace_interval and (not lookup_trace or trace_interval < 0):
        raise ValueError("Timeline needs lookup tracing and a positive interval")
    results = dict(files=view.count, size=view.size, runs=[])
    tag = chr(34)+secrets.token_hex(16)+chr(34)
    def route(r):
        req = r.request
        engine = getattr(session_setup, "engine64", None)
        if engine and req.url.split("?")[0] == ORIGIN+"/v86.wasm":
            return r.fulfill(path=engine, content_type="application/wasm")
        transform = getattr(session_setup, "worker63", None)
        if transform and req.url.split("?")[0] == ORIGIN+"/src/worker/emulator.worker.ts":
            response = r.fetch()
            return r.fulfill(response=response, body=transform(response.text()))
        # Session-only diagnostics in the trusted Vite development modules.
        if lookup_trace and req.url.split("?")[0] == ORIGIN+"/src/worker/core/thunking/thunk-dispatcher.ts":
            response = r.fetch()
            body = response.text()
            marker = "result = impl(ctx, this.cachedMem8, this.reusableArgs);"
            if body.count(marker) != 1:
                raise RuntimeError("Unexpected Vite dispatcher. Cannot attach lookup trace.")
            hook = Path(__file__).with_name("lookup54.js").read_text(encoding="utf8")
            before = """
            const size56 = () => {
                const p = this.reusableArgs[5] >>> 0, m = this.cachedMem8;
                return p && p+4 <= m.byteLength
                    ? new DataView(m.buffer,m.byteOffset,m.byteLength).getUint32(p,true) : null;
            };
            const query56 = thunkName === "advapi32:RegQueryValueExW"
                ? {buffer:!!this.reusableArgs[4], inputBytes:size56()} : undefined;
            """
            if trace_interval:
                before += """
                if (thunkName === 'd3d9:IDirect3DDevice9_Present') {
                    if (!globalThis.__present511) {
                        globalThis.__present511 = 0;
                        setInterval(() => console.debug("phase50 "+JSON.stringify({
                            presents:globalThis.__present511, calls:this.thunkCount
                        })), 1000);
                    }
                    globalThis.__present511++;
                    globalThis.__frame61?.('present');
                }
                """
            dispatch = marker
            if getattr(session_setup, "profile62", False):
                dispatch = ("const meter62 = globalThis.__api62; "
                            "const start62 = meter62 ? performance.now() : 0; try { " + marker +
                            " } finally { if (meter62) meter62(thunkName, start62); }")
            return r.fulfill(response=response, body=body.replace(marker, before+dispatch+"\n"+hook, 1))
        for path, marker, fields in [
            ("core/pe-loader.ts", 'Logger.startupTrace("dll_mapped", dllNameLower);',
             "{module:dllNameLower,base:baseAddress,size:sizeOfImage,"
             "blocked:(()=>{const pt=system.process?.pageTableManager;"
             "if(!pt?.isPagingEnabled())return null;const pages=[];"
             "for(let i=0;i<sizeOfImage;i+=4096){const addr=baseAddress+i;"
             "if(!pt.isRangeAccessible(addr,1,true))pages.push([i,pt.isRangeAccessible(addr,1)]);}"
             "return pages;})()}"),
            ("modules/userenv.ts", "return wide ? 1 : required;",
             "{profile:wide?'W':'A',capacity,required,ok:true}"),
            ("core/module-registry.ts", "this.modules.delete(nameLower);",
             "{unloaded:nameLower,base:mod.baseAddress,size:mod.size}"),
            ("modules/kernel32/resource.ts", 'Logger.log(LogCategory.KERNEL32, `FindResourceW: Resource ',
             "{missingResource:nameDesc,type:typeDesc,base:hModule,"
             "numericMatch:typeof resourceName==='string' && /^#[0-9]{1,5}$/.test(resourceName)"
             " ? !!findResourceInPE(mem,hModule,resourceType,Number(resourceName.slice(1))) : null}"),
        ]:
            if req.url.split("?")[0] == ORIGIN+"/src/worker/"+path:
                response=r.fetch()
                line='console.debug("phase50 "+JSON.stringify('+fields+'));'
                if path.endswith("/pe-loader.ts") and not fixture:
                    line += """if(!globalThis.__phase53Timer){
                      globalThis.__phase53Timer=setInterval(()=>{
                        const s=system.scheduler,d=system.process?.dispatcher;
                        console.debug("phase50 "+JSON.stringify({sample:true,
                          threads:s.getThreadSummary(),insns:s.getThreadRetiredInsns(),
                          last:d?.lastThunkName,calls:d?.thunkCount,
                          waits:[...s.threads.values()].map(t=>[t.id,t.state,t.waitInfo?.reason,t.waitInfo?.handles?.length])}));
                      },2000);}"""
                body=response.text().replace(marker,line+marker,1)
                if path.endswith("/userenv.ts"):
                    body=body.replace("const fail = (error) => {",
                        'const fail = (error) => {console.debug("phase50 "+JSON.stringify({profileError:error}));',1)
                if path.endswith("/resource.ts"):
                    found='Logger.log(LogCategory.KERNEL32, `FindResourceW: Found '
                    trace='console.debug("phase50 "+JSON.stringify({found:nameDesc,type:typeDesc,base:hModule}));'
                    body=body.replace(found,trace+found,1)
                return r.fulfill(response=response,body=body)
        if req.url != ORIGIN+URL:
            if req.url.startswith(ORIGIN+"/") and "/__wgb" not in req.url:
                return r.continue_()
            return r.abort()
        headers = {"ETag":tag, "Accept-Ranges":"bytes", "Content-Length":str(view.size),
                   "Content-Type":"application/octet-stream", "Cache-Control":"no-store"}
        if req.method == "HEAD":
            return r.fulfill(status=200, headers=headers)
        m = re.fullmatch(r"bytes=(\d+)-(\d*)", req.headers.get("range", ""))
        if req.method != "GET" or not m:
            return r.abort()
        a, b = int(m[1]), min(view.size, int(m[2])+1 if m[2] else view.size)
        body = view.span(a,b)
        headers.update({"Content-Range":f"bytes {a}-{b-1}/{view.size}", "Content-Length":str(b-a)})
        r.fulfill(status=206, headers=headers, body=body)

    with sync_playwright() as pw:
        browser = pw.chromium.launch(channel="msedge", headless=not visible)
        ctx = browser.new_context(service_workers="block", viewport={"width":960,"height":720})
        ctx.add_init_script(path=Path(__file__).with_name("free_cursor.js"))
        ctx.route("**/*",route)
        ctx.route_web_socket("**/*",lambda ws: ws.close())
        results["edge"] = browser.version
        for trial in range(2 if fixture else 1):
            page = ctx.new_page()
            events, errors = [], []
            record = dict(events=events, errors=errors)
            results["runs"].append(record)
            page.on("pageerror",lambda e: errors.append(str(e)[:240]))
            def log(msg):
                if msg.text.startswith("phase50 "):
                    record.setdefault("details",[]).append(json.loads(msg.text[8:]))
                if msg.type == "error" and len(errors)<12:
                    errors.append(msg.text[:300])
            page.on("console",log)
            if audio_meter:
                page.add_init_script(path=Path(__file__).with_name("audio513.js"))
            page.goto(ORIGIN+"/?game=dev",wait_until="domcontentloaded")
            page.wait_for_function("!!window.worker && typeof window.loadApp==='function'")
            page.mouse.click(480,360)
            worker = next((w for w in page.workers if "emulator.worker" in w.url),None) or page.wait_for_event("worker",predicate=lambda w:"emulator.worker" in w.url)
            worker.evaluate("self.__startup49=true")
            if save_path is not None:
                import saves517
                record["restoredBytes"] = saves517.restore(page, save_path)
            if session_setup is not None:
                session_setup(worker)
            start = time.monotonic()
            page.expose_function("trace50",lambda e: events.append(dict(e,ms=round((time.monotonic()-start)*1000))))
            page.evaluate("""url=>{
              window.worker.addEventListener('message',({data:d})=>{
                if(d.type==='show_message_box') window.trace50({stage:'dialog',kind:d.uType,
                    caption:String(d.caption||'').slice(0,100),text:String(d.text||'').slice(0,320)});
                if(d.type==='startup49') window.trace50({stage:d.stage,dll:d.dll,api:d.api});
                if(d.type==='loading_progress') window.phase50=d.phase;
                if(['first_present','process_exit','error'].includes(d.type))
                    window.trace50({stage:d.type,code:d.exitCode,crash:d.crashed,
                        reason:String(d.fault?.reason||d.message||'').slice(0,240),eip:d.fault?.eip,
                        address:d.fault?.faultAddr,thread:d.fault?.threadId,errorCode:d.fault?.errorCode,
                        last:d.fault?.lastThunk, recent:d.fault?.recentCalls?.slice(-8),
                        faults:d.fault?.faults?.slice?.(-4)?.map(({eip,faultAddr,lastThunk})=>({eip,faultAddr,lastThunk})),misses:d.fault?.getProcMisses?.slice?.(-6)});
              });
              void window.loadApp(url);
            }""",URL)
            record["outcome"]="timeout"
            stages = []
            last_pixels = None
            sample_start = None
            while time.monotonic()-start < seconds:
                page.wait_for_timeout(300)
                stages = [e["stage"] for e in events]
                if continue_gpu and not record.get("continuedGpu") and any(
                    e["stage"] == "dialog" and e["kind"] == 50 and
                    all(token in e["text"].lower() for token in ("video card", "gpu", "vram"))
                    for e in events[-1:]
                ):
                    page.get_by_role("button", name="Ignore", exact=True).click(timeout=3500)
                    record["continuedGpu"] = True
                if "process_exit" in stages or "error" in stages:
                    record["outcome"]="exit" if "process_exit" in stages else "error"
                    if any(e.get("crash") for e in events):
                        record["outcome"]="crash"
                    break
                if "first_present" in stages:
                    box = page.locator("canvas").first.bounding_box(timeout=2000)
                    if not box or box["width"]<100:
                        continue
                    img = Image.open(io.BytesIO(page.screenshot(clip=box))).convert("RGB")
                    record["nonuniform"] = any(lo!=hi for lo,hi in img.getextrema())
                    if sample_seconds and not fixture:
                        now = time.monotonic()
                        if sample_start is None:
                            sample_start = now
                            record["samples"] = record["changes"] = record["colored"] = 0
                        pixels = img.resize((48, 27)).tobytes()
                        record["samples"] += 1
                        record["colored"] += int(record["nonuniform"])
                        record["changes"] += int(last_pixels is not None and last_pixels != pixels)
                        last_pixels = pixels
                        record["spanMs"] = round((now-sample_start)*1000)
                        if trace_interval and record["samples"] % trace_interval == 0:
                            latest = next((d for d in reversed(record.get("details", []))
                                           if d.get("sample")), {})
                            gpu = next((d for d in reversed(record.get("details", []))
                                        if "presents" in d), {})
                            record.setdefault("timeline", []).append(dict(
                                n=record["samples"], ms=record["spanMs"], reads=view.requests,
                                mb=view.read_bytes >> 20, errors=len(errors),
                                calls=max(latest.get("calls", 0), gpu.get("calls", 0)) or None,
                                api=latest.get("last"), threads=latest.get("threads"),
                                insns=latest.get("insns"), waits=latest.get("waits"),
                                presents=gpu.get("presents"),
                                rgb=img.getextrema()))
                            if audio_meter:
                                record["timeline"][-1]["audio"] = page.evaluate("window.audio513")
                        if on_sample and on_sample(page, img, record["samples"], record["spanMs"]):
                            record["outcome"] = "observer_stop"
                            break
                        if now-sample_start < sample_seconds:
                            page.wait_for_timeout(650)
                            continue
                    if fixture:
                        colors=[img.getpixel((int(img.width*(i+.5)/10),img.height//2)) for i in range(10)]
                        expected=[(32,188,128)]*10
                        if trial:
                            expected[7]=(255,160,40)
                        if colors != expected:
                            continue
                        record["checks"]=10
                    elif not record["nonuniform"] and time.monotonic()-start<30:
                        continue
                    record["outcome"]="present"
                    break
            if record["outcome"] == "timeout" and "dialog" in stages:
                samples = [d for d in record.get("details", []) if d.get("sample")]
                if (samples and samples[-1].get("last") in ("user32:MessageBoxW", "user32:MessageBoxA")
                        and samples[-1]["threads"]["waiting"] == samples[-1]["threads"]["total"] > 0):
                    record["outcome"] = "dialog_wait"
            if save_path is not None and record["outcome"] in ("observer_stop", "present"):
                page.wait_for_timeout(1500)
                record["savedBytes"] = saves517.snapshot(page, save_path)
            record["phase"]=page.evaluate("window.phase50")
            if session_setup is None:
                print(record["outcome"],len(events),view.requests,errors[:2],flush=True)
            page.wait_for_timeout(500)
            page.close()
        browser.close()
    results.update(requests=view.requests,bytesRead=view.read_bytes)
    return results


def main():
    parser=argparse.ArgumentParser()
    parser.add_argument("--root",type=Path)
    parser.add_argument("--exe",default="pes2013.exe")
    parser.add_argument("--seconds",type=int,default=75)
    parser.add_argument("--port",type=int,default=5174)
    parser.add_argument("--record",type=lambda s: s if re.fullmatch(r"[a-zA-Z0-9_-]+",s) else parser.error("Invalid record name"))
    parser.add_argument("--lookup-trace", action="store_true")
    args=parser.parse_args()
    if not 1 <= args.port <= 65535 or args.seconds <= 0:
        parser.error("Invalid port or duration")
    global ORIGIN
    ORIGIN = f"http://127.0.0.1:{args.port}"
    out=Path("build/phase50")
    out.mkdir(parents=True,exist_ok=True)
    if args.root:
        if out.resolve().is_relative_to(args.root.resolve()):
            raise ValueError("Keep logs outside installation")
        result=run(FolderView(args.root,args.exe),False,args.seconds,args.lookup_trace)
        dest=out/"local.json" if not args.record else out/(args.record+".json")
    else:
        with tempfile.TemporaryDirectory() as tmp:
            with zipfile.ZipFile("build/io43/small.wgb") as z:
                for name in ["storage.exe","state.dat","bank00.bin","bank19.bin","bank40.bin",
                             "tiles/000/00000.dat","tiles/099/99573.dat"]:
                    z.extract("rom/"+name,tmp)
            root=Path(tmp)/"rom"
            state=root/"state.dat"
            before=state.read_bytes()
            result=run(FolderView(root,"storage.exe",128),True)
            result["unchanged"]=before==state.read_bytes()
            dest=out/"fixture.json"
    dest.write_text(json.dumps(result,indent=2),encoding="utf8")
    if not args.root and (not result["unchanged"] or any(r.get("checks")!=10 for r in result["runs"])):
        raise SystemExit("Storage check failed")


if __name__=="__main__":
    main()
