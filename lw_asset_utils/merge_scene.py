#!/usr/bin/env python3
"""
以 scene.xml 为基础，读取 result.json 批量合并资产到场景。

生成方式遵循模板：
- <asset><model name="..." file="..."/></asset>
- <worldbody><body ...><attach model="..." body="root" prefix="..."/></body></worldbody>
"""

from __future__ import annotations

import argparse
import json
import re
import shutil
from pathlib import Path
from typing import Any
from xml.etree import ElementTree as ET


def _fmt_num(value: float) -> str:
    return f"{float(value):.6f}".rstrip("0").rstrip(".") or "0"


def _fmt_vec3(values: list[float]) -> str:
    return " ".join(_fmt_num(v) for v in values[:3])


def _fmt_quat_wxyz(quat: dict[str, float]) -> str:
    return " ".join(_fmt_num(quat[k]) for k in ("w", "x", "y", "z"))


def _safe_name(raw: str) -> str:
    name = re.sub(r"[^A-Za-z0-9_]+", "_", raw.strip())
    if not name:
        name = "asset"
    if name[0].isdigit():
        name = f"asset_{name}"
    return name


def _pick_asset_xml(asset_dir: Path) -> Path | None:
    xml_candidates = sorted(asset_dir.glob("*.xml"))
    if not xml_candidates:
        return None
    preferred = asset_dir / f"{asset_dir.name}.xml"
    if preferred.is_file():
        return preferred
    return xml_candidates[0]


def build_asset_lookup(assets_dir: Path) -> dict[str, Path]:
    lookup: dict[str, Path] = {}
    for child in sorted(assets_dir.iterdir()):
        if not child.is_dir():
            continue
        xml_file = _pick_asset_xml(child)
        if xml_file is None:
            continue
        lookup[child.name] = xml_file
    return lookup


def resolve_asset_file(node_name: str, asset_lookup: dict[str, Path]) -> Path | None:
    if node_name in asset_lookup:
        return asset_lookup[node_name]

    # 处理类似 Window172_01 -> Window172
    m = re.match(r"^(.*)_\d+$", node_name)
    if m:
        base = m.group(1)
        if base in asset_lookup:
            return asset_lookup[base]

    return None


def merge_scene(
    result_json: Path,
    assets_dir: Path,
    output_xml: Path,
) -> None:
    scene_xml = Path(__file__).resolve().parent / "scene.xml"

    if not scene_xml.is_file():
        raise FileNotFoundError(f"scene 文件不存在: {scene_xml}")
    if not result_json.is_file():
        raise FileNotFoundError(f"result 文件不存在: {result_json}")
    if not assets_dir.is_dir():
        raise FileNotFoundError(f"assets 目录不存在: {assets_dir}")

    payload: dict[str, Any] = json.loads(result_json.read_text(encoding="utf-8"))
    nodes: list[dict[str, Any]] = payload.get("nodes", [])

    output_xml.parent.mkdir(parents=True, exist_ok=True)
    shutil.copyfile(scene_xml, output_xml)

    tree = ET.parse(output_xml)
    root = tree.getroot()

    asset_elem = root.find("asset")
    if asset_elem is None:
        asset_elem = ET.SubElement(root, "asset")

    worldbody_elem = root.find("worldbody")
    if worldbody_elem is None:
        worldbody_elem = ET.SubElement(root, "worldbody")

    asset_lookup = build_asset_lookup(assets_dir)
    scene_dir = output_xml.resolve().parent

    added = 0
    skipped = 0
    used_body_names: set[str] = set()

    def skip_node(name: str, reason: str) -> None:
        nonlocal skipped
        skipped += 1
        display_name = name if name else "(无名)"
        print(f"[跳过] {display_name}: {reason}")

    for index, node in enumerate(nodes, start=1):
        node_name = str(node.get("name", "")).strip()
        model_name = str(node.get("model_name", "")).strip()
        
        if not node_name or not model_name:
            skip_node("", "节点名或模型名为空")
            continue

        asset_xml = resolve_asset_file(model_name, asset_lookup)
        if asset_xml is None:
            skip_node(node_name, "未找到对应资产 XML")
            continue

        trans = node.get("translation_world")
        quat = node.get("rotation_world_quat_wxyz")
        if not isinstance(trans, list) or len(trans) < 3:
            skip_node(node_name, "translation_world 缺失或格式无效")
            continue
        if not isinstance(quat, dict) or not all(k in quat for k in ("w", "x", "y", "z")):
            skip_node(node_name, "rotation_world_quat_wxyz 缺失或格式无效")
            continue

        body_base = _safe_name(node_name)
        body_name = body_base
        suffix = 1
        while body_name in used_body_names:
            suffix += 1
            body_name = f"{body_base}_{suffix}"
        used_body_names.add(body_name)

        model_name = f"{model_name}"
        rel_file = asset_xml.resolve().relative_to(scene_dir).as_posix()

        ET.SubElement(
            asset_elem,
            "model",
            {
                "name": model_name,
                "file": rel_file,
            },
        )

        body_elem = ET.SubElement(
            worldbody_elem,
            "body",
            {
                "name": body_name,
                "pos": _fmt_vec3(trans),
                "quat": _fmt_quat_wxyz(quat),
            },
        )
        ET.SubElement(
            body_elem,
            "attach",
            {
                "model": model_name,
                "body": "root",
                "prefix": f"{body_name}_",
            },
        )

        added += 1

    ET.indent(tree, space="    ")
    tree.write(output_xml, encoding="utf-8", xml_declaration=True)

    print(f"输入 scene: {scene_xml}")
    print(f"输入 result: {result_json}")
    print(f"输出 scene: {output_xml}")
    print(f"总节点: {len(nodes)}")
    print(f"成功合并: {added}")
    print(f"跳过: {skipped}")


def parse_args() -> argparse.Namespace:
    parser = argparse.ArgumentParser(description="按 result.json 批量合并 MuJoCo scene.xml")
    parser.add_argument("--result", default="result.json", help="usdinfo 导出的 result.json 路径")
    parser.add_argument("--assets-dir", default=None, help="资产目录路径（默认: result.json 所在目录下的 Assets）")
    parser.add_argument("--output", default="scene_merged.xml", help="输出场景路径")
    return parser.parse_args()


def main() -> None:
    args = parse_args()
    result_json = Path(args.result)
    assets_dir = Path(args.assets_dir) if args.assets_dir else result_json.parent / "Assets"

    merge_scene(
        result_json=result_json,
        assets_dir=assets_dir,
        output_xml=Path(args.output),
    )


if __name__ == "__main__":
    main()
