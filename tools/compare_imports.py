"""Compare one local PE import table with an installed BottleShip source tree."""
import argparse
import json
from pathlib import Path
import subprocess

import pefile


def imports(path, *, unreadable=None):
    rows = []
    with pefile.PE(str(path), fast_load=True) as pe:
        pe.parse_data_directories(directories=[1, 13])
        for number, field in [(1, "DIRECTORY_ENTRY_IMPORT"), (13, "DIRECTORY_ENTRY_DELAY_IMPORT")]:
            descriptors = getattr(pe, field, [])
            if pe.OPTIONAL_HEADER.DATA_DIRECTORY[number].VirtualAddress and not descriptors:
                if unreadable is None:
                    raise ValueError("Unreadable import table")
                unreadable.append("delayed" if number == 13 else "normal")
                continue
            for dll in descriptors:
                for symbol in dll.imports:
                    ref = {"dll": dll.dll.decode("ascii").lower(), "delayLoad": number == 13}
                    if symbol.name:
                        ref["name"] = symbol.name.decode("ascii")
                    else:
                        ref["ordinal"] = symbol.ordinal
                    rows.append(ref)
    return rows


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("binary", type=Path)
    parser.add_argument("bottleship", type=Path, help="trusted local BottleShip v0.8.0 checkout")
    args = parser.parse_args()
    script = Path(__file__).with_name("coverage.mjs").resolve()
    refs = imports(args.binary)
    if not refs:
        parser.error("No readable imports")
    subprocess.run(["bun", str(script)], cwd=args.bottleship,
                   input=json.dumps(refs).encode("ascii"), check=True)


if __name__ == "__main__":
    main()
