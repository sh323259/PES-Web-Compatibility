"""Windows host counters for one headless Edge session. Logs stay local."""
import ctypes as c
import json
from pathlib import Path
import struct
import subprocess
import threading
import time

import psutil
import pynvml as nv
from scheduler68 import SchedulerCapture


def now():
    return time.time_ns()//1000000


def label(tid):
    kernel = c.WinDLL("kernel32")
    kernel.OpenThread.restype = c.c_void_p
    handle = kernel.OpenThread(0x0800, False, tid)
    if not handle:
        return "other"
    ptr = c.c_wchar_p()
    try:
        if kernel.GetThreadDescription(c.c_void_p(handle), c.byref(ptr)) >= 0 and ptr.value is not None:
            name = ptr.value or ""
            kernel.LocalFree(ptr)
            for token in ("DedicatedWorker", "WorkerThread", "CrRendererMain", "Compositor", "ThreadPool"):
                if token in name:
                    return token
    finally:
        kernel.CloseHandle(c.c_void_p(handle))
    return "other"


def topology():
    kernel = c.WinDLL("kernel32")
    size = c.c_ulong()
    kernel.GetLogicalProcessorInformationEx(0, None, c.byref(size))
    buf = c.create_string_buffer(size.value)
    if c.sizeof(c.c_void_p)!=8 or not kernel.GetLogicalProcessorInformationEx(0,buf,c.byref(size)):
        raise OSError("Requires 64-bit Windows and processor topology")
    offset = 0
    groups = []
    while offset < size.value:
        relation, length = struct.unpack_from("<II", buf, offset)
        if relation or length<48 or struct.unpack_from("<H",buf,offset+40)[0]:
            raise ValueError("Expected one processor group")
        mask = struct.unpack_from("<Q",buf,offset+32)[0]
        groups.append([i for i in range(64) if mask>>i & 1])
        offset += length
    return groups


class Hardware(SchedulerCapture):
    def begin(self, page):
        (self.folder/"topology.json").write_text(json.dumps(topology()))
        session = page.context.browser.new_browser_cdp_session()
        info = session.send("SystemInfo.getProcessInfo")["processInfo"]
        session.detach()
        pid = lambda kind: next(x["id"] for x in info if x["type"].lower()==kind)
        self.root = psutil.Process(pid("browser"))
        gpu = pid("gpu")
        renderers = [psutil.Process(i["id"]) for i in info if i["type"].lower()=="renderer"]
        self.renderer = max(renderers,key=lambda p:p.memory_info().rss)
        self.gpu = gpu
        self.stop = threading.Event()
        self.engine = subprocess.Popen(["pwsh","-NoProfile","-File",str(Path(__file__).with_suffix(".ps1")),
                                        str(gpu),str(self.folder.resolve())],
                                       creationflags=subprocess.CREATE_NO_WINDOW)
        self.task = threading.Thread(target=self.sample,daemon=True)
        self.task.start()

    def sample(self):
        nv.nvmlInit()
        dev = nv.nvmlDeviceGetHandleByIndex(0)
        psutil.cpu_percent(percpu=True)
        cpu, threads, names = {}, {}, {}
        start = time.monotonic()
        with (self.folder/"host.jsonl").open("x") as out:
            while self.root.is_running():
                new = {}
                private = 0
                for proc in [self.root,*self.root.children(recursive=True)]:
                    try:
                        times = proc.cpu_times()
                        private += proc.memory_info().private
                        new[proc.pid] = times.user+times.system
                    except psutil.Error:
                        continue
                try:
                    active = {t.id:t.user_time+t.system_time for t in self.renderer.threads()}
                except psutil.Error:
                    break
                end = time.monotonic()
                dt = end-start
                rates = {i:100*(v-cpu[i])/dt for i,v in new.items() if i in cpu}
                busy = sorted(((100*(v-threads[i])/dt,i) for i,v in active.items() if i in threads),reverse=True)
                cores = psutil.cpu_percent(percpu=True)
                if busy and dt>.3 and self.gpu in rates and self.renderer.pid in rates:
                    for _,i in busy[:4]:
                        if i not in names:
                            names[i]=label(i)
                    ram = psutil.virtual_memory()
                    util = nv.nvmlDeviceGetUtilizationRates(dev)
                    mem = nv.nvmlDeviceGetMemoryInfo(dev)
                    record=dict(at=now(),seconds=dt,cores=cores,edge=sum(rates.values()),
                                renderer=rates[self.renderer.pid],gpuHost=rates[self.gpu],
                                hot=[[names[i],i,v] for v,i in busy[:4]], private=private,
                                ram=ram.total,available=ram.available,systemRamPct=ram.percent,
                                gpu=util.gpu,memBusy=util.memory,vramUsed=mem.used,vramTotal=mem.total,
                                mhz=nv.nvmlDeviceGetClockInfo(dev,nv.NVML_CLOCK_GRAPHICS),
                                watts=nv.nvmlDeviceGetPowerUsage(dev)/1000,
                                temperature=nv.nvmlDeviceGetTemperature(dev,nv.NVML_TEMPERATURE_GPU))
                    print(json.dumps(record),file=out,flush=True)
                cpu,threads,start = new,active,end
                if self.stop.wait(max(.1,1-(time.monotonic()-end))):
                    break
        nv.nvmlShutdown()

    def mark(self,n):
        super().mark(n)
        with (self.folder/"marks.jsonl").open("a") as out:
            print(json.dumps([n,now()]),file=out)

    def close(self):
        if hasattr(self,"stop"):
            self.stop.set()
            self.task.join(3)
            if self.engine.poll() is None:
                self.engine.terminate()
