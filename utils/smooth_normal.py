from pathlib import Path

import numpy as np
import trimesh


def _compute_smoothed_vertex_normals(mesh: trimesh.Trimesh, digits: int = 6) -> np.ndarray:
    """Compute smooth vertex normals without changing the source mesh topology."""
    smooth_mesh = mesh.copy()
    try:
        smooth_mesh.merge_vertices(digits_vertex=digits)
    except TypeError:
        smooth_mesh.merge_vertices()

    smooth_vertices = np.asarray(smooth_mesh.vertices)
    smooth_normals = np.asarray(smooth_mesh.vertex_normals)

    # Aggregate normals by welded vertex positions.
    normal_sums: dict[tuple[float, float, float], np.ndarray] = {}
    for vertex, normal in zip(smooth_vertices, smooth_normals):
        key = tuple(np.round(vertex, digits))
        if key in normal_sums:
            normal_sums[key] += normal
        else:
            normal_sums[key] = normal.copy()

    # Fallback to default normals for unmatched keys.
    result = np.asarray(mesh.vertex_normals).copy()
    for idx, vertex in enumerate(np.asarray(mesh.vertices)):
        key = tuple(np.round(vertex, digits))
        summed = normal_sums.get(key)
        if summed is None:
            continue
        norm = np.linalg.norm(summed)
        if norm > 1e-12:
            result[idx] = summed / norm
    return result


def process_obj_file(obj_path: Path, in_place: bool) -> None:
    mesh = trimesh.load(str(obj_path), force="mesh", process=False)
    if not isinstance(mesh, trimesh.Trimesh):
        print(f"[Skip] Non-triangular mesh: {obj_path}")
        return

    # Keep topology, but smooth normals using a welded temporary mesh.
    mesh.vertex_normals = _compute_smoothed_vertex_normals(mesh)

    if in_place:
        output_path = obj_path
    else:
        output_path = obj_path.with_name(f"{obj_path.stem}_recompute_normal.obj")

    mesh.export(str(output_path))
    print(f"[Done] {obj_path} -> {output_path}")


def smooth_normals(target_dir: str | Path, in_place: bool = True) -> None:
    """Batch recompute normals for visuals/*.obj in target_dir."""
    target_dir = Path(target_dir)
    visuals_dir = target_dir / "visuals"

    if not visuals_dir.is_dir():
        print(f"[Error] visuals directory not found: {visuals_dir}")
        return

    obj_files = sorted(visuals_dir.glob("*.obj"))
    if not obj_files:
        print(f"[Info] No OBJ files found: {visuals_dir}")
        return

    for obj_path in obj_files:
        process_obj_file(obj_path, in_place=in_place)
