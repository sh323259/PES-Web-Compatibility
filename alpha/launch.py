"""Interactive Windows launcher. Never persist the installation or registry data."""
from pathlib import Path
import socket
import subprocess as sp
import sys
import time
import winreg

from setup import BS, ENV, ROOT, install


def session(worker):
    from install58 import KEY
    with winreg.OpenKey(winreg.HKEY_LOCAL_MACHINE, KEY, 0,
                        winreg.KEY_QUERY_VALUE | winreg.KEY_WOW64_32KEY) as key:
        code, kind = winreg.QueryValueEx(key, "code")
    if kind != winreg.REG_SZ or not code:
        raise ValueError("Registration unavailable")
    worker.evaluate(r"""async ([key, value]) => {
        const path = '/src/worker/runtime/filesystem/registry.ts';
        const resource = performance.getEntriesByType('resource')
            .find(e => e.name.split('?')[0] === location.origin + path);
        const {RegistryStore} = await import(resource?.name || location.origin + path);
        const proto = RegistryStore.prototype, read = proto.getValue;
        proto.getValue = function(handle, name) {
            if (handle === this.guestKey('HKLM', key) && name?.toLowerCase() === 'code')
                return {name, type:'REG_SZ', data:value};
            return read.call(this, handle, name);
        };
    }""", [KEY, code])


def play(root, allow_code, smoke=False):
    sys.path[:0] = [str(ENV/"python"), str(ROOT/"probes")]
    import startup59 as app
    from playwright.sync_api import Error
    app.installation(root)
    if not (root/"pes2013.exe").is_file() or ROOT.is_relative_to(root):
        raise ValueError("Choose the installed game directory")
    with socket.socket() as sock:
        sock.bind(("127.0.0.1", 0))
        port = sock.getsockname()[1]
    app.boot50.ORIGIN = f"http://127.0.0.1:{port}"
    server = sp.Popen(["node","node_modules/vite/bin/vite.js","--host","127.0.0.1",
                       "--port",str(port),"--strictPort"],cwd=BS)
    try:
        for _ in range(200):
            if server.poll() is not None:
                raise RuntimeError("Vite stopped")
            try:
                with socket.create_connection(("127.0.0.1",port), timeout=.2):
                    break
            except OSError:
                time.sleep(.1)
        else:
            raise TimeoutError("Vite")
        def monitor(page, image, n, ms):
            if smoke and n % 3 == 0:
                page.keyboard.press("Enter", delay=175)
            return smoke and n >= 32
        try:
            result = app.observe(root, session if allow_code else lambda worker: None,
                                 sample_seconds=3600, on_sample=monitor,
                                 trace_interval=5, visible=not smoke)
        except Error as exc:
            if not smoke and "has been closed" in str(exc):
                return
            raise
        print(result["outcome"], result["samples"], result["changes"])
        if result["crash"] or result["installError"] or not result["samples"]:
            raise RuntimeError("Startup")
        if smoke and (result["samples"] < 32 or result["changes"] < 5):
            raise RuntimeError("Frame check")
    finally:
        if server.poll() is None:
            server.terminate()
        server.wait()


def main():
    import tkinter as tk
    from tkinter import filedialog, messagebox
    ui = tk.Tk()
    ui.withdraw()
    folder = filedialog.askdirectory(title="Windows에 설치한 pes2013.exe가 있는 폴더 선택")
    if not folder:
        return
    allow = messagebox.askyesnocancel("로컬 등록 정보 사용",
        "이 게임에 Windows의 PES2013 등록값(code)을 이번 실행 동안 제공할까요?\n"
        "신뢰하는 설치본에서만 허용하세요. 거절하면 실행이 제한될 수 있습니다.")
    ui.destroy()
    if allow is not None:
        play(Path(folder).resolve(), allow)


if __name__ == "__main__":
    install()
    try:
        main()
    except Exception as exc:
        sys.exit("Launch stopped (" + type(exc).__name__ + "). See README_KO.md.")
