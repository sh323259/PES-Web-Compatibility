"""Check the two locally built PE pairs before running the Windows reference."""
import json
import subprocess
from pathlib import Path
import pefile

root = Path("build/tls410")
results = {}
for name, expected in [("control", 367), ("callbacks", 1234567)]:
    rom = root / name / "rom"
    for image in ("start.exe", "tls410.dll"):
        with pefile.PE(str(rom / image)) as pe:
            directory = pe.OPTIONAL_HEADER.DATA_DIRECTORY[9]
            if name == "control":
                if directory.VirtualAddress:
                    raise ValueError("Unexpected TLS directory")
                continue
            table = pe.DIRECTORY_ENTRY_TLS.struct.AddressOfCallBacks - pe.OPTIONAL_HEADER.ImageBase
            first, second, end = [pe.get_dword_at_rva(table + i * 4) for i in range(3)]
            if not first or not second or first == second or end != 0:
                raise ValueError("Invalid callback array")
            for va in (first, second):
                section = pe.get_section_by_rva(va - pe.OPTIONAL_HEADER.ImageBase)
                if not section or not section.IMAGE_SCN_MEM_EXECUTE:
                    raise ValueError("Expected executable callback")
    codes = [subprocess.run([str(rom / "start.exe")], timeout=5).returncode for _ in range(2)]
    print(name, codes)
    if codes != [expected, expected]:
        raise RuntimeError("Unexpected native sequence")
    results[name] = codes
(root / "native.json").write_text(json.dumps(results), encoding="utf-8")
