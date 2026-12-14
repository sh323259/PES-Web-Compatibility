"""Compare a verified local installation with synthetic x86 directory probes."""
import argparse
import json
from pathlib import Path
import winreg
import boot50
from folder50 import FolderView
from install54 import host_view

OUT = Path("build/phase55")
GUEST = "C:\\"


def seed(key, directory):
    return dict(root="HKLM", path=key, values=[
        dict(name="installdir", type="REG_SZ", data=directory)])


def observe(view, name, seconds):
    raw = boot50.run(view, False, seconds, True)
    (OUT / (name+".json")).write_text(json.dumps(raw), encoding="utf8")
    r = raw["runs"][0]
    print(name, [(e["stage"], e.get("code")) for e in r["events"]
                 if e["stage"] in ("process_exit", "dialog", "first_present")])
    return r


def synthetic():
    root = OUT/"rom"
    (root/"marker55.bin").write_bytes(b"AB55")
    key = r"Software\CompatLab\Probe55"
    cases = [("absent", None, {0x550102}),
             ("valid", seed(key, GUEST), {0x550000}),
             ("missing", seed(key, GUEST+"absent55\\"), {0x550302, 0x550303})]
    failed = []
    for name, registry, expected in cases:
        r = observe(FolderView(root, "start.exe", 128, registry=registry), name, 15)
        if r["outcome"] != "exit" or not any(e["stage"] == "process_exit" and
                e.get("code") in expected for e in r["events"]):
            failed.append(name)
    if failed:
        raise SystemExit("Unexpected result: "+", ".join(failed))


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--port", type=int, default=5174)
    parser.add_argument("--root", type=Path)
    parser.add_argument("--record", choices=["local", "repeat", "phase56", "phase56repeat", "phase57", "phase57repeat"], default="local")
    args = parser.parse_args()
    if not 0 < args.port < 65536:
        parser.error("Invalid port")
    boot50.ORIGIN = f"http://127.0.0.1:{args.port}"
    if args.root is not None:
        if OUT.resolve().is_relative_to(args.root.resolve()):
            parser.error("Keep logs outside installation")
        if not host_view(args.root, winreg.KEY_WOW64_32KEY).get("matchesRoot"):
            parser.error("32-bit install directory does not match the selected folder")
    OUT.mkdir(parents=True, exist_ok=True)
    if args.root is None:
        synthetic()
    else:
        registry = seed(r"Software\KONAMI\PES2013", GUEST)
        observe(FolderView(args.root, "pes2013.exe", registry=registry), args.record, 20)


if __name__ == "__main__":
    main()
