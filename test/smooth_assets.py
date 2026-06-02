import argparse
import os
from pathlib import Path

from utils.smooth_normal import smooth_normals


def iter_assets_dirs(root_dir: Path):
    """Yield all directories named 'Assets' under root_dir."""
    for current_root, dirnames, _ in os.walk(root_dir):
        if "Assets" in dirnames:
            yield Path(current_root) / "Assets"


def iter_asset_folders_with_visuals(assets_dir: Path):
    """Yield asset folders under assets_dir that contain a 'visuals' subfolder."""
    for current_root, dirnames, _ in os.walk(assets_dir):
        if "visuals" in dirnames:
            yield Path(current_root)
            # No need to traverse into visuals itself.
            dirnames.remove("visuals")


def main():
    parser = argparse.ArgumentParser(
        description="Find Assets directories and run smooth_normals for all asset folders."
    )
    parser.add_argument(
        "root_dir",
        type=str,
        help="Root directory to search for Assets folders.",
    )
    args = parser.parse_args()

    root_dir = Path(args.root_dir)
    if not root_dir.is_dir():
        raise FileNotFoundError(f"Root directory not found: {root_dir}")

    found_assets = False
    processed_assets = 0
    for assets_dir in iter_assets_dirs(root_dir):
        found_assets = True
        print(f"[Assets] {assets_dir}")
        for asset_dir in iter_asset_folders_with_visuals(assets_dir):
            processed_assets += 1
            print(f"[Process] {asset_dir}")
            smooth_normals(asset_dir, in_place=True)

    if not found_assets:
        print(f"[Info] No Assets directory found under: {root_dir}")
    else:
        print(f"[Done] Processed asset folders: {processed_assets}")


if __name__ == "__main__":
    main()
