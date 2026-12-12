"""Check the locally built PE examples before running the Windows reference."""
import json
import sys
import subprocess
from pathlib import Path
import pefile

threads = "--threads" in sys.argv
root = Path("build/thread4101" if threads else "build/tls410")
results = {}
cases = [("thread",1234567), ("sync",15), ("noimport",34567), ("empty",1234567), ("emptybare",34567)] if threads else [("control",367), ("callbacks",1234567)]
for name, expected in cases:
    rom = root / name / "rom"
    for image in (["start.exe"] if name=="sync" else ["start.exe","tls410.dll"]):
        with pefile.PE(str(rom / image)) as pe:
            directory = pe.OPTIONAL_HEADER.DATA_DIRECTORY[9]
            if image == "tls410.dll":
                imported = hasattr(pe,"DIRECTORY_ENTRY_IMPORT")
                if imported != (name not in ("noimport","emptybare")):
                    raise ValueError("Unexpected DLL imports")
                if name != "control":
                    tls = pe.DIRECTORY_ENTRY_TLS.struct
                    size = tls.EndAddressOfRawData - tls.StartAddressOfRawData
                    if size != (0 if name in ("empty","emptybare") else 4):
                        raise ValueError("Unexpected DLL TLS template size")
            if name in ("control","sync"):
                if directory.VirtualAddress:
                    raise ValueError("Unexpected TLS directory")
                continue
            table = pe.DIRECTORY_ENTRY_TLS.struct.AddressOfCallBacks - pe.OPTIONAL_HEADER.ImageBase
            count = 1 if name=="thread" else 2
            addresses = [pe.get_dword_at_rva(table + i * 4) for i in range(count)]
            if len(set(addresses)) != count or not all(addresses) or pe.get_dword_at_rva(table + count * 4) != 0:
                raise ValueError("Invalid callback array")
            for va in addresses:
                section = pe.get_section_by_rva(va - pe.OPTIONAL_HEADER.ImageBase)
                if not section or not section.IMAGE_SCN_MEM_EXECUTE:
                    raise ValueError("Expected executable callback")
    codes = [subprocess.run([str(rom / "start.exe")], timeout=12).returncode for _ in range(2)]
    print(name, codes)
    if codes != [expected, expected]:
        raise RuntimeError("Unexpected native sequence")
    results[name] = codes
(root / "native.json").write_text(json.dumps(results), encoding="utf-8")
