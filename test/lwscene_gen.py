import argparse
import json
from pathlib import Path

from lw_asset_utils.merge_scene import merge_scene
from lw_asset_utils.usdinfo import collect_root_children_world_xform


def main() -> None:
    parser = argparse.ArgumentParser(description="Generate merged scene from LwScene USD")
    parser.add_argument("--input_scene_usd", type=str, required=True, help="Path to input LwScene usd")
    parser.add_argument("--output_path", type=str, required=True, help="Path to output directory")
    args = parser.parse_args()

    usd_path = Path(args.input_scene_usd)
    output_dir = Path(args.output_path)
    if not usd_path.is_file():
        raise SystemExit(f"USD file not found: {usd_path}")
    output_dir.mkdir(parents=True, exist_ok=True)

    # 1) Export scene node transforms to result.json
    data = collect_root_children_world_xform(usd_path)
    result_json = output_dir / "result.json"
    result_json.write_text(json.dumps(data, ensure_ascii=False, indent=2), encoding="utf-8")
    print(f"[Done] Exported transforms: {result_json}")


    # 2) Merge scene template + result.json + converted assets.
    assets_dir = output_dir / "Assets"
    merged_scene = output_dir / "scene.xml"
    merge_scene(
        result_json=result_json,
        assets_dir=assets_dir,
        output_xml=merged_scene,
    )
    print(f"[Done] Merged scene: {merged_scene}")


if __name__ == "__main__":
    main()
