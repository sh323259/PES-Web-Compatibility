from pathlib import Path
import boot50
from folder50 import FolderView

ENGINE = Path("build/phase6105/v86/build/wasm32-unknown-unknown/release/v86.wasm")


def trial(mode):
    def setup(worker):
        pass
    def instrument(body):
        marker = 'v86Inner["tick_hooks_before"] = () => {'
        if body.count(marker) != 1:
            raise ValueError("Unexpected worker")
        return body.replace(marker, f"cpu.wm.exports.trial_mode({mode}); let last5 = '';"+marker+"""
            const w5=cpu.wm.exports;
            const sites=[w5.trial_status(1),w5.trial_status(2)];
            if (sites.join()!==last5) {
                last5=sites.join();
                console.debug("phase50 "+JSON.stringify({sites}));
            }
        """)
    setup.worker63 = instrument
    setup.engine64 = ENGINE.resolve(strict=True)
    view = FolderView(Path("build/phase6105/rom"), "start.exe", 128)
    run = boot50.run(view, False, 60, session_setup=setup)["runs"][0]
    code = next((e.get("code") for e in run["events"] if e["stage"]=="process_exit"), None)
    sites = [d["sites"] for d in run.get("details",[]) if "sites" in d][-1]
    print(mode,code,sites,flush=True)
    if run["outcome"]!="exit" or not code or any(bool(x)!=bool(mode & (1<<i)) for i,x in enumerate(sites)):
        raise ValueError("Missing test path")
    return code


if __name__ == "__main__":
    import sys
    boot50.ORIGIN = "http://127.0.0.1:"+str(int(sys.argv[1]))
    if len({trial(i) for i in range(4)}) != 1:
        raise ValueError("Different x87 results")
