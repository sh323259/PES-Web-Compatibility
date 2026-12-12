"""Run isolated Vite development servers for the synthetic RAM comparison."""
import argparse
import os
from pathlib import Path
import socket
import subprocess
import time

from make_storage import memory_config


def probe(mib, cycles, serve=False, flags=False, benchmark=False):
    memory_config(mib)
    root = Path("build/io45", str(mib)).resolve(strict=True)
    address = ("127.0.0.1", 5174)
    with socket.socket() as check:
        check.bind(address)
    env = dict(os.environ, BS_WGB_ROOTS=str(root), VITE_BS_RAM_MB=str(mib),
               VITE_BS_CPU46_FLAGS="1" if flags else "0")
    proc = subprocess.Popen(["bun", "node_modules/vite/bin/vite.js", "--host", address[0],
                             "--port", str(address[1]), "--strictPort"],
                            cwd="../bottleship-v080", env=env,
                            creationflags=getattr(subprocess, "CREATE_NO_WINDOW", 0))
    try:
        for _ in range(100):
            if proc.poll() is not None:
                raise RuntimeError("Vite stopped before startup")
            with socket.socket() as sock:
                sock.settimeout(0.1)
                if sock.connect_ex(address) == 0:
                    break
            time.sleep(0.2)
        else:
            raise TimeoutError("Vite startup")
        if serve:
            print(f"Development profile: {mib} MiB at http://127.0.0.1:5174/?game=dev (Ctrl+C to stop)", flush=True)
            try:
                proc.wait()
            except KeyboardInterrupt:
                pass
            return
        if benchmark:
            subprocess.run(["node", "probes/check_jit.cjs", "../lab"], check=True)
            return
        subprocess.run(["node", "probes/check_memory.cjs", "../lab", str(mib), str(cycles)],
                       check=True, env=env)
    finally:
        proc.terminate()
        proc.wait(timeout=10)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--ram", type=int, choices=(768, 1024, 1536), nargs="+",
                        default=[1536, 1024, 768])
    parser.add_argument("--cycles", type=int, default=3, choices=range(1, 31))
    parser.add_argument("--serve", action="store_true", help="Keep one selected development profile running")
    parser.add_argument("--flags", action="store_true", help="Opt into integer JIT flag locals in the development worker")
    parser.add_argument("--benchmark", action="store_true", help="Compare five CPU profiles using the Phase 4.6 probe")
    args = parser.parse_args()
    if args.benchmark and (args.serve or args.flags or args.ram != [1024]):
        parser.error("--benchmark requires --ram 1024 without --flags or --serve")
    if args.serve and len(args.ram) != 1:
        parser.error("--serve requires one --ram value")
    for profile in args.ram:
        probe(profile, args.cycles, args.serve, args.flags, args.benchmark)
