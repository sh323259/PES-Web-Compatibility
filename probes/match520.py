"""Interactive local compatibility test. Supply the trusted session adapter separately."""
import json
from pathlib import Path

if __package__:
    from .match511 import MatchObserver
else:
    from match511 import MatchObserver


class MatchSession(MatchObserver):
    """Explicitly arm a pre-match skip with one retry while white persists."""
    def __init__(self, folder, preview=None, on_page=None):
        self.on_page = on_page
        super().__init__(folder, preview)
        self.white_since = None
        self.skips = []
        self.retry_since = None

    def __call__(self, page, image, sample, elapsed_ms):
        if self.on_page:
            self.on_page(page, sample)
        arm = self.folder / "skip-intro"
        armed = arm.exists()
        if armed:
            self.retry_since = None
        if (armed or self.retry_since is not None) and not (self.folder / "stop").exists():
            top = image.crop((0, 0, image.width, image.height // 2))
            if all(lo >= 250 for lo, _ in top.getextrema()):
                if self.white_since is None:
                    self.white_since = elapsed_ms
                if elapsed_ms - self.white_since >= (2000 if armed else 8000):
                    if armed:
                        arm.unlink()
                    self.retry_since = elapsed_ms if armed else None
                    page.keyboard.press("Escape", delay=400)
                    self.skips.append(sample)
                    self.white_since = self.retry_since
            else:
                self.white_since = self.retry_since = None
        else:
            self.white_since = None
        return super().__call__(page, image, sample, elapsed_ms)


def run(root, setup, *, port=5174, seconds=3600, visible=True, preview=None, on_page=None):
    import startup59
    if not 0 < port < 65536 or seconds < 1:
        raise ValueError("Invalid port or duration")
    folder = Path("build") / f"match-{port}"
    folder.mkdir(parents=True, exist_ok=True)
    if any((folder / name).exists() for name in ("stop", "skip-intro")):
        raise ValueError("Clear stale control flags before launch")
    if (folder / "keys").exists() and (folder / "keys").read_text().strip():
        raise ValueError("Clear stale key input before launch")
    startup59.boot50.ORIGIN = f"http://127.0.0.1:{port}"
    observer = MatchSession(folder, preview, on_page)
    report = startup59.observe(Path(root), setup, sample_seconds=seconds,
                               on_sample=observer, trace_interval=5, audio_meter=True,
                               visible=visible, save_path=folder / "saves.json")
    report.update(inputs=observer.inputs, introSkips=observer.skips)
    (folder / "report.json").write_text(json.dumps(report), encoding="utf8")
    return report
