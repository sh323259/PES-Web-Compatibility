"""Install dependencies inside the extracted release directory."""
from pathlib import Path
import os
import shutil
import subprocess as sp
import sys
import urllib.request

ROOT = Path(__file__).resolve().parent
ENV = ROOT / ".alpha"
BS = ENV / "bottleship"
REV = "9da2590a0b38e8341c1d6e77ebc8227a4bee4eee"


def install():
    os.chdir(ROOT)
    for tool in ("node", "npm.cmd", "git"):
        if not shutil.which(tool):
            sys.exit("Missing " + tool + ". See README_KO.md")
    if sys.version_info[:2] != (3, 12):
        sys.exit("Use Windows Python 3.12 x64.")
    if (ENV / "ready").exists():
        return
    ENV.mkdir(exist_ok=True)
    run = sp.check_call
    if not BS.exists():
        run(["git", "clone", "--depth", "1", "--branch", "v0.8.0",
             "https://github.com/jenissimo/bottleship.git", str(BS)])
    if sp.check_output(["git","rev-parse","HEAD"],cwd=BS,text=True).strip()!=REV:
        sys.exit("Unexpected BottleShip version")
    run(["git","submodule","update","--init","--depth","1","vendor/v86"],cwd=BS)
    if not (ENV / "patched").exists():
        run([sys.executable,"runtime/apply_graphics.py",str(BS)])
        (ENV / "patched").touch()
    if not (ENV / "shader").exists():
        wasm = ENV / "compiler.wasm"
        urllib.request.urlretrieve("https://github.com/unknown-gd/vkd3d-wasm/releases/download/0182fc9c/vkd3d-shader.wasm",wasm)
        run([sys.executable,"runtime/install_compiler.py",str(BS),str(wasm)])
        (ENV / "shader").touch()
    run([sys.executable,"-m","pip","install","--only-binary=:all:","--target",str(ENV/"python"),
         "playwright==1.66.0","Pillow==12.3.0"])
    run(["npm.cmd","install","--prefix",str(ENV),"--ignore-scripts","--no-audit","--no-fund",
         "@oven/bun-windows-x64@1.4.5"])
    bun = ENV/"node_modules/@oven/bun-windows-x64/bin/bun.exe"
    env = dict(os.environ, PATH=str(bun.parent)+os.pathsep+os.environ["PATH"])
    run([str(bun),"install","--frozen-lockfile","--ignore-scripts"],cwd=BS,env=env)
    run([str(bun),"run","predev"],cwd=BS,env=env)
    (ENV/"ready").touch()


if __name__ == "__main__":
    install()
