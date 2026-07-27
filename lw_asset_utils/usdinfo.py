#!/usr/bin/env python3
"""
提取 USD 场景中 root 直接子节点的世界坐标信息。

输出 JSON，供其他脚本直接读取。
"""

from __future__ import annotations

import argparse
import json
from pathlib import Path
from typing import Any

from pxr import Gf, Sdf, Usd, UsdGeom

OUTPUT_JSON_NAME = "usd_nodes_world_xform.json"


def _detect_root_prim(stage: Usd.Stage) -> Usd.Prim:
    """自动选择 root Prim。"""
    default_prim = stage.GetDefaultPrim()
    if default_prim:
        return default_prim

    top_level = stage.GetPseudoRoot().GetChildren()
    for prim in top_level:
        if prim.GetName().lower() == "root":
            return prim

    if top_level:
        return top_level[0]

    raise ValueError("USD 中没有可用的 root prim。")


def _quat_to_dict(quat: Gf.Quatd) -> dict[str, float]:
    imag = quat.GetImaginary()
    return {
        "w": float(quat.GetReal()),
        "x": float(imag[0]),
        "y": float(imag[1]),
        "z": float(imag[2]),
    }


def _rotation_to_axis_angle(rot: Gf.Rotation) -> dict[str, Any]:
    axis = rot.GetAxis()
    return {
        "axis": [float(axis[0]), float(axis[1]), float(axis[2])],
        "angle_degrees": float(rot.GetAngle()),
    }


def _model_name_from_asset_path(asset_path: str) -> str | None:
    """从 SdfPayload::GetAssetPath() 返回值中提取 USD 文件名（不含扩展名）。"""
    if not asset_path:
        return None

    usd_path = Path(asset_path.replace("\\", "/"))
    if usd_path.suffix.lower() in {".usd", ".usda", ".usdc"}:
        return usd_path.stem
    return usd_path.name or None


def _get_model_name_from_reference(prim: Usd.Prim) -> str | None:
    """从 prim 的 reference 中提取 model_name。"""
    reference_list_op = prim.GetMetadata("references")
    if not isinstance(reference_list_op, Sdf.ReferenceListOp):
        return None

    references: list[Sdf.Reference] = reference_list_op.GetAppliedItems()
    if not references:
        return None

    asset_path = references[0].assetPath
    return _model_name_from_asset_path(asset_path)


def _get_model_name_from_payload(prim: Usd.Prim) -> str | None:
    """
    从 prim 的 payload 中提取 model_name；若无 payload 则尝试 reference。

    参考 SdfPayload API:
    https://openusd.org/release/api/payload_8h_source.html
    """
    payload_list_op = prim.GetMetadata("payload")
    if isinstance(payload_list_op, Sdf.PayloadListOp):
        payloads: list[Sdf.Payload] = payload_list_op.GetAppliedItems()
        if payloads:
            asset_path = payloads[0].assetPath
            return _model_name_from_asset_path(asset_path)

    return _get_model_name_from_reference(prim)


def collect_root_children_world_xform(
    usd_path: Path
) -> dict[str, Any]:
    stage = Usd.Stage.Open(str(usd_path))
    if stage is None:
        raise ValueError(f"无法打开 USD 文件: {usd_path}")

    root_prim = _detect_root_prim(stage)
    xform_cache = UsdGeom.XformCache(Usd.TimeCode.Default())

    nodes: list[dict[str, Any]] = []
    for child in root_prim.GetChildren():
        if not isinstance(child, Usd.Prim) or not child.IsValid():
            continue
        if not UsdGeom.Xform(child):
            continue

        world_matrix = xform_cache.GetLocalToWorldTransform(child)
        transform = Gf.Transform(world_matrix)

        t = transform.GetTranslation()
        r = transform.GetRotation()
        quat = r.GetQuat()

        nodes.append(
            {
                "name": child.GetName(),
                "model_name": _get_model_name_from_payload(child),
                "path": str(child.GetPath()),
                "translation_world": [float(t[0]), float(t[1]), float(t[2])],
                "rotation_world_quat_wxyz": _quat_to_dict(quat),
                "rotation_world_axis_angle": _rotation_to_axis_angle(r),
            }
        )

    return {
        "usd_file": str(usd_path.resolve()),
        "root_path": str(root_prim.GetPath()),
        "node_count": len(nodes),
        "nodes": nodes,
    }


def parse_args() -> argparse.Namespace:
    parser = argparse.ArgumentParser(
        description="提取 USD root 直接子节点的世界平移和旋转信息"
    )
    parser.add_argument("--usd", required=True, help="USD/usda/usdc 文件路径")
    parser.add_argument(
        "--root-path",
        default=None,
        help="可选：指定 root prim 路径（例如 /root）",
    )
    parser.add_argument(
        "--output_dir",
        default=None,
        help=f"输出目录，在其下自动生成 {OUTPUT_JSON_NAME}（默认: USD 文件所在目录）",
    )
    return parser.parse_args()


def main() -> None:
    args = parse_args()
    usd_path = Path(args.usd)

    if not usd_path.is_file():
        raise SystemExit(f"USD 文件不存在: {usd_path}")

    output_dir = Path(args.output_dir) if args.output_dir else usd_path.parent
    output_path = output_dir / OUTPUT_JSON_NAME

    output_dir.mkdir(parents=True, exist_ok=True)
    data = collect_root_children_world_xform(usd_path)

    output_path.write_text(
        json.dumps(data, ensure_ascii=False, indent=2),
        encoding="utf-8",
    )
    print(f"已导出: {output_path.resolve()}")
    print(f"root: {data['root_path']}, 节点数: {data['node_count']}")


if __name__ == "__main__":
    main()
