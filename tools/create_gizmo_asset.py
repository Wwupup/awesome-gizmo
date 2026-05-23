"""
Create a stylized transform gizmo asset in Blender and export it as GLB.

Run with Blender:
  blender --background --python tools/create_gizmo_asset.py
"""

from __future__ import annotations

import math
from pathlib import Path

import bpy
from mathutils import Vector


ROOT = Path(__file__).resolve().parents[1]
OUT_DIR = ROOT / "public" / "assets"
OUT_FILE = OUT_DIR / "gizmo.glb"


def clear_scene() -> None:
    bpy.ops.object.select_all(action="SELECT")
    bpy.ops.object.delete()


def mat(
    name: str,
    color: tuple[float, float, float, float],
    metallic: float = 0.0,
    roughness: float = 0.35,
    emission_strength: float = 0.0,
) -> bpy.types.Material:
    material = bpy.data.materials.new(name)
    material.use_nodes = True
    bsdf = material.node_tree.nodes.get("Principled BSDF")
    if bsdf:
        bsdf.inputs["Base Color"].default_value = color
        bsdf.inputs["Metallic"].default_value = metallic
        bsdf.inputs["Roughness"].default_value = roughness
        bsdf.inputs["Alpha"].default_value = color[3]
        if "Emission Color" in bsdf.inputs:
            bsdf.inputs["Emission Color"].default_value = color
        if "Emission Strength" in bsdf.inputs:
            bsdf.inputs["Emission Strength"].default_value = emission_strength
    material.diffuse_color = color
    material.use_screen_refraction = color[3] < 1.0
    material.blend_method = "BLEND" if color[3] < 1.0 else "OPAQUE"
    return material


MATS: dict[str, bpy.types.Material] = {}


def get_mats() -> dict[str, bpy.types.Material]:
    if MATS:
        return MATS
    MATS.update(
        {
            "x": mat("gizmo_red_x__satin", (1.0, 0.16, 0.10, 0.92), metallic=0.22, roughness=0.28, emission_strength=0.03),
            "y": mat("gizmo_green_y__satin", (0.18, 0.92, 0.36, 0.92), metallic=0.22, roughness=0.28, emission_strength=0.03),
            "z": mat("gizmo_blue_z__satin", (0.14, 0.48, 1.0, 0.92), metallic=0.22, roughness=0.28, emission_strength=0.03),
            "x_ring": mat("gizmo_red_x__quiet_ring", (1.0, 0.18, 0.12, 0.48), metallic=0.05, roughness=0.22, emission_strength=0.05),
            "y_ring": mat("gizmo_green_y__quiet_ring", (0.12, 1.0, 0.40, 0.48), metallic=0.05, roughness=0.22, emission_strength=0.05),
            "z_ring": mat("gizmo_blue_z__quiet_ring", (0.10, 0.52, 1.0, 0.48), metallic=0.05, roughness=0.22, emission_strength=0.05),
            "x_glass": mat("gizmo_red_x__glass_bracket", (1.0, 0.18, 0.12, 0.18), roughness=0.08, emission_strength=0.02),
            "y_glass": mat("gizmo_green_y__glass_bracket", (0.10, 1.0, 0.36, 0.18), roughness=0.08, emission_strength=0.02),
            "z_glass": mat("gizmo_blue_z__glass_bracket", (0.08, 0.50, 1.0, 0.18), roughness=0.08, emission_strength=0.02),
            "center": mat("gizmo_center_pearl_core", (1.0, 0.90, 0.68, 0.95), metallic=0.72, roughness=0.16, emission_strength=0.02),
            "white": mat("gizmo_soft_white", (0.92, 0.96, 1.0, 0.86), metallic=0.2, roughness=0.22),
            "pick": mat("gizmo_pick_proxy_hidden", (1.0, 0.0, 1.0, 0.08), roughness=1.0),
        }
    )
    return MATS


def assign(obj: bpy.types.Object, material: bpy.types.Material) -> bpy.types.Object:
    obj.data.materials.append(material)
    return obj


def set_name(obj: bpy.types.Object, name: str) -> bpy.types.Object:
    obj.name = name
    obj.data.name = f"{name}_mesh"
    return obj


def shade_smooth(obj: bpy.types.Object) -> bpy.types.Object:
    bpy.context.view_layer.objects.active = obj
    obj.select_set(True)
    bpy.ops.object.shade_smooth()
    obj.select_set(False)
    return obj


