"""Install the local graphics, storage, JIT and Win32 changes in a BottleShip v0.8.0 development checkout."""
import argparse
from pathlib import Path
import subprocess


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("checkout", type=Path)
    root = parser.parse_args().checkout.resolve(strict=True)
    here = Path(__file__).resolve().parent
    if not (root / ".git").exists():
        parser.error("Pass the root of the BottleShip checkout.")
    git = ["git", "-C", str(root)]
    revision = subprocess.check_output([*git, "rev-parse", "HEAD"], text=True).strip()
    if revision != "9da2590a0b38e8341c1d6e77ebc8227a4bee4eee":
        parser.error("Expected BottleShip v0.8.0.")
    target = root / "src/worker/modules/d3dx9"
    apply = [*git, "apply"]
    patch = str(here / "integration.patch")
    subprocess.run([*apply, "--check", patch], check=True)
    # Never overwrite a locally edited module.
    created = []
    try:
        for name in ("memory-textures.ts", "surface-filter.ts", "simple-hlsl.ts", "wasm-hlsl.ts"):
            dest = target / name
            with dest.open("xb") as fp:
                created.append(dest)
                fp.write((here / name).read_bytes())
        subprocess.run([*apply, patch], check=True)
    except Exception:
        for dest in created:
            dest.unlink()
        raise
    print("Installed the graphics, storage, JIT and Win32 changes. Restart the development server.")


if __name__ == "__main__":
    main()
