"""Foreground guest controls for local match observations. No images saved."""
import time

ALLOWED = set("abcdefghijklmnopqrstuvwxyz") | {
    "Enter", "Escape", "Space", "ArrowUp", "ArrowDown", "ArrowLeft", "ArrowRight",
    "Backspace", "Shift", "Control", "Tab",
}


class MatchObserver:
    def __init__(self, folder, preview=None):
        self.folder = folder
        self.preview = preview
        self.inputs = []

    def __call__(self, page, image, sample, elapsed_ms):
        if (self.folder / "stop").exists():
            return True
        if self.preview:
            self.preview(image, sample)
        queue = self.folder / "keys"
        if not queue.exists():
            return False
        commands = queue.read_text(encoding="ascii").split()
        if not commands:
            return False
        queue.write_text("", encoding="ascii")
        start = time.monotonic()
        for command in commands:
            chord, _, duration = command.partition(":")
            ms = int(duration or 175)
            keys = [] if chord == "wait" else chord.split("+")
            if not 1 <= ms <= 10000 or any(k not in ALLOWED for k in keys):
                raise ValueError("Invalid guest input")
            pressed = []
            try:
                for key in keys:
                    page.keyboard.down(key)
                    pressed.append(key)
                self.inputs.append(dict(sample=sample, ms=elapsed_ms+round((time.monotonic()-start)*1000),
                                        keys=keys, holdMs=ms))
                page.wait_for_timeout(ms)
            finally:
                for key in reversed(pressed):
                    page.keyboard.up(key)
            page.wait_for_timeout(350)
        return False
