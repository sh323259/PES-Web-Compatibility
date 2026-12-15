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
            for (const [index, method, getter, initial] of [
                [4, "setBlockChaining", "isBlockChainingEnabled", false],
                [10, "setX87Locals", "isX87LocalsEnabled", false],
                [11, "setPushRunCoalescing", "isPushRunCoalescingEnabled", true],
                [12, "setRetChaining", "isRetChainingEnabled", true]
            ]) {
                slot = +initial;
                clears = writes = 0;
                pm.wasmExports.get_jit_config = i => i === index ? slot : -1;
                pm.wasmExports.set_jit_config = (i, v) => {
                    if (i !== index) throw Error("wrong chain slot");
                    writes++; slot = v; return 0;
                };
                pm[method](initial);
                pm[method](!initial);
                pm[method](!initial);
                if (writes !== 1 || clears !== 1 || slot !== +(!initial)) throw Error("warm");
                slot = +initial;
                pm[method](!initial);
                pm[method](!initial, true);
                if (writes !== 3 || clears !== 3 || slot !== +(!initial)) throw Error("reload");
                pm.wasmExports.set_jit_config = () => 1;
                let rejected = false;
                try { pm[method](initial); } catch { rejected = true; }
                if (!rejected || pm[getter]() === initial || clears !== 3) throw Error("rejection");
            }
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
