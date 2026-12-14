"""Read-only, in-process ZIP64 address space for the BottleShip range reader."""
import bisect
import io
import json
import os
from pathlib import Path
import stat
import zipfile
import zlib


def entries(root):
    with os.scandir(root) as it:
        for item in sorted(it, key=lambda i: i.name.casefold()):
            info = item.stat(follow_symlinks=False)
            if item.is_symlink() or getattr(info, "st_file_attributes", 0) & stat.FILE_ATTRIBUTE_REPARSE_POINT:
                raise ValueError("Links and reparse points are not supported")
            if item.is_dir(follow_symlinks=False):
                yield from entries(item.path)
            elif stat.S_ISREG(info.st_mode):
                yield Path(item.path), os.stat(item.path, follow_symlinks=False)
            else:
                raise ValueError("Not a regular file")


class FolderView(io.BytesIO):
    """Only the central directory is written to BytesIO. File data stays on disk."""
    def __init__(self, root, exe, ram=512, *, registry=None, vram_mib=None):
        super().__init__()
        self.root = Path(root).resolve(strict=True)
        self.offsets, self.parts = [], []
        self.base = 0
        self.read_bytes = self.requests = 0
        names = set()
        manifest = dict(formatVersion=2, name="Local probe", gameId="app:local.probe.phase50",
                        entrypoint="rom/"+exe, rom="rom", registry="registry.json",
                        emulator=dict(osVersion=dict(major=5, minor=1, build=2600, platformId=2),
                                      screenResolution=dict(width=640, height=480, bpp=32),
                                      memory=dict(ram=ram*1024**2)))
        if vram_mib is not None:
            if type(vram_mib) is not int or not 16 <= vram_mib <= 512:
                raise ValueError("Expected 16 to 512 MiB of virtual video memory")
            budget = vram_mib * 1024**2
            manifest["emulator"]["memory"]["vram"] = budget
            manifest["emulator"]["ddrawCaps"] = {"dwVidMemTotal": budget, "dwVidMemFree": budget}
        with zipfile.ZipFile(self, "w", allowZip64=True) as archive:
            def add(name, data, size, info=None):
                item = zipfile.ZipInfo(name)
                item.header_offset = self.base
                item.compress_size = item.file_size = size
                # Range-only view, never exported. BottleShip does not check stored CRCs.
                item.CRC = zlib.crc32(data) if info is None else 0
                header = item.FileHeader()
                self.append(header, len(header))
                if size:
                    self.append(data if info is None else (data, info), size)
                archive.filelist.append(item)
                archive.NameToInfo[name] = item
                archive.start_dir = self.base

            for key, value in [('manifest', manifest), ('registry', registry if registry is not None else dict(root="HKLM", path="Software", values=[]))]:
                data = json.dumps(value).encode()
                add(key+'.json', data, len(data))
            for path, info in entries(self.root):
                name = path.relative_to(self.root).as_posix()
                if name.casefold() in names or '\\' in name or ':' in name:
                    raise ValueError("Ambiguous filename")
                names.add(name.casefold())
                add("rom/"+name, path, info.st_size, info)
            self.count = len(names)
        if exe.casefold() not in names:
            raise ValueError("Missing entrypoint")
        self.append(self.getvalue(), len(self.getbuffer()))
        self.size = self.base

    def tell(self):
        return self.base + super().tell()

    def seek(self, offset, whence=0):
        return self.base + super().seek(offset-self.base if not whence else offset, whence)

    def append(self, part, size):
        self.offsets.append(self.base)
        self.parts.append(part)
        self.base += size

    def span(self, start, end):
        if not 0 <= start < end <= self.size or end-start > 32*1024**2:
            raise ValueError("Invalid range")
        i = bisect.bisect_right(self.offsets, start)-1
        out = bytearray()
        while start < end:
            part = self.parts[i]
            offset = start-self.offsets[i]
            n = min(end, self.offsets[i+1] if i+1 < len(self.parts) else self.size)-start
            if isinstance(part, bytes):
                out.extend(part[offset:offset+n])
            else:
                path, old = part
                if not path.resolve(strict=True).is_relative_to(self.root):
                    raise ValueError("Path escaped root")
                with path.open("rb") as f:
                    now = os.fstat(f.fileno())
                    if not os.path.samestat(now, old) or (now.st_size, now.st_mtime_ns) != (old.st_size, old.st_mtime_ns):
                        raise ValueError("Source changed")
                    f.seek(offset)
                    chunk = f.read(n)
                    if len(chunk) != n:
                        raise IOError("Short read")
                    out.extend(chunk)
            i += 1
            start += n
        self.requests += 1
        self.read_bytes += len(out)
        return bytes(out)
