"""Read-only, dependency-free inventory of a user-specified Windows application.

Reports metadata, not executable contents. Never launches inspected programs.
"""
from __future__ import annotations

import argparse
import hashlib
import json
import os
import stat
import struct
import sys
from collections import defaultdict
from pathlib import Path


PE_EXTENSIONS = {".exe", ".dll", ".asi"}
ARCHITECTURES = {0x014C: "x86", 0x8664: "x64", 0xAA64: "arm64", 0x01C4: "arm"}
GRAPHICS = {"d3d8.dll", "d3d9.dll", "d3d10.dll", "d3d11.dll", "d3d12.dll", "ddraw.dll", "dxgi.dll", "opengl32.dll", "vulkan-1.dll"}
INPUT = {"dinput.dll", "dinput8.dll", "xinput1_1.dll", "xinput1_2.dll", "xinput1_3.dll", "xinput1_4.dll", "xinput9_1_0.dll"}
AUDIO = {"dsound.dll", "winmm.dll", "openal32.dll", "xaudio2_7.dll", "xaudio2_8.dll", "xaudio2_9.dll", "mss32.dll"}
MOD_DIRS = {"kitserver", "gdb", "afs-root", "mods", "plugins", "sider"}
MAX_FILES = 200_000
MAX_BINARIES = 500


class PEError(ValueError):
    pass


def read_at(stream, at: int, length: int, size: int) -> bytes:
    if at < 0 or length < 0 or at + length > size:
        raise PEError("header or import table outside file")
    stream.seek(at)
    data = stream.read(length)
    if len(data) != length:
        raise PEError("truncated file")
    return data


