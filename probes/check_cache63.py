"""Test the actual development PreemptionManager on a stub slot without any guest."""
import argparse
from playwright.sync_api import sync_playwright


def check(port):
    origin = f"http://127.0.0.1:{port}"
    with sync_playwright() as pw:
        browser = pw.chromium.launch(channel="msedge", headless=True)
        page = browser.new_page(service_workers="block")
        def route(r):
            if r.request.url == origin+"/test63":
                return r.fulfill(content_type="text/html", body="<title>JIT test</title>")
            if r.request.url.startswith(origin+"/"):
                return r.continue_()
            r.abort()
        page.route("**/*", route)
        page.goto(origin+"/test63")
        result = page.evaluate("""async () => {
            const {PreemptionManager} = await import("/src/worker/core/cpu/preemption-manager.ts");
            const pm = new PreemptionManager();
            let slot = 0, clears = 0, writes = 0;
            pm.wasmExports = {
                get_jit_config: i => i === 21 ? slot : -1,
                set_jit_config(i,v) { if (i !== 21) throw Error("wrong slot");
                    writes++; slot=v; return 0; },
                jit_clear_cache_js() { clears++; }
            };
            const steps = [];
            for (const v of [false,true,true,false,false]) {
                pm.setFlagLocals(v);
                steps.push([slot,writes,clears]);
            }
            slot = 1;
            pm.setFlagLocals(false);
            steps.push([slot,writes,clears]);
            pm.setFlagLocals(false,true);
            steps.push([slot,writes,clears]);
            return steps;
        }""")
        browser.close()
        if result != [[0,0,0],[1,1,1],[1,1,1],[0,2,2],[0,2,2],[0,3,3],[0,4,4]]:
            raise AssertionError(result)
        print("JIT cache checks passed", result)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--port", type=int, default=5174)
    check(parser.parse_args().port)
