"""Read-only PE compatibility survey. Run from the project root with Python."""
import argparse
from collections import Counter, defaultdict
import json
from pathlib import Path
import subprocess


def export_status(ref, candidates):
    if len(candidates) > 1:
        return "ambiguous"
    if not candidates:
        return "external"
    return candidates[0].get(ref.get("name", ref.get("ordinal")), "absent")


def describe(path):
    import pefile
    with pefile.PE(str(path), fast_load=True) as pe:
        pe.parse_data_directories(directories=[0])
        if pe.OPTIONAL_HEADER.DATA_DIRECTORY[0].VirtualAddress and not hasattr(pe, "DIRECTORY_ENTRY_EXPORT"):
            raise ValueError("Unreadable export table")
        exports = {}
        if hasattr(pe, "DIRECTORY_ENTRY_EXPORT"):
            for item in pe.DIRECTORY_ENTRY_EXPORT.symbols:
                status = "forwarded" if item.forwarder else "listed"
                exports[item.ordinal] = status
                if item.name:
                    exports[item.name.decode("ascii")] = status
        return exports, {key: bool(pe.OPTIONAL_HEADER.DATA_DIRECTORY[num].VirtualAddress)
                         for key, num in [("tls", 9), ("clr", 14)]}


def split_refs(refs, libraries):
    external, local = [], defaultdict(Counter)
    for ref in refs:
        dll = ref["dll"].lower()
        status = export_status(ref, libraries.get(dll, []))
        if status == "external":
            external.append(ref)
        else:
            local[dll, ref["delayLoad"]][status] += 1
    return external, [dict(dll=dll, delayLoad=delay, counts=dict(counts))
                      for (dll, delay), counts in sorted(local.items())]


def census(refs, checkout):
    script = Path(__file__).with_name("coverage.mjs").resolve()
    run = subprocess.run(["bun", str(script)], cwd=checkout,
                         input=json.dumps(refs).encode("ascii"), stdout=subprocess.PIPE, check=True)
    return json.loads(run.stdout)


def survey(root, entry, checkout):
    from inspect_installation import inspect_installation
    from compare_imports import imports
    inv = inspect_installation(root)
    metadata = inv["binary_metadata"]
    if inv["warnings"] or len(metadata) != inv["binary_candidates"]:
        raise ValueError("Incomplete inventory")
    libraries = defaultdict(list)
    groups = {"main": [], "libraries": [], "utilities": []}
    binaries = []
    for item in metadata:
        path = (root / item["relative_path"]).resolve(strict=True)
        if not path.is_relative_to(root) or "inspection_error" in item:
            raise ValueError("Unsafe or unreadable PE candidate")
        exports, flags = describe(path)
        unreadable = []
        refs = imports(path, unreadable=unreadable)
        if path == entry and unreadable:
            raise ValueError("Unreadable entry import table")
        if path == entry:
            group = "main"
        elif path.suffix.lower() == ".exe":
            group = "utilities"
        else:
            group = "libraries"
            libraries[path.name.lower()].append(exports)
        groups[group].extend(refs)
        binaries.append(dict(file=item["relative_path"], group=group, arch=item["architecture"],
                             bytes=item["bytes"], imports=len(refs), unreadable=unreadable, **flags))
    if not groups["main"]:
        raise ValueError("Entry missing or has no readable imports")
    result = dict(partial=any(b["unreadable"] for b in binaries), files=inv["files"], bytes=inv["total_bytes"], img=inv["extension_summary"].get(".img"),
                  binaries=binaries, groups={})
    for key, refs in groups.items():
        external, local = split_refs(refs, libraries)
        # Main always includes every import. Local matches are only possible alternatives.
        checked = refs if key == "main" else external
        result["groups"][key] = dict(imports=len(refs), localCandidates=local,
            dlls=dict(sorted(Counter(r["dll"] for r in refs).items())),
            coverage=census(checked, checkout) if checked else None)
    return result


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    for arg in ("directory", "entry", "bottleship", "output"):
        parser.add_argument(arg, type=Path)
    args = parser.parse_args()
    root = args.directory.resolve(strict=True)
    output = args.output.resolve()
    checkout = args.bottleship.resolve(strict=True)
    if output.is_relative_to(root) or checkout.is_relative_to(root) or output.exists():
        parser.error("Use a trusted external checkout and a new external output path")
    report = survey(root, (root / args.entry).resolve(strict=True), checkout)
    with output.open("x", encoding="utf-8") as stream:
        json.dump(report, stream, indent=2, ensure_ascii=False)


if __name__ == "__main__":
    main()
