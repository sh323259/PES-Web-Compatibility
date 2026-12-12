"""Create only synthetic, stored WGB fixtures. Never read an installation."""
import argparse
import ctypes
import json
import os
from pathlib import Path
import struct
import time
import zipfile
import zlib

KIB = 1024
CROSS = 512*KIB - 2
BANKS = 41
TILES = 99574
TOTAL = BANKS + TILES + 5
MARK = b"\x12\x34\x56\x78"


def sparse(fp):
    if os.name == "nt":
        import msvcrt
        from ctypes import wintypes
        kernel = ctypes.WinDLL("kernel32", use_last_error=True)
        returned = wintypes.DWORD()
        handle = wintypes.HANDLE(msvcrt.get_osfhandle(fp.fileno()))
        if not kernel.DeviceIoControl(handle, 0x900C4, None, 0, None, 0, ctypes.byref(returned), None):
            raise ctypes.WinError(ctypes.get_last_error())


def allocated(path):
    if os.name != "nt":
        return path.stat().st_blocks*512
    high = ctypes.c_uint32()
    size = ctypes.WinDLL("kernel32", use_last_error=True).GetCompressedFileSizeW
    size.restype = ctypes.c_uint32
    low = size(str(path.resolve()), ctypes.byref(high))
    return high.value*2**32 + low


def word(n):
    return struct.pack("<I", n)


def zero_crc(crc, count):
    block = bytes(1024*KIB)
    while count:
        take = min(len(block), count)
        crc = zlib.crc32(block[:take], crc)
        count -= take
    return crc


def prefix_crc(size):
    if size < CROSS + 8:
        raise ValueError("Bank too short for both sentinels")
    crc = zero_crc(zlib.crc32(word(0x41420000)), CROSS - 4)
    return zero_crc(zlib.crc32(MARK, crc), size - CROSS - 8)


def bank(fp, index, size):
    start = fp.tell()
    fp.write(word(0x41420000))
    fp.seek(start + CROSS)
    fp.write(MARK)
    fp.seek(start + size - 4)
    fp.write(word(0x51520000 + index))


def add_bank(archive, index, size, common_crc):
    # ZIP_STORED has no compression stream. Reserve the zero regions by
    # seeking; let ZipFile emit the ZIP64 central directory and offsets.
    info = zipfile.ZipInfo(f"rom/bank{index:02}.bin")
    info.header_offset = archive.fp.tell()
    info.compress_size = info.file_size = size
    info.external_attr = 0o600 << 16
    info.CRC = zlib.crc32(word(0x51520000 + index), common_crc)
    archive.fp.write(info.FileHeader())
    bank(archive.fp, index, size)
    archive.start_dir = archive.fp.tell()
    archive.filelist.append(info)
    archive.NameToInfo[info.filename] = info


def memory_config(mib):
    if type(mib) is not int or mib not in (768, 1024, 1536):
        raise ValueError("Unsupported synthetic RAM profile")
    return {"ram": mib * 1024 * 1024}


def make(root, exe, large, *, ram_mib=None):
    size = (1024 if large else 1)*1024*KIB
    name = "large" if large else "small"
    root.mkdir(exist_ok=True, parents=True)
    loose = root / name
    path = root / (name + ".wgb")
    if any(f.exists() for f in (loose, path, root/(name+".json"))):
        raise FileExistsError(f"{name} already exists. Reuse the fixture or choose an empty output directory.")
    loose.mkdir()
    manifest = {"formatVersion": 2, "gameId": "app:local.compat.storage."+name,
                "name": "storage-"+name, "entrypoint": "rom/storage.exe", "rom": "rom",
                "registry": "registry.json", "emulator": {"screenResolution": {
                    "width": 640, "height": 480, "bpp": 32}}}
    if ram_mib is not None:
        manifest["emulator"]["memory"] = memory_config(ram_mib)
    start = time.perf_counter()
    # Prefix and cross-boundary sentinel are identical in all banks. The
    # bank-specific ID lives at EOF so only one long zero CRC is needed.
    crc = prefix_crc(size)
    with path.open("x+b") as fp:
        sparse(fp)
        with zipfile.ZipFile(fp, "w", allowZip64=True) as archive:
            archive.writestr("manifest.json", json.dumps(manifest))
            archive.writestr("registry.json", '{"root":"HKLM","path":"Software","values":[]}')
            for index in range(BANKS):
                add_bank(archive, index, size, crc)
            archive.writestr("rom/storage.exe", exe)
            archive.writestr("rom/state.dat", word(0x11223344)+b"old-tail")
            archive.writestr("rom/자료/한글.txt", "테스트")
            for i in range(TILES):
                entry = f"tiles/{i//1000:03}/{i:05}.dat"
                archive.writestr("rom/"+entry, word(0x60000000+i))
                if i < 256:
                    (loose / f"{i:05}.dat").write_bytes(word(0x60000000+i))
    with (loose/"bank40.bin").open("xb") as fp:
        sparse(fp)
        bank(fp, 40, size)
    with zipfile.ZipFile(path) as archive:
        assert len(archive.infolist()) == TOTAL
        assert archive.read("rom/tiles/099/99573.dat") == word(0x60000000+99573)
        with archive.open("rom/bank40.bin") as f:
            assert f.read(4) == word(0x41420000)
            f.seek(CROSS)
            assert f.read(4) == MARK
        if not large:
            assert archive.testzip() is None
    result = dict(entries=TOTAL, bankBytes=size, bytes=path.stat().st_size,
                  allocatedBytes=allocated(path), generationAndCheckSeconds=round(time.perf_counter()-start,3))
    print(name, result)
    (root/(name+".json")).write_text(json.dumps(result, indent=2), encoding="utf-8")


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--large", action="store_true")
    parser.add_argument("--root", type=Path, default=Path("build/io43"))
    args = parser.parse_args()
    make(args.root, Path("build/storage.exe").read_bytes(), args.large)