def inspect_pe(path: Path) -> dict:
    """Parse DOS/COFF/optional headers and normal imports, with bounded reads."""
    size = path.stat().st_size
    with path.open("rb") as stream:
        dos = read_at(stream, 0, 64, size)
        if dos[:2] != b"MZ":
            raise PEError("not an MZ executable")
        pe = struct.unpack_from("<I", dos, 60)[0]
        coff = read_at(stream, pe, 24, size)
        if coff[:4] != b"PE\0\0":
            raise PEError("not a PE executable")
        machine, nsections, timestamp, _, _, opt_size, flags = struct.unpack_from("<HHIIIHH", coff, 4)
        if nsections > 96 or opt_size > 4096:
            raise PEError("unexpected section count or optional-header size")
        optional = read_at(stream, pe + 24, opt_size, size)
        if len(optional) < 64:
            raise PEError("missing optional header")
        magic = struct.unpack_from("<H", optional)[0]
        if magic == 0x10B:
            pe_format, directory_offset, directory_count_offset = "PE32", 96, 92
        elif magic == 0x20B:
            pe_format, directory_offset, directory_count_offset = "PE32+", 112, 108
        else:
            raise PEError(f"unknown optional-header magic 0x{magic:04x}")
        size_of_headers = struct.unpack_from("<I", optional, 60)[0]
        sections = []
        table = read_at(stream, pe + 24 + opt_size, nsections * 40, size)
        for i in range(nsections):
            virtual_size, rva, raw_size, raw_offset = struct.unpack_from("<IIII", table, i * 40 + 8)
            sections.append((rva, virtual_size, raw_offset, raw_size))

        def rva_offset(rva: int, required: int = 1) -> int:
            if rva < size_of_headers and rva + required <= min(size_of_headers, size):
                return rva
            for base, virtual_size, raw, raw_size in sections:
                if base <= rva < base + max(virtual_size, raw_size):
                    delta = rva - base
                    if delta + required <= raw_size and raw + delta + required <= size:
                        return raw + delta
            raise PEError("import RVA not backed by file data")

        imports: set[str] = set()
        import_note = None
        if len(optional) >= directory_offset + 16 and struct.unpack_from("<I", optional, directory_count_offset)[0] >= 2:
            import_rva, import_size = struct.unpack_from("<II", optional, directory_offset + 8)
            if import_rva and import_size:
                try:
                    for i in range(min(import_size // 20, 512)):
                        descriptor = read_at(stream, rva_offset(import_rva + 20 * i, 20), 20, size)
                        if descriptor == b"\0" * 20:
                            break
                        name_rva = struct.unpack_from("<I", descriptor, 12)[0]
                        if not name_rva:
                            continue
                        name_bytes = bytearray()
                        for j in range(260):
                            char = read_at(stream, rva_offset(name_rva + j), 1, size)
                            if char == b"\0":
                                break
                            name_bytes.extend(char)
                        else:
                            raise PEError("import name too long")
                        if name_bytes:
                            imports.add(name_bytes.decode("ascii", errors="replace").lower())
                except PEError as exc:
                    import_note = str(exc)
        result = {
            "format": pe_format,
            "architecture": ARCHITECTURES.get(machine, f"unknown:0x{machine:04x}"),
            "coff_timestamp": timestamp,
            "image_kind": "DLL" if flags & 0x2000 else "EXE/other",
            "imports": sorted(imports),
            "graphics_imports": sorted(imports & GRAPHICS),
            "input_imports": sorted(imports & INPUT),
            "audio_imports": sorted(imports & AUDIO),
        }
        if import_note:
            result["import_warning"] = import_note
        return result


def sha256(path: Path) -> str:
    digest = hashlib.sha256()
    with path.open("rb") as stream:
        for block in iter(lambda: stream.read(1024 * 1024), b""):
            digest.update(block)
    return digest.hexdigest()


def is_link(path: Path) -> bool:
    info = path.lstat()
    return stat.S_ISLNK(info.st_mode) or bool(getattr(info, "st_file_attributes", 0) & 0x400)


def inspect_installation(root: Path, include_hashes: bool = False) -> dict:
    root = root.resolve(strict=True)
    if not root.is_dir():
        raise ValueError("installation path must be a directory")
    extensions = defaultdict(lambda: {"count": 0, "bytes": 0})
    binaries: list[dict] = []
    relevant_dirs: set[str] = set()
    warnings: list[str] = []
    count = total = candidates = 0
    truncated = False

    def warn(message: str) -> None:
        if len(warnings) < 50:
            warnings.append(message)

    for current, dirs, files in os.walk(root, followlinks=False, onerror=lambda exc: warn("unreadable directory")):
        here = Path(current)
        filtered = []
        for dirname in sorted(dirs):
            child = here / dirname
            try:
                if is_link(child):
                    continue
            except OSError:
                warn(f"cannot inspect directory: {child.relative_to(root)}")
                continue
            filtered.append(dirname)
            if dirname.casefold() in MOD_DIRS:
                relevant_dirs.add(child.relative_to(root).as_posix())
        dirs[:] = filtered

        for filename in sorted(files):
            if count >= MAX_FILES:
                truncated = True
                break
            path = here / filename
            rel = path.relative_to(root).as_posix()
            try:
                if is_link(path) or not path.is_file():
                    continue
                size = path.stat().st_size
            except OSError:
                warn(f"cannot inspect file: {rel}")
                continue
            count += 1
            total += size
            ext = path.suffix.lower() or "(no extension)"
            extensions[ext]["count"] += 1
            extensions[ext]["bytes"] += size
            if ext not in PE_EXTENSIONS:
                continue
            candidates += 1
            if len(binaries) >= MAX_BINARIES:
                continue
            entry = {"relative_path": rel, "bytes": size}
            try:
                entry.update(inspect_pe(path))
                if include_hashes:
                    entry["sha256"] = sha256(path)
            except (PEError, OSError) as exc:
                entry["inspection_error"] = str(exc) if isinstance(exc, PEError) else "unreadable binary"
            binaries.append(entry)
        if truncated:
            break
    if truncated:
        warn(f"file inventory limited to {MAX_FILES} entries")
    if candidates > MAX_BINARIES:
        warn(f"PE inspection limited to {MAX_BINARIES} of {candidates} binaries")

    return {
        "schema_version": 1,
        "files": count,
        "total_bytes": total,
        "extension_summary": dict(sorted(extensions.items())),
        "possible_mod_directories": sorted(relevant_dirs),
        "binary_candidates": candidates,
        "binary_metadata": binaries,
        "warnings": warnings,
        "limitations": ["Static PE imports only; delay imports and runtime-loaded DLLs are not enumerated.", "Presence of an import or folder does not establish compatibility, DRM status, or game version.", "No inspected application was executed or modified."],
    }


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("directory", type=Path, help="user-specified application installation directory")
    parser.add_argument("--output", type=Path, help="new JSON report (must be outside the installation directory)")
    parser.add_argument("--hash", action="store_true", help="also calculate SHA-256 of inspected PE files")
    args = parser.parse_args()
    try:
        root = args.directory.resolve(strict=True)
        if args.output:
            output = args.output.resolve()
            if output.is_relative_to(root):
                raise ValueError("report path must be outside the installation directory")
        else:
            output = None
        report = inspect_installation(root, args.hash)
        serialized = json.dumps(report, ensure_ascii=True, indent=2) + "\n"
        if output:
            with output.open("x", encoding="utf-8") as stream:
                stream.write(serialized)
            print(f"Report created: {output}")
        else:
            print(serialized, end="")
        return 0
    except (OSError, ValueError) as exc:
        print(f"Error: {exc}", file=sys.stderr)
        return 1


if __name__ == "__main__":
    raise SystemExit(main())