def cylinder_between(name: str, start: Vector, end: Vector, radius: float, material: bpy.types.Material) -> bpy.types.Object:
    midpoint = (start + end) * 0.5
    direction = end - start
    bpy.ops.mesh.primitive_cylinder_add(vertices=32, radius=radius, depth=direction.length, location=midpoint)
    obj = bpy.context.object
    set_name(obj, name)
    obj.rotation_euler = direction.to_track_quat("Z", "Y").to_euler()
    assign(obj, material)
    return shade_smooth(obj)


def cone_between(name: str, base: Vector, tip: Vector, radius: float, material: bpy.types.Material) -> bpy.types.Object:
    midpoint = (base + tip) * 0.5
    direction = tip - base
    bpy.ops.mesh.primitive_cone_add(vertices=48, radius1=radius, radius2=0.0, depth=direction.length, location=midpoint)
    obj = bpy.context.object
    set_name(obj, name)
    obj.rotation_euler = direction.to_track_quat("Z", "Y").to_euler()
    assign(obj, material)
    return shade_smooth(obj)


def sphere(name: str, location: tuple[float, float, float], radius: float, material: bpy.types.Material) -> bpy.types.Object:
    bpy.ops.mesh.primitive_uv_sphere_add(segments=64, ring_count=32, radius=radius, location=location)
    obj = bpy.context.object
    set_name(obj, name)
    assign(obj, material)
    return shade_smooth(obj)


def torus(name: str, axis: str, major: float, minor: float, material: bpy.types.Material) -> bpy.types.Object:
    bpy.ops.mesh.primitive_torus_add(major_segments=160, minor_segments=12, major_radius=major, minor_radius=minor)
    obj = bpy.context.object
    set_name(obj, name)
    if axis == "x":
        obj.rotation_euler[1] = math.radians(90)
    elif axis == "y":
        obj.rotation_euler[0] = math.radians(90)
    elif axis == "z":
        obj.rotation_euler[2] = 0
    assign(obj, material)
    return shade_smooth(obj)


def arc_tube(
    name: str,
    axis: str,
    radius: float,
    tube_radius: float,
    material: bpy.types.Material,
    start_deg: float = -138.0,
    end_deg: float = 138.0,
    segments: int = 132,
    sides: int = 10,
) -> bpy.types.Object:
    verts = []
    faces = []
    for i in range(segments + 1):
        t = i / segments
        angle = math.radians(start_deg + (end_deg - start_deg) * t)
        center = Vector((math.cos(angle) * radius, math.sin(angle) * radius, 0.0))
        tangent = Vector((-math.sin(angle), math.cos(angle), 0.0)).normalized()
        normal = Vector((math.cos(angle), math.sin(angle), 0.0)).normalized()
        binormal = tangent.cross(normal).normalized()
        for j in range(sides):
            phi = math.tau * j / sides
            offset = normal * math.cos(phi) * tube_radius + binormal * math.sin(phi) * tube_radius
            verts.append(tuple(center + offset))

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
    return shade_smooth(obj)


def plane_quad(name: str, verts: list[tuple[float, float, float]], material: bpy.types.Material) -> bpy.types.Object:
    mesh = bpy.data.meshes.new(f"{name}_mesh")
    mesh.from_pydata(verts, [], [(0, 1, 2, 3)])
    mesh.update()
    obj = bpy.data.objects.new(name, mesh)
    bpy.context.collection.objects.link(obj)
    assign(obj, material)
    return obj


def plane_triangle(name: str, verts: list[tuple[float, float, float]], material: bpy.types.Material) -> bpy.types.Object:
    mesh = bpy.data.meshes.new(f"{name}_mesh")
    mesh.from_pydata(verts, [], [(0, 1, 2)])
    mesh.update()
    obj = bpy.data.objects.new(name, mesh)
    bpy.context.collection.objects.link(obj)
    assign(obj, material)
    return obj


def add_axis(axis: str, direction: Vector, material: bpy.types.Material) -> None:
    start = direction * 0.20
    shaft_end = direction * 1.04
    tip = direction * 1.30
    cylinder_between(f"gizmo_visual_translate_{axis}_shaft", start, shaft_end, 0.024, material)
    cone_between(f"gizmo_visual_translate_{axis}_arrowhead", shaft_end, tip, 0.072, material)
    cylinder_between(f"gizmo_visual_translate_{axis}_inner_collar", direction * 0.12, direction * 0.24, 0.042, material)

    pick = cylinder_between(f"gizmo_pick_translate_{axis}", start, tip, 0.11, get_mats()["pick"])
    pick.hide_render = True
    pick.display_type = "WIRE"


def add_corner_bracket(
    name: str,
    points: list[tuple[float, float, float]],
    material: bpy.types.Material,
    radius: float = 0.012,
) -> None:
    for index, (a, b) in enumerate(zip(points, points[1:])):
        obj = cylinder_between(f"{name}_edge_{index + 1}", Vector(a), Vector(b), radius, material)
        obj["handle"] = name.removeprefix("gizmo_visual_plane_")


