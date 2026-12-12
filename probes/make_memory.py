"""Create isolated Phase 4.5 fixtures from the synthetic storage probe."""
from pathlib import Path

from make_storage import make


def main():
    storage = Path("build/storage.exe").read_bytes()
    for mib in (1536, 1024, 768):
        root = Path("build/io45") / str(mib)
        make(root, storage, True, ram_mib=mib)


if __name__ == "__main__":
    main()
