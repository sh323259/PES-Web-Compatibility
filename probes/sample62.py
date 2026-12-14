"""Sample the emulator worker only. Discard raw CDP profiles in memory."""
from collections import Counter
import json
from urllib.parse import urlsplit


def classify(profile):
    leaf = Counter(profile["samples"])
    counts = Counter()
    js = Counter()
    for node in profile["nodes"]:
        f = node["callFrame"]
        name = f["functionName"]
        url = f["url"]
        hits = leaf[node["id"]]
        if url.startswith("wasm:") or urlsplit(url).path.endswith(".wasm") or name.startswith("wasm-function"):
            key = "wasm"
        elif name in ("(idle)", "(program)", "(garbage collector)"):
            key = name[1:-1]
        elif "/src/worker/" in url:
            path = url.split("/src/worker/")[-1].split("?")[0]
            key = "workerJS"
            js[path] += hits
        elif "v86" in url:
            key = "v86JS"
        else:
            key = "other"
        counts[key] += hits
    if sum(counts.values()) != len(profile["samples"]):
        raise ValueError("Unaccounted samples")
    return dict(ms=(profile["endTime"]-profile["startTime"])/1000,
                hits=dict(counts), topModules=js.most_common(12))


class Sampler:
    def __init__(self, page, folder):
        self.folder = folder
        self.cdp = page.context.browser.new_browser_cdp_session()
        targets = self.cdp.send("Target.getTargets")["targetInfos"]
        target, = [t for t in targets if t["type"] == "worker" and "/src/worker/emulator.worker.ts" in t["url"]]
        self.sid = self.cdp.send("Target.attachToTarget", dict(
            targetId=target["targetId"], flatten=False))["sessionId"]
        self.cdp.on("Target.receivedMessageFromTarget", self.receive)
        self.responses = {}
        self.seq = 0
        self.start = None
        self.command(page, "enable")
        self.command(page, "setSamplingInterval", interval=1000)

    def receive(self, event):
        if event["sessionId"] == self.sid:
            message = json.loads(event["message"])
            if "id" in message:
                self.responses[message["id"]] = message

    def command(self, page, method, **params):
        self.seq += 1
        msg = dict(id=self.seq, method="Profiler."+method, params=params)
        self.cdp.send("Target.sendMessageToTarget", dict(sessionId=self.sid, message=json.dumps(msg)))
        for _ in range(200):
            page.wait_for_timeout(25)
            if self.seq in self.responses:
                return self.responses.pop(self.seq)["result"]
        raise TimeoutError("Profiler did not respond")

    classify = staticmethod(classify)

    def mark(self, page, sample):
        flag = self.folder / "profile"
        if self.start is None and flag.exists():
            self.end = sample + int(flag.read_text(encoding="ascii"))
            flag.unlink()
            self.command(page, "start")
            self.start = sample
        elif self.start is not None and sample >= self.end:
            result = self.classify(self.command(page, "stop")["profile"])
            result.update(start=self.start, end=sample)
            with (self.folder / "cpu.jsonl").open("a", encoding="utf8") as out:
                print(json.dumps(result), file=out)
            self.start = None
