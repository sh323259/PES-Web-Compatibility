# SPDX-License-Identifier: MIT
"""Install a verified, optional shader compiler into a local experimental checkout."""
import argparse
import hashlib
from pathlib import Path

DIGEST = "a5da50c7dec9d4468aac7b7aaf058544dfd945af2cdd2d9dc2a9f5e641041bf2"


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("checkout", type=Path)
    parser.add_argument("wasm", type=Path)
    args = parser.parse_args()
    target = args.checkout / "src/worker/modules/d3dx9"
    if not (target / "wasm-hlsl.ts").is_file():
        parser.error("Apply the graphics patch first.")
    payload = args.wasm.read_bytes()
    if hashlib.sha256(payload).hexdigest() != DIGEST:
        parser.error("Expected vkd3d-shader.wasm from release 0182fc9c.")
    with (target / "vkd3d-shader.wasm").open("xb") as dest:
        dest.write(payload)


if __name__ == "__main__":
    main()
