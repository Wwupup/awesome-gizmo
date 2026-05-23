"""
Create a Blender-like transform gizmo without scale handles.

This script intentionally does not overwrite earlier gizmo assets.

Run:
  "D:\\Softwares\\Blender5.1\\blender.exe" --background --python tools/create_blender_like_gizmo_asset.py
"""

from __future__ import annotations

import math
from pathlib import Path

import bpy
from mathutils import Vector


ROOT = Path(__file__).resolve().parents[1]
OUT_DIR = ROOT / "public" / "assets"
OUT_FILE = OUT_DIR / "gizmo-v3-blender-like-r5.glb"


def clear_scene() -> None:
    bpy.ops.object.select_all(action="SELECT")
    bpy.ops.object.delete()


def make_mat(
    name: str,
    color: tuple[float, float, float, float],
    roughness: float = 0.42,
    emission_strength: float = 0.0,
) -> bpy.types.Material:
    material = bpy.data.materials.new(name)
    material.use_nodes = True
    material.diffuse_color = color
    material.blend_method = "BLEND" if color[3] < 1 else "OPAQUE"
    material.use_screen_refraction = False

    bsdf = material.node_tree.nodes.get("Principled BSDF")
    if bsdf:
        bsdf.inputs["Base Color"].default_value = color
        bsdf.inputs["Roughness"].default_value = roughness
        bsdf.inputs["Alpha"].default_value = color[3]
        if "Emission Color" in bsdf.inputs:
            bsdf.inputs["Emission Color"].default_value = color
        if "Emission Strength" in bsdf.inputs:
            bsdf.inputs["Emission Strength"].default_value = emission_strength
    return material


MATS = {
    "x": make_mat("gizmo_x_blender_red", (0.98, 0.10, 0.16, 0.92), emission_strength=0.03),
    "y": make_mat("gizmo_y_blender_green", (0.42, 0.90, 0.12, 0.92), emission_strength=0.03),
    "z": make_mat("gizmo_z_blender_blue", (0.12, 0.46, 1.00, 0.92), emission_strength=0.03),
    "view": make_mat("gizmo_view_center_dot", (0.88, 0.90, 0.88, 0.72), roughness=0.55, emission_strength=0.02),
    "center": make_mat("gizmo_center_blender_pivot", (0.92, 0.92, 0.86, 0.74), roughness=0.35),
    "pick": make_mat("gizmo_pick_proxy_hidden", (1.0, 0.0, 1.0, 0.06), roughness=1.0),
}


def set_name(obj: bpy.types.Object, name: str) -> bpy.types.Object:
    obj.name = name
    if hasattr(obj.data, "name"):
        obj.data.name = f"{name}_mesh"
    return obj


def assign(obj: bpy.types.Object, material: bpy.types.Material) -> bpy.types.Object:
    obj.data.materials.append(material)
    return obj


def smooth(obj: bpy.types.Object) -> bpy.types.Object:
    bpy.context.view_layer.objects.active = obj
    obj.select_set(True)
    bpy.ops.object.shade_smooth()
    obj.select_set(False)
    return obj


def cylinder_between(name: str, start: Vector, end: Vector, radius: float, material: bpy.types.Material, vertices: int = 16) -> bpy.types.Object:
    direction = end - start
    midpoint = (start + end) * 0.5
    bpy.ops.mesh.primitive_cylinder_add(vertices=vertices, radius=radius, depth=direction.length, location=midpoint)
    obj = bpy.context.object
    set_name(obj, name)
    obj.rotation_euler = direction.to_track_quat("Z", "Y").to_euler()
    assign(obj, material)
    return smooth(obj)


def cone_between(name: str, base: Vector, tip: Vector, radius: float, material: bpy.types.Material) -> bpy.types.Object:
    direction = tip - base
    midpoint = (base + tip) * 0.5
    bpy.ops.mesh.primitive_cone_add(vertices=32, radius1=radius, radius2=0.0, depth=direction.length, location=midpoint)
    obj = bpy.context.object
    set_name(obj, name)
    obj.rotation_euler = direction.to_track_quat("Z", "Y").to_euler()
    assign(obj, material)
    return smooth(obj)


def sphere(name: str, location: Vector, radius: float, material: bpy.types.Material) -> bpy.types.Object:
    bpy.ops.mesh.primitive_uv_sphere_add(segments=48, ring_count=20, radius=radius, location=location)
    obj = bpy.context.object
    set_name(obj, name)
    assign(obj, material)
    return smooth(obj)


