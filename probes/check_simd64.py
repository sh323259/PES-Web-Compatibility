"""Run the synthetic matrix in baseline and candidate modes."""
import argparse
from pathlib import Path
import boot50
from folder50 import FolderView
from simd64 import ENGINE


def trial(enabled):
    def setup(worker):
        pass
    def transform(body):
        marker = 'v86Inner["tick_hooks_before"] = () => {'
        if body.count(marker) != 1:
            raise ValueError("worker mismatch")
        body = body.replace(marker, "let last64 = -1;"+marker+"""
            const count64 = cpu.wm.exports.shuffle64_status() >>> 1;
            if (last64 !== count64) {
                last64 = count64;
                console.debug("phase50 "+JSON.stringify({emits64:count64}));
            }
        """)
        return body.replace(marker, f"cpu.wm.exports.shuffle64_set({int(enabled)});"+marker)
    setup.worker63 = transform
    setup.engine64 = ENGINE.resolve(strict=True)
    view = FolderView(Path("build/phase64/rom"), "start.exe", 128)
    r = boot50.run(view,False,90,session_setup=setup)["runs"][0]
    code = next((e.get("code") for e in r["events"] if e["stage"]=="process_exit"),None)
    emits = max(d.get("emits64",-1) for d in r["details"])
    print(enabled,r["outcome"],code,emits,flush=True)
    if (enabled and emits <= 0) or (not enabled and emits != 0):
        raise ValueError("Unexpected JIT path")
    if r["outcome"]!="exit" or code!=0x640000:
        raise ValueError("SHUFPS mismatch or incomplete trial")


if __name__ == "__main__":
    parser=argparse.ArgumentParser()
    parser.add_argument("--port",type=int,default=5174)
    boot50.ORIGIN=f"http://127.0.0.1:{parser.parse_args().port}"
    for option in (False, True):
        trial(option)
