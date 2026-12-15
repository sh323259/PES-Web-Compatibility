"""Build the public ZIP from an explicit list of source files."""
import hashlib
from pathlib import Path
from zipfile import ZipFile, ZIP_DEFLATED

root = Path(__file__).resolve().parents[1]
out = root / "build" / "release61031"
out.mkdir(parents=True, exist_ok=True)
zip_path = out / "PES-Web-Launcher.zip"
with ZipFile(zip_path, "w", compression=ZIP_DEFLATED) as archive:
    for directory, names in (
        ("alpha", "Start.bat setup.py launch.py README_KO.md KNOWN_ISSUES.md"),
        ("runtime", "integration.patch apply_graphics.py install_compiler.py simple-hlsl.ts "
                    "memory-textures.ts surface-filter.ts wasm-hlsl.ts BottleShip-LICENSE.txt"),
        ("probes", "boot50.py folder50.py install54.py install55.py install58.py startup59.py "
                   "lookup54.js free_cursor.js"),
        ("", "CHANGELOG.md"),
    ):
        for name in names.split():
            payload = (root / directory / name).read_bytes()
            if name.endswith(".bat"):
                payload = payload.replace(b"\r\n", b"\n").replace(b"\n", b"\r\n")
            archive.writestr(name if not directory or directory == "alpha" else directory+"/"+name, payload)
            if name.endswith(".md"):
                (out/name).write_bytes(payload)
with ZipFile(zip_path) as archive:
    assert archive.testzip() is None
files = [zip_path, out/"README_KO.md", out/"KNOWN_ISSUES.md", out/"CHANGELOG.md"]
(out/"SHA256SUMS.txt").write_text("".join(
    f"{hashlib.sha256(p.read_bytes()).hexdigest()}  {p.name}\n" for p in files), encoding="ascii", newline="\n")
