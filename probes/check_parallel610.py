"""Byte-level transfer checks with an actual Edge worker and the live shipping method."""
import argparse
from playwright.sync_api import sync_playwright


def check(port):
    origin = f"http://127.0.0.1:{port}"
    with sync_playwright() as pw:
        browser = pw.chromium.launch(channel="msedge", headless=True)
        page = browser.new_page(service_workers="block")
        def route(r):
            if r.request.url == origin+"/transfer610":
                return r.fulfill(headers={"Cross-Origin-Opener-Policy":"same-origin","Cross-Origin-Embedder-Policy":"require-corp"}, content_type="text/html", body="<title>Queue test</title>")
            if r.request.url.startswith(origin+"/"):
                return r.continue_()
            r.abort()
        page.route("**/*", route)
        page.goto(origin+"/transfer610")
        result = page.evaluate("""async () => {
            const { D3D9RenderClient } = await import("/src/worker/render/d3d9-render-client.ts");
            const src = `
              let count=0;
              self.onmessage=({data:{batch,bytes,end}})=>{
                const u=new Uint8Array(bytes);
                let ok=++count===batch;
                for(let i=0;i<end;i++)if(u[i]!==((batch*7+i)&255)){ok=false;break}
                postMessage({type:"retired",batch,bytes,ok},[bytes]);
              };
            `;
            const url=URL.createObjectURL(new Blob([src],{type:"text/javascript"}));
            const worker=new Worker(url);
            const c=Object.assign(Object.create(D3D9RenderClient.prototype),{
              worker, batch:0, returnedBuffers:[], seededSize:0, smallRun:0,
              sentHandlerGeneration:1, sentMethodCount:0, handlers:{getWbufHandlerGeneration:()=>1},
              syncPresentTarget(){}, exchangeStats:{batches:0,bytes:0,seeds:0,shrinks:0,peakCapacity:0},
              counters:{batches:0,bytes:0,recycledBatches:0,retiredBatch:0,maxInFlight:0},
              presents:{retire(){}},retireWaiters:[]
            });
            let queue=new Uint8Array(1<<20),verified=0,detached=0;
            try {
                for(let n=1;n<=32;n++){
                    globalThis.__exchange610=n>8;
                    const end=n%4===0?1048576:262144;
                    for(let i=0;i<end;i++)queue[i]=(n*7+i)&255;
                    const reply=new Promise((resolve,reject)=>{
                        const timeout=setTimeout(()=>reject(Error("worker timeout")),5000);
                        worker.onmessage=e=>{clearTimeout(timeout);resolve(e.data)};
                        worker.onerror=()=>reject(Error("worker error"));
                    });
                    const next=c.ship(queue,end,1,[]);
                    if(next){
                        if(queue.byteLength)throw Error("buffer still attached");
                        detached++;
                        queue=new Uint8Array(next);
                    }
                    queue.fill(0,0,end);
                    const msg=await reply;
                    if(!msg.ok||msg.batch!==n)throw Error("worker data mismatch");
                    verified+=end;
                    c.onMessage(msg);
                }
                return [c.counters.retiredBatch,detached,verified];
            } finally {worker.terminate(); URL.revokeObjectURL(url)}
        }""")
        browser.close()
        if result != [32,24,14680064]:
            raise AssertionError(result)
        print(result)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--port",type=int,default=5174)
    check(parser.parse_args().port)