def arc_tube(
    name: str,
    axis: str,
    radius: float,
    tube_radius: float,
    material: bpy.types.Material,
    start_deg: float,
    end_deg: float,
    segments: int = 96,
    sides: int = 8,
) -> bpy.types.Object:
    verts: list[tuple[float, float, float]] = []
    faces: list[tuple[int, int, int, int]] = []

    for i in range(segments + 1):
        angle = math.radians(start_deg + (end_deg - start_deg) * i / segments)
        center = Vector((math.cos(angle) * radius, math.sin(angle) * radius, 0.0))
        normal = Vector((math.cos(angle), math.sin(angle), 0.0)).normalized()
        binormal = Vector((0.0, 0.0, 1.0))
        for j in range(sides):
            phi = math.tau * j / sides
            point = center + normal * math.cos(phi) * tube_radius + binormal * math.sin(phi) * tube_radius
            verts.append(tuple(point))

    for i in range(segments):
        for j in range(sides):
            a = i * sides + j
            b = i * sides + (j + 1) % sides
            c = (i + 1) * sides + (j + 1) % sides
            d = (i + 1) * sides + j
            faces.append((a, b, c, d))

    mesh = bpy.data.meshes.new(f"{name}_mesh")
    mesh.from_pydata(verts, [], faces)
    mesh.update()
    obj = bpy.data.objects.new(name, mesh)
    bpy.context.collection.objects.link(obj)

    if axis == "x":
        obj.rotation_euler[1] = math.radians(90)
    elif axis == "y":
        obj.rotation_euler[0] = math.radians(90)

    assign(obj, material)
    return smooth(obj)


def torus_pick(name: str, axis: str, radius: float) -> bpy.types.Object:
    bpy.ops.mesh.primitive_torus_add(major_radius=radius, minor_radius=0.065, major_segments=96, minor_segments=8)
    obj = bpy.context.object
    set_name(obj, name)
    if axis == "x":
        obj.rotation_euler[1] = math.radians(90)
    elif axis == "y":
        obj.rotation_euler[0] = math.radians(90)
    assign(obj, MATS["pick"])
    obj.hide_render = True
    obj.display_type = "WIRE"
    return obj


def add_axis(axis: str, direction: Vector, material: bpy.types.Material) -> None:
    shaft_start = direction * 0.16
    shaft_end = direction * 1.02
    tip = direction * 1.18
    cylinder_between(f"gizmo_visual_translate_{axis}_axis", shaft_start, shaft_end, 0.011, material, vertices=12)
    cone_between(f"gizmo_visual_translate_{axis}_tip", shaft_end, tip, 0.055, material)

    pick = cylinder_between(f"gizmo_pick_translate_{axis}", shaft_start, tip, 0.095, MATS["pick"], vertices=16)
    pick.hide_render = True
    pick.display_type = "WIRE"


def add_rotation_handles() -> None:
    # About one third of each ring is visible. The segment is centered on the
    # opposite side of the matching positive translation axis.
    arc_tube("gizmo_visual_rotate_x_arc", "x", 0.83, 0.009, MATS["x"], -60, 60)
    arc_tube("gizmo_visual_rotate_y_arc", "y", 0.88, 0.009, MATS["y"], 120, 240)
    arc_tube("gizmo_visual_rotate_z_arc", "z", 0.93, 0.009, MATS["z"], 210, 330)

    torus_pick("gizmo_pick_rotate_x", "x", 0.83)
    torus_pick("gizmo_pick_rotate_y", "y", 0.88)
    torus_pick("gizmo_pick_rotate_z", "z", 0.93)


def add_center() -> None:
    sphere("gizmo_visual_center_pivot", Vector((0, 0, 0)), 0.105, MATS["center"])
    sphere("gizmo_visual_center_dot", Vector((0, 0, 0.002)), 0.032, MATS["view"])
    pick = sphere("gizmo_pick_center_free_move", Vector((0, 0, 0)), 0.20, MATS["pick"])
    pick.hide_render = True
    pick.display_type = "WIRE"


def add_metadata() -> None:
    root = bpy.data.objects.new("gizmo_root_v3_blender_like", None)
    bpy.context.collection.objects.link(root)
    root["asset_kind"] = "transform_gizmo"
    root["style"] = "blender_like_no_scale"
    root["source"] = "awesome-gizmo/tools/create_blender_like_gizmo_asset.py"

    for obj in bpy.context.scene.objects:
        if obj.name.startswith("gizmo_pick_"):
            obj["role"] = "pick_proxy"
            obj["handle"] = obj.name.removeprefix("gizmo_pick_")
        elif obj.name.startswith("gizmo_visual_"):
            obj["role"] = "visual"


def add_preview_lighting() -> None:
    bpy.ops.object.light_add(type="AREA", location=(2.5, -3.0, 4.0))
    light = bpy.context.object
    light.name = "preview_softbox"
    light.data.energy = 250
    light.data.size = 4.5


def export() -> None:
    OUT_DIR.mkdir(parents=True, exist_ok=True)
    bpy.ops.export_scene.gltf(
        filepath=str(OUT_FILE),
        export_format="GLB",
        export_yup=True,
        export_apply=True,
        export_extras=True,
        export_lights=False,
        export_cameras=False,
    )
    print(f"EXPORTED_GIZMO_GLB {OUT_FILE}")


def main() -> None:
    clear_scene()
    add_axis("x", Vector((1, 0, 0)), MATS["x"])
    add_axis("y", Vector((0, 1, 0)), MATS["y"])
    add_axis("z", Vector((0, 0, 1)), MATS["z"])
    add_rotation_handles()
    add_center()
    add_metadata()
    add_preview_lighting()
    export()


if __name__ == "__main__":
    main()