def add_plane_handles(materials: dict[str, bpy.types.Material]) -> None:
    s0 = 0.36
    s1 = 0.66
    notch = 0.12
    add_corner_bracket("gizmo_visual_plane_xy", [(s0, s1, 0), (s0, s0, 0), (s1, s0, 0)], materials["z_glass"])
    add_corner_bracket("gizmo_visual_plane_yz", [(0, s0, s1), (0, s0, s0), (0, s1, s0)], materials["x_glass"])
    add_corner_bracket("gizmo_visual_plane_zx", [(s1, 0, s0), (s0, 0, s0), (s0, 0, s1)], materials["y_glass"])
    plane_triangle("gizmo_visual_plane_xy_glass_hint", [(s0, s0, 0), (s0 + notch, s0, 0), (s0, s0 + notch, 0)], materials["z_glass"])
    plane_triangle("gizmo_visual_plane_yz_glass_hint", [(0, s0, s0), (0, s0 + notch, s0), (0, s0, s0 + notch)], materials["x_glass"])
    plane_triangle("gizmo_visual_plane_zx_glass_hint", [(s0, 0, s0), (s0 + notch, 0, s0), (s0, 0, s0 + notch)], materials["y_glass"])


def add_rotation_rings(materials: dict[str, bpy.types.Material]) -> None:
    arc_tube("gizmo_visual_rotate_x_ring", "x", 0.88, 0.012, materials["x_ring"], start_deg=-132, end_deg=128)
    arc_tube("gizmo_visual_rotate_y_ring", "y", 0.94, 0.012, materials["y_ring"], start_deg=-136, end_deg=126)
    arc_tube("gizmo_visual_rotate_z_ring", "z", 1.00, 0.012, materials["z_ring"], start_deg=-130, end_deg=132)
    for axis in ["x", "y", "z"]:
        pick = torus(f"gizmo_pick_rotate_{axis}", axis, {"x": 0.88, "y": 0.94, "z": 1.00}[axis], 0.07, materials["pick"])
        pick.hide_render = True
        pick.display_type = "WIRE"


def add_labels(materials: dict[str, bpy.types.Material]) -> None:
    label_data = [
        ("X", (2.02, 0, 0), materials["x"]),
        ("Y", (0, 2.02, 0), materials["y"]),
        ("Z", (0, 0, 2.02), materials["z"]),
    ]
    for text, location, material in label_data:
        bpy.ops.object.text_add(location=location)
        obj = bpy.context.object
        set_name(obj, f"gizmo_visual_label_{text.lower()}")
        obj.data.body = text
        obj.data.align_x = "CENTER"
        obj.data.align_y = "CENTER"
        obj.data.size = 0.18
        obj.data.extrude = 0.008
        assign(obj, material)


def add_metadata() -> None:
    for obj in bpy.context.scene.objects:
        if obj.name.startswith("gizmo_pick_"):
            obj["role"] = "pick_proxy"
            obj["handle"] = obj.name.removeprefix("gizmo_pick_")
        elif obj.name.startswith("gizmo_visual_"):
            obj["role"] = "visual"

    empty = bpy.data.objects.new("gizmo_root", None)
    bpy.context.collection.objects.link(empty)
    empty["asset_kind"] = "transform_gizmo"
    empty["source"] = "awesome-gizmo/tools/create_gizmo_asset.py"


def add_lighting_and_camera() -> None:
    bpy.ops.object.light_add(type="AREA", location=(3.0, -4.0, 5.0))
    light = bpy.context.object
    light.name = "preview_key_light"
    light.data.energy = 450
    light.data.size = 4.0

    bpy.ops.object.camera_add(location=(3.1, -4.2, 2.8), rotation=(math.radians(62), 0, math.radians(40)))
    bpy.context.scene.camera = bpy.context.object


def export_glb() -> None:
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
    materials = get_mats()
    add_axis("x", Vector((1, 0, 0)), materials["x"])
    add_axis("y", Vector((0, 1, 0)), materials["y"])
    add_axis("z", Vector((0, 0, 1)), materials["z"])
    add_plane_handles(materials)
    add_rotation_rings(materials)
    sphere("gizmo_visual_center_free_move", (0, 0, 0), 0.095, materials["center"])
    sphere("gizmo_visual_center_inner_glow", (0, 0, 0), 0.045, materials["white"])
    sphere("gizmo_pick_center_free_move", (0, 0, 0), 0.22, materials["pick"]).hide_render = True
    add_metadata()
    add_lighting_and_camera()
    export_glb()


if __name__ == "__main__":
    main()
