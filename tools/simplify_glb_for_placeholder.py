"""
Simplify a high-poly GLB into lightweight spectator placeholder variants.

The source file is never modified. This script exports new GLB files next to it.

Run:
  "D:\\Softwares\\Blender5.1\\blender.exe" --background --python tools/simplify_glb_for_placeholder.py
"""

from __future__ import annotations

import argparse
import sys
from dataclasses import dataclass
from pathlib import Path

import bpy


ROOT = Path(__file__).resolve().parents[1]
DEFAULT_SOURCE = ROOT / "public" / "assets" / "Meshy_AI_Steampunk_Explorer_0523120712_texture.glb"


@dataclass(frozen=True)
class Variant:
    suffix: str
    ratio: float
    texture_size: int


VARIANTS = [
    Variant("medium", 0.35, 1024),
    Variant("low", 0.16, 768),
    Variant("proxy", 0.055, 512),
]


def clear_scene() -> None:
    bpy.ops.object.select_all(action="SELECT")
    bpy.ops.object.delete()


def mesh_stats() -> tuple[int, int, int]:
    meshes = [obj for obj in bpy.context.scene.objects if obj.type == "MESH"]
    vertices = sum(len(obj.data.vertices) for obj in meshes)
    polygons = sum(len(obj.data.polygons) for obj in meshes)
    triangles = sum(sum(max(1, len(poly.vertices) - 2) for poly in obj.data.polygons) for obj in meshes)
    return vertices, polygons, triangles


def import_glb(source: Path) -> None:
    clear_scene()
    bpy.ops.import_scene.gltf(filepath=str(source))


def select_meshes() -> list[bpy.types.Object]:
    meshes = [obj for obj in bpy.context.scene.objects if obj.type == "MESH"]
    bpy.ops.object.select_all(action="DESELECT")
    for obj in meshes:
        obj.select_set(True)
    if meshes:
        bpy.context.view_layer.objects.active = meshes[0]
    return meshes


def resize_images(max_size: int) -> None:
    for image in bpy.data.images:
        if image.source != "FILE" and not image.has_data:
            continue
        width, height = image.size
        longest = max(width, height)
        if longest <= max_size:
            continue
        scale = max_size / longest
        new_width = max(1, int(width * scale))
        new_height = max(1, int(height * scale))
        image.scale(new_width, new_height)


def apply_decimate(ratio: float) -> None:
    for obj in select_meshes():
        bpy.context.view_layer.objects.active = obj
        modifier = obj.modifiers.new(name="placeholder_decimate", type="DECIMATE")
        modifier.ratio = ratio
        modifier.use_collapse_triangulate = True
        try:
            bpy.ops.object.modifier_apply(modifier=modifier.name)
        except RuntimeError as exc:
            print(f"WARN failed to decimate {obj.name}: {exc}")


def normalize_origin_and_scale() -> None:
    meshes = select_meshes()
    if not meshes:
        return
    bpy.ops.object.transform_apply(location=False, rotation=False, scale=True)


def export_glb(target: Path) -> None:
    target.parent.mkdir(parents=True, exist_ok=True)
    select_meshes()
    bpy.ops.export_scene.gltf(
        filepath=str(target),
        export_format="GLB",
        export_yup=True,
        export_apply=True,
        export_extras=True,
        export_lights=False,
        export_cameras=False,
        export_animations=False,
    )


def simplify_variant(source: Path, variant: Variant) -> Path:
    import_glb(source)
    before = mesh_stats()
    apply_decimate(variant.ratio)
    resize_images(variant.texture_size)
    normalize_origin_and_scale()
    after = mesh_stats()
    target = source.with_name(f"{source.stem}_{variant.suffix}.glb")
    export_glb(target)
    print(
        "SIMPLIFIED",
        variant.suffix,
        f"ratio={variant.ratio}",
        f"texture={variant.texture_size}",
        f"verts={before[0]}->{after[0]}",
        f"polys={before[1]}->{after[1]}",
        f"tris={before[2]}->{after[2]}",
        f"file={target}",
    )
    return target


def analyze(source: Path) -> None:
    import_glb(source)
    vertices, polygons, triangles = mesh_stats()
    print(f"SOURCE {source}")
    print(f"MESH_OBJECTS {len([obj for obj in bpy.context.scene.objects if obj.type == 'MESH'])}")
    print(f"VERTICES {vertices}")
    print(f"POLYGONS {polygons}")
    print(f"TRIANGLES_EST {triangles}")
    for image in bpy.data.images:
        print(f"IMAGE {image.name} {image.size[0]}x{image.size[1]}")


def main() -> None:
    parser = argparse.ArgumentParser()
    parser.add_argument("--source", type=Path, default=DEFAULT_SOURCE)
    parser.add_argument("--analyze-only", action="store_true")
    parser.add_argument("--variant", choices=[variant.suffix for variant in VARIANTS], help="Only export one variant.")
    argv = sys.argv
    if "--" in argv:
        argv = argv[argv.index("--") + 1 :]
    else:
        argv = []
    args = parser.parse_args(argv)

    source = args.source.resolve()
    if not source.exists():
        raise FileNotFoundError(source)

    analyze(source)
    if args.analyze_only:
        return

    variants = VARIANTS
    if args.variant:
        variants = [variant for variant in VARIANTS if variant.suffix == args.variant]

    for variant in variants:
        simplify_variant(source, variant)


if __name__ == "__main__":
    main()
