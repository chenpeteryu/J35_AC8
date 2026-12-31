"""F36-H1 / 01_XSWL — build the candidate beam materials from the supplied blend.

Run with Blender 5.2 (background):
    blender.exe -b --factory-startup --disable-autoexec -t 4 \
        --python-exit-code 1 -P OUTPUT/source/make_materials.py

The mesh, UVs, origin, +X axis, 160 m length, eight-turn spring and four material
slots are left untouched.  Only the four material node trees, preview scene
settings and a small amount of documentation are written.
"""
from __future__ import annotations

import csv
import hashlib
import json
import math
import struct
from pathlib import Path

import bpy
from mathutils import Vector

HERE = Path(__file__).resolve().parent
OUT = HERE.parent
PACKAGE = OUT.parent
OUTPUT_BLEND = HERE / "XSWL_ElectricBeam_F36-H1.blend"
REFERENCE_BLEND = HERE / "reference_input" / "XSWL_ElectricBeam.blend"
FALLBACK_INPUT = PACKAGE / "input" / "XSWL_ElectricBeam.blend"
REFERENCE_FBX = HERE / "reference_input" / "SM_XSWL_ElectricBeam.fbx"

# --------------------------------------------------------------------------
# F36-H1 target values (linear RGB; Blender 1 BU = 1 m; UE = cm = BU * 100)
# --------------------------------------------------------------------------
CORE_STOPS = [
    (0.00, (0.560, 0.860, 1.000)),
    (0.22, (0.380, 0.770, 1.000)),
    (0.55, (0.100, 0.500, 1.000)),
    (0.82, (0.025, 0.220, 1.000)),
    (1.00, (0.012, 0.090, 0.800)),
]
ARC_STOPS = [
    (0.00, (0.720, 0.900, 1.000)),
    (0.28, (0.420, 0.760, 1.000)),
    (0.62, (0.120, 0.440, 1.000)),
    (0.88, (0.025, 0.200, 0.950)),
    (1.00, (0.010, 0.060, 0.600)),
]
TARGET = {
    "Core": {"EmissiveGain": 3.40, "stops": CORE_STOPS},
    "Halo": {
        "EmissiveGain": 2.20,
        "OpacityGain": 3.20,
        "Tint": (0.04, 0.28, 1.00),
    },
    "Spring": {
        "EmissiveGain": 2.35,
        "Tint": (0.950, 0.012, 0.022),
        "WhiteTint": (1.000, 0.480, 0.320),
        "WhitePulsePower": 8.0,
        "WhitePulseOffsetCycles": 0.15,
        "Turns": 8.0,
        "TubeShadeAmount": 0.35,
    },
    "Arc": {
        "EmissiveGain": 2.00,
        "stops": ARC_STOPS,
        "EndFadeUV": 0.03,
    },
}
GLOBAL = {"Brightness": 1.0, "Fade": 1.0, "HaloOpacity": 1.0}

PREVIEW_SETTINGS = {
    "candidate_blend": OUTPUT_BLEND.name,
    "exposure_ev": -0.5,
    "view_transform": "AgX",
    "look": "AgX - Medium High Contrast",
    "dark_world_color": [0.004, 0.008, 0.015],
    "brightness": 1.0,
    "halo_opacity": 1.0,
    "bloom": {
        "type": "Fog Glow",
        "quality": "High",
        "threshold": 0.85,
        "strength": 0.90,
        "size": 0.80,
    },
    "stills": {"width": 1720, "height": 360, "samples": 64},
    "animation": {
        "width": 1280,
        "height": 268,
        "samples": 24,
        "fps": 24,
        "frames": 72,
        "fade_seconds": 3.0,
        "fade_curve": "smoothstep",
    },
    "join": {
        "width": 1720,
        "height": 360,
        "samples": 48,
        "ortho_side": 335,
        "ortho_oblique": 306,
        "closeup_width": 1720,
        "closeup_height": 520,
        "closeup_ortho": 48,
        "closeup_samples": 48,
    },
    "day_backdrop": {
        "top": [0.045, 0.14, 0.36],
        "mid": [0.10, 0.25, 0.49],
        "horizon": [0.24, 0.37, 0.54],
        "cloud": [0.40, 0.52, 0.66],
        "cloud_amount": 0.35,
    },
}

# --------------------------------------------------------------------------
# Small node helpers
# --------------------------------------------------------------------------
def is_socket(value) -> bool:
    return isinstance(value, bpy.types.NodeSocket)


def value_node(tree, name, value, loc=(0, 0)):
    n = tree.nodes.new("ShaderNodeValue")
    n.name = name
    n.label = name
    n.location = loc
    n.outputs[0].default_value = float(value)
    return n.outputs[0]


def rgb_node(tree, name, color, loc=(0, 0)):
    n = tree.nodes.new("ShaderNodeRGB")
    n.name = name
    n.label = name
    n.location = loc
    n.outputs[0].default_value = (*color, 1.0)
    return n.outputs[0]


def math_node(tree, operation, inputs, name=None, loc=(0, 0)):
    n = tree.nodes.new("ShaderNodeMath")
    n.operation = operation
    n.location = loc
    if name:
        n.name = name
        n.label = name
    for index, value in enumerate(inputs):
        if is_socket(value):
            tree.links.new(value, n.inputs[index])
        else:
            n.inputs[index].default_value = float(value)
    return n.outputs[0]


def color_ramp(tree, factor, stops, name, loc=(0, 0)):
    n = tree.nodes.new("ShaderNodeValToRGB")
    n.name = name
    n.label = name
    n.location = loc
    ramp = n.color_ramp
    ramp.interpolation = "LINEAR"
    while len(ramp.elements) > 1:
        ramp.elements.remove(ramp.elements[-1])
    for index, (position, color) in enumerate(stops):
        element = ramp.elements[0] if index == 0 else ramp.elements.new(position)
        element.position = position
        element.color = (*color, 1.0)
    tree.links.new(factor, n.inputs[0])
    return n.outputs["Color"]


def layer_weight(tree, loc=(-900, 100)):
    n = tree.nodes.new("ShaderNodeLayerWeight")
    n.name = "View Facing"
    n.label = "View Facing (0 face-on, 1 grazing)"
    n.location = loc
    n.inputs["Blend"].default_value = 0.5
    return n.outputs["Facing"]


def additive_output(tree, out, color_socket, strength_socket, fade_socket, loc=(420, 0)):
    """Additive unlit emission with a Fade multiplier (1 = beam, 0 = invisible)."""
    emit = tree.nodes.new("ShaderNodeEmission")
    emit.name = "Emission"
    emit.location = loc
    tree.links.new(color_socket, emit.inputs["Color"])
    faded = math_node(
        tree, "MULTIPLY", [strength_socket, fade_socket],
        name="Fade multiplier", loc=(loc[0] - 150, loc[1] - 190),
    )
    tree.links.new(faded, emit.inputs["Strength"])
    transparent = tree.nodes.new("ShaderNodeBsdfTransparent")
    transparent.name = "Transparent"
    transparent.location = (loc[0], loc[1] - 230)
    add = tree.nodes.new("ShaderNodeAddShader")
    add.name = "Additive output"
    add.label = "Additive output (Fade 1 = beam, 0 = invisible)"
    add.location = (loc[0] + 230, loc[1] - 50)
    tree.links.new(transparent.outputs[0], add.inputs[0])
    tree.links.new(emit.outputs[0], add.inputs[1])
    tree.links.new(add.outputs[0], out.inputs["Surface"])
    return emit


def base_material(name, group):
    mat = bpy.data.materials.get(name) or bpy.data.materials.new(name)
    mat.use_nodes = True
    tree = mat.node_tree
    tree.nodes.clear()
    out = tree.nodes.new("ShaderNodeOutputMaterial")
    out.name = "Material Output"
    out.location = (840, 0)
    controls = tree.nodes.new("ShaderNodeGroup")
    controls.name = "Global Controls"
    controls.label = "XSWL_Controls (Brightness / Fade / HaloOpacity)"
    controls.node_tree = group
    controls.location = (-1180, -360)
    return mat, tree, out, controls


def build_controls_group():
    tree = bpy.data.node_groups.new("XSWL_Controls", "ShaderNodeTree")
    for name, default, y in (
        ("Brightness", GLOBAL["Brightness"], 120),
        ("Fade", GLOBAL["Fade"], 0),
        ("HaloOpacity", GLOBAL["HaloOpacity"], -120),
    ):
        tree.interface.new_socket(name=name, in_out="OUTPUT", socket_type="NodeSocketFloat")
        node = tree.nodes.new("ShaderNodeValue")
        node.name = name
        node.label = name
        node.location = (0, y)
        node.outputs[0].default_value = default
    output = tree.nodes.new("NodeGroupOutput")
    output.location = (260, 0)
    for name in ("Brightness", "Fade", "HaloOpacity"):
        tree.links.new(tree.nodes[name].outputs[0], output.inputs[name])
    return tree


# --------------------------------------------------------------------------
# Material builders
# --------------------------------------------------------------------------
def make_core(group):
    mat, tree, out, ctrl = base_material("Core", group)
    facing = layer_weight(tree, (-760, 140))
    profile = color_ramp(tree, facing, CORE_STOPS, "CoreProfile", (-500, 140))
    gain = value_node(tree, "EmissiveGain", TARGET["Core"]["EmissiveGain"], (-500, -190))
    strength = math_node(
        tree, "MULTIPLY", [gain, ctrl.outputs["Brightness"]],
        name="EmissiveGain * Brightness", loc=(-230, -190),
    )
    additive_output(tree, out, profile, strength, ctrl.outputs["Fade"], loc=(420, 80))
    mat["f36_slot"] = "0 Core"
    mat["f36_blend"] = "Additive / Unlit (no metallic, no specular)"
    return mat


def make_halo(group):
    mat, tree, out, ctrl = base_material("Halo", group)
    facing = layer_weight(tree, (-1000, 120))
    one_minus = math_node(tree, "SUBTRACT", [1.0, facing], name="1 - Facing", loc=(-800, 120))
    band = math_node(tree, "MULTIPLY", [facing, one_minus], name="Facing edge band", loc=(-620, 120))
    opacity_gain = value_node(tree, "OpacityGain", TARGET["Halo"]["OpacityGain"], (-800, -180))
    gain = value_node(tree, "EmissiveGain", TARGET["Halo"]["EmissiveGain"], (-800, -360))
    opacity = math_node(tree, "MULTIPLY", [band, opacity_gain], name="Band * OpacityGain", loc=(-420, 120))
    emission = math_node(tree, "MULTIPLY", [opacity, gain], name="Halo emission", loc=(-240, 120))
    bright = math_node(
        tree, "MULTIPLY", [emission, ctrl.outputs["Brightness"]],
        name="Brightness", loc=(-60, 120),
    )
    faded = math_node(
        tree, "MULTIPLY", [bright, ctrl.outputs["Fade"]],
        name="Fade", loc=(120, 120),
    )
    halo_opacity = math_node(
        tree, "MULTIPLY", [faded, ctrl.outputs["HaloOpacity"]],
        name="HaloStrength", loc=(300, 120),
    )
    tint = rgb_node(tree, "Tint", TARGET["Halo"]["Tint"], (-800, -540))
    emit = tree.nodes.new("ShaderNodeEmission")
    emit.name = "Emission"
    emit.location = (500, 60)
    tree.links.new(tint, emit.inputs["Color"])
    tree.links.new(halo_opacity, emit.inputs["Strength"])
    transparent = tree.nodes.new("ShaderNodeBsdfTransparent")
    transparent.name = "Transparent"
    transparent.location = (500, -180)
    add = tree.nodes.new("ShaderNodeAddShader")
    add.name = "Additive output"
    add.label = "Additive halo (HaloOpacity 0 = off)"
    add.location = (700, 0)
    tree.links.new(transparent.outputs[0], add.inputs[0])
    tree.links.new(emit.outputs[0], add.inputs[1])
    tree.links.new(add.outputs[0], out.inputs["Surface"])
    mat["f36_slot"] = "1 Halo"
    mat["f36_blend"] = "Additive / Unlit; HaloOpacity 0 = M_Hidden equivalent"
    return mat


def make_spring(group):
    mat, tree, out, ctrl = base_material("Spring", group)
    uv = tree.nodes.new("ShaderNodeTexCoord")
    uv.name = "UV Coordinates"
    uv.location = (-1620, 240)
    separate = tree.nodes.new("ShaderNodeSeparateXYZ")
    separate.name = "BeamUV X"
    separate.location = (-1440, 240)
    tree.links.new(uv.outputs["UV"], separate.inputs[0])

    turns = math_node(tree, "MULTIPLY", [separate.outputs["X"], TARGET["Spring"]["Turns"]],
                      name="U * 8 turns", loc=(-1260, 240))
    offset = math_node(tree, "SUBTRACT", [turns, TARGET["Spring"]["WhitePulseOffsetCycles"]],
                       name="White pulse offset", loc=(-1080, 240))
    phase = math_node(tree, "MULTIPLY", [offset, 2.0 * math.pi], name="Phase (radians)", loc=(-900, 240))
    cosine = tree.nodes.new("ShaderNodeMath")
    cosine.operation = "COSINE"
    cosine.name = "Cosine"
    cosine.location = (-720, 240)
    tree.links.new(phase, cosine.inputs[0])
    bias = math_node(tree, "MULTIPLY_ADD", [cosine.outputs[0], 0.5, 0.5],
                     name="0.5 + 0.5 cos", loc=(-540, 240))
    pulse = tree.nodes.new("ShaderNodeMath")
    pulse.operation = "POWER"
    pulse.name = "WhitePulse"
    pulse.label = "White pulse (power 8)"
    pulse.location = (-360, 240)
    tree.links.new(bias, pulse.inputs[0])
    pulse.inputs[1].default_value = TARGET["Spring"]["WhitePulsePower"]

    tint = rgb_node(tree, "Tint", TARGET["Spring"]["Tint"], (-720, -150))
    white = rgb_node(tree, "WhiteTint", TARGET["Spring"]["WhiteTint"], (-720, -350))
    mix = tree.nodes.new("ShaderNodeMixRGB")
    mix.blend_type = "MIX"
    mix.name = "SpringColor"
    mix.label = "Lerp(Tint, WhiteTint, pulse)"
    mix.location = (-80, 120)
    tree.links.new(pulse.outputs[0], mix.inputs[0])
    tree.links.new(tint, mix.inputs[1])
    tree.links.new(white, mix.inputs[2])

    facing = layer_weight(tree, (-720, -620))
    shade = math_node(
        tree, "MULTIPLY_ADD",
        [facing, -TARGET["Spring"]["TubeShadeAmount"], 1.0],
        name="TubeShade", loc=(-440, -620),
    )
    gain = value_node(tree, "EmissiveGain", TARGET["Spring"]["EmissiveGain"], (-720, -880))
    strength = math_node(tree, "MULTIPLY", [gain, ctrl.outputs["Brightness"]],
                         name="EmissiveGain * Brightness", loc=(-200, -400))
    shaded = math_node(tree, "MULTIPLY", [strength, shade], name="Spring strength", loc=(0, -400))
    additive_output(tree, out, mix.outputs[0], shaded, ctrl.outputs["Fade"], loc=(420, 80))
    mat["f36_slot"] = "2 Spring"
    mat["f36_blend"] = "Additive / Unlit"
    return mat


def make_arc(group):
    mat, tree, out, ctrl = base_material("Arc", group)
    facing = layer_weight(tree, (-760, 140))
    profile = color_ramp(tree, facing, ARC_STOPS, "ArcProfile", (-500, 140))
    gain = value_node(tree, "EmissiveGain", TARGET["Arc"]["EmissiveGain"], (-500, -190))
    strength = math_node(tree, "MULTIPLY", [gain, ctrl.outputs["Brightness"]],
                         name="EmissiveGain * Brightness", loc=(-230, -190))

    uv = tree.nodes.new("ShaderNodeTexCoord")
    uv.name = "UV Coordinates"
    uv.location = (-900, -520)
    separate = tree.nodes.new("ShaderNodeSeparateXYZ")
    separate.name = "BeamUV X"
    separate.location = (-720, -520)
    tree.links.new(uv.outputs["UV"], separate.inputs[0])
    one_minus = math_node(tree, "SUBTRACT", [1.0, separate.outputs["X"]],
                          name="1 - U", loc=(-540, -640))
    fade_in = tree.nodes.new("ShaderNodeMapRange")
    fade_in.name = "ArcEndFadeIn"
    fade_in.label = "Soft arc end fade (start)"
    fade_in.interpolation_type = "SMOOTHSTEP"
    fade_in.clamp = True
    fade_in.location = (-540, -430)
    fade_in.inputs["From Min"].default_value = 0.0
    fade_in.inputs["From Max"].default_value = TARGET["Arc"]["EndFadeUV"]
    fade_in.inputs["To Min"].default_value = 0.0
    fade_in.inputs["To Max"].default_value = 1.0
    tree.links.new(separate.outputs["X"], fade_in.inputs["Value"])
    fade_out = tree.nodes.new("ShaderNodeMapRange")
    fade_out.name = "ArcEndFadeOut"
    fade_out.label = "Soft arc end fade (end)"
    fade_out.interpolation_type = "SMOOTHSTEP"
    fade_out.clamp = True
    fade_out.location = (-540, -760)
    fade_out.inputs["From Min"].default_value = 0.0
    fade_out.inputs["From Max"].default_value = TARGET["Arc"]["EndFadeUV"]
    fade_out.inputs["To Min"].default_value = 0.0
    fade_out.inputs["To Max"].default_value = 1.0
    tree.links.new(one_minus, fade_out.inputs["Value"])
    edge = math_node(tree, "MULTIPLY", [fade_in.outputs[0], fade_out.outputs[0]],
                     name="SegmentEndFade", loc=(-230, -590))
    tapered = math_node(tree, "MULTIPLY", [strength, edge], name="Arc strength", loc=(0, -400))
    additive_output(tree, out, profile, tapered, ctrl.outputs["Fade"], loc=(420, 80))
    mat["f36_slot"] = "3 Arc"
    mat["f36_blend"] = "Additive / Unlit; 3% UV soft taper at both ends"
    return mat


# --------------------------------------------------------------------------
# Geometry / file hashing
# --------------------------------------------------------------------------
def sha256_file(path: Path) -> str:
    h = hashlib.sha256()
    with path.open("rb") as fh:
        for block in iter(lambda: fh.read(1 << 20), b""):
            h.update(block)
    return h.hexdigest()


def mesh_signature(mesh) -> dict:
    h = hashlib.sha256()
    for v in mesh.vertices:
        h.update(struct.pack("<3f", v.co.x, v.co.y, v.co.z))
    for poly in mesh.polygons:
        h.update(struct.pack("<I", len(poly.vertices)))
        for vi in poly.vertices:
            h.update(struct.pack("<I", vi))
        h.update(struct.pack("<I", poly.material_index))
    for layer in mesh.uv_layers:
        h.update(layer.name.encode("utf8"))
        for item in layer.data:
            h.update(struct.pack("<2f", item.uv.x, item.uv.y))
    return {
        "vertices": len(mesh.vertices),
        "polygons": len(mesh.polygons),
        "uv_layers": [layer.name for layer in mesh.uv_layers],
        "material_indices": [poly.material_index for poly in mesh.polygons],
        "signature_sha256": h.hexdigest(),
    }


def spring_turns(mesh) -> dict:
    spring_vertices = set()
    spring_faces = 0
    for poly in mesh.polygons:
        if poly.material_index == 2:
            spring_faces += 1
            spring_vertices.update(poly.vertices)
    ordered = sorted(spring_vertices)
    start, end = ordered[0], ordered[-1]
    if (end - start + 1) % 8:
        raise RuntimeError("Spring vertex ring layout changed")
    rings = (end - start + 1) // 8
    angles = []
    for ring in range(rings):
        points = [
            mesh.vertices[start + ring * 8 + side].co
            for side in range(8)
        ]
        center = sum(points, Vector((0.0, 0.0, 0.0))) / 8.0
        angles.append(math.atan2(center.z, center.y))
    total = 0.0
    for a, b in zip(angles, angles[1:]):
        delta = (b - a + math.pi) % (2.0 * math.pi) - math.pi
        total += delta
    return {
        "spring_faces": spring_faces,
        "spring_rings": rings,
        "spring_turns_from_geometry": round(abs(total) / (2.0 * math.pi), 6),
    }


def bounds_of(mesh):
    xs = [v.co.x for v in mesh.vertices]
    ys = [v.co.y for v in mesh.vertices]
    zs = [v.co.z for v in mesh.vertices]
    return {
        "min": [min(xs), min(ys), min(zs)],
        "max": [max(xs), max(ys), max(zs)],
        "size": [max(xs) - min(xs), max(ys) - min(ys), max(zs) - min(zs)],
    }


# --------------------------------------------------------------------------
# Build
# --------------------------------------------------------------------------
def main():
    if REFERENCE_BLEND.exists():
        source = REFERENCE_BLEND
    elif FALLBACK_INPUT.exists():
        source = FALLBACK_INPUT
    else:
        raise FileNotFoundError("Place XSWL_ElectricBeam.blend in source/reference_input/")

    bpy.ops.wm.open_mainfile(filepath=str(source), load_ui=False)
    scene = bpy.context.scene
    obj = bpy.data.objects.get("SM_XSWL_ElectricBeam")
    if obj is None or obj.type != "MESH":
        raise RuntimeError("SM_XSWL_ElectricBeam mesh object not found")
    mesh = obj.data
    before_mesh = mesh_signature(mesh)
    geometry = {
        "object": obj.name,
        "pivot": [round(v, 6) for v in obj.location],
        "rotation_euler": [round(v, 6) for v in obj.rotation_euler],
        "scale": [round(v, 6) for v in obj.scale],
        "axis": "+X",
        "length_cm": 16000.0,
        "bounds_blender_bu": bounds_of(mesh),
        "material_slots": [slot.material.name if slot.material else None for slot in obj.material_slots],
        "vertices": before_mesh["vertices"],
        "polygons": before_mesh["polygons"],
        "face_counts_by_slot": {
            name: sum(1 for poly in mesh.polygons if poly.material_index == i)
            for i, name in enumerate(["Core", "Halo", "Spring", "Arc"])
        },
        "mesh_signature_sha256": before_mesh["signature_sha256"],
        "uv_layers": before_mesh["uv_layers"],
        **spring_turns(mesh),
    }

    # Remove stale controls if this script is run twice in one scene.
    old_group = bpy.data.node_groups.get("XSWL_Controls")
    if old_group:
        bpy.data.node_groups.remove(old_group)
    group = build_controls_group()
    make_core(group)
    make_halo(group)
    make_spring(group)
    make_arc(group)

    # The default unused Material datablock is not part of the four-slot beam.
    stale = bpy.data.materials.get("Material")
    if stale and stale.users == 0:
        bpy.data.materials.remove(stale)

    # Confirm that only materials changed: compare the mesh signature after.
    after_mesh = mesh_signature(mesh)
    if before_mesh["signature_sha256"] != after_mesh["signature_sha256"]:
        raise RuntimeError("Mesh changed while building materials")

    # ---- scene / preview defaults ---------------------------------------
    scene.render.engine = "CYCLES"
    scene.cycles.samples = PREVIEW_SETTINGS["stills"]["samples"]
    scene.cycles.use_denoising = True
    scene.cycles.max_bounces = 3
    scene.cycles.transparent_max_bounces = 16
    scene.render.resolution_x = PREVIEW_SETTINGS["stills"]["width"]
    scene.render.resolution_y = PREVIEW_SETTINGS["stills"]["height"]
    scene.render.resolution_percentage = 100
    scene.render.image_settings.file_format = "PNG"
    scene.render.image_settings.color_mode = "RGB"
    scene.render.image_settings.color_depth = "8"
    scene.render.film_transparent = False
    scene.render.fps = PREVIEW_SETTINGS["animation"]["fps"]
    scene.frame_start = 0
    scene.frame_end = PREVIEW_SETTINGS["animation"]["frames"] - 1
    scene.frame_set(0)
    scene.view_settings.view_transform = PREVIEW_SETTINGS["view_transform"]
    scene.view_settings.look = PREVIEW_SETTINGS["look"]
    scene.view_settings.exposure = PREVIEW_SETTINGS["exposure_ev"]
    scene.view_settings.gamma = 1.0

    scene.world.use_nodes = True
    world_bg = scene.world.node_tree.nodes.get("Background")
    if world_bg is None:
        raise RuntimeError("World Background node missing")
    world_bg.inputs[0].default_value = (*PREVIEW_SETTINGS["dark_world_color"], 1.0)
    world_bg.inputs[1].default_value = 1.0

    # compositor: one Fog Glow node, settings from the same target table
    old_tree = bpy.data.node_groups.get("XSWL_F36_Bloom")
    if old_tree:
        if scene.compositing_node_group == old_tree:
            scene.compositing_node_group = None
        bpy.data.node_groups.remove(old_tree)
    comp = bpy.data.node_groups.new("XSWL_F36_Bloom", "CompositorNodeTree")
    scene.compositing_node_group = comp
    comp.interface.new_socket(name="Image", in_out="OUTPUT", socket_type="NodeSocketColor")
    render_layers = comp.nodes.new("CompositorNodeRLayers")
    render_layers.name = "Render Layers"
    render_layers.location = (-320, 0)
    glow = comp.nodes.new("CompositorNodeGlare")
    glow.name = "Bloom"
    glow.label = "Bloom (Fog Glow; Size = bloom width)"
    glow.location = (-40, 0)
    glow.inputs["Type"].default_value = PREVIEW_SETTINGS["bloom"]["type"]
    glow.inputs["Quality"].default_value = PREVIEW_SETTINGS["bloom"]["quality"]
    glow.inputs["Threshold"].default_value = PREVIEW_SETTINGS["bloom"]["threshold"]
    glow.inputs["Strength"].default_value = PREVIEW_SETTINGS["bloom"]["strength"]
    glow.inputs["Size"].default_value = PREVIEW_SETTINGS["bloom"]["size"]
    comp_out = comp.nodes.new("NodeGroupOutput")
    comp_out.location = (260, 0)
    comp.links.new(render_layers.outputs["Image"], glow.inputs["Image"])
    comp.links.new(glow.outputs["Image"], comp_out.inputs["Image"])

    scene.camera = bpy.data.objects.get("side") or scene.camera

    # documentation inside the editable blend
    text = bpy.data.texts.get("XSWL_F36_README")
    if text:
        bpy.data.texts.remove(text)
    text = bpy.data.texts.new("XSWL_F36_README")
    text.write(
        "F36-H1 / 01_XSWL candidate materials (Blender 5.2, Cycles).\n"
        "Mesh, UV, origin, +X, 160 m segment and 4-slot order are unchanged.\n\n"
        "Global controls: material node group XSWL_Controls\n"
        "  Brightness  = 1.00 (multiplies all four emission strengths)\n"
        "  Fade        = 1.00 (1 = beam, 0 = fully transparent; animate this for decay)\n"
        "  HaloOpacity = 1.00 (0 = Halo off / M_Hidden equivalent)\n\n"
        "Slot targets (linear RGB):\n"
        "  0 Core   EmissiveGain 3.40; Facing ramp near-white center -> blue rim\n"
        "  1 Halo   EmissiveGain 2.20; OpacityGain 3.20; Tint (0.04,0.28,1.00)\n"
        "  2 Spring EmissiveGain 2.35; Tint (0.95,0.012,0.022);\n"
        "           WhiteTint (1.0,0.48,0.32); pulse power 8; 8 turns\n"
        "  3 Arc    EmissiveGain 2.00; Facing ramp blue-white; 3% UV end taper\n\n"
        "All four slots are unlit additive emission (no metallic/specular PBR).\n"
        "Preview: exposure -0.5 EV, AgX Medium High Contrast, Bloom Fog Glow\n"
        "  size 0.80, strength 0.90, threshold 0.85 (compositor group XSWL_F36_Bloom).\n"
        "Target runtime overrides to cancel: slot 0 MI_XSWL_CoreBlueStock,\n"
        "slot 1 M_Hidden (except Halo-off), slot 2 MI_XSWL_CoreRed_Stock /\n"
        "MI_TLS_01_Beam4 parity switch, slot 3 MI_TLS_01_Beam4.\n"
        "Actual UE material build, cooking and in-game validation were not done.\n"
    )

    # ---- reports ---------------------------------------------------------
    report = {
        "task": "F36-H1-01_XSWL",
        "date": "2026-12-18",
        "status": "offline Blender/Cycles material candidate; no UE build, no cook, no in-game validation",
        "units": {
            "blender": "1 BU = 1 m",
            "unreal": "1 BU = 100 cm; segment length 160 BU = 16000 cm",
        },
        "geometry": geometry,
        "global_controls": GLOBAL,
        "slots": [
            {
                "index": 0,
                "slot": "Core",
                "blender_material": "Core",
                "ue_blend_mode": "Additive",
                "ue_shading_model": "Unlit",
                "target": {
                    "EmissiveGain": TARGET["Core"]["EmissiveGain"],
                    "FacingProfile": [
                        {"position": pos, "linear_rgb": list(col)} for pos, col in CORE_STOPS
                    ],
                },
                "ue_graph": "Emissive = CoreProfile(saturate(Fresnel)) * EmissiveGain * Brightness * Fade",
                "current_f36_override": "MI_XSWL_CoreBlueStock",
                "action": "cancel this override for the candidate",
            },
            {
                "index": 1,
                "slot": "Halo",
                "blender_material": "Halo",
                "ue_blend_mode": "Additive",
                "ue_shading_model": "Unlit",
                "target": {
                    "EmissiveGain": TARGET["Halo"]["EmissiveGain"],
                    "OpacityGain": TARGET["Halo"]["OpacityGain"],
                    "Tint_linear_rgb": list(TARGET["Halo"]["Tint"]),
                    "HaloOpacity": GLOBAL["HaloOpacity"],
                },
                "ue_graph": "Band = Fresnel * (1 - Fresnel); Emissive = Tint * EmissiveGain * Band * OpacityGain * Brightness * Fade * HaloOpacity",
                "current_f36_override": "M_Hidden",
                "action": "cancel M_Hidden to enable Halo; keep M_Hidden (or HaloOpacity=0) only for the Halo-off variant",
            },
            {
                "index": 2,
                "slot": "Spring",
                "blender_material": "Spring",
                "ue_blend_mode": "Additive",
                "ue_shading_model": "Unlit",
                "target": {
                    "EmissiveGain": TARGET["Spring"]["EmissiveGain"],
                    "Tint_linear_rgb": list(TARGET["Spring"]["Tint"]),
                    "WhiteTint_linear_rgb": list(TARGET["Spring"]["WhiteTint"]),
                    "WhitePulsePower": TARGET["Spring"]["WhitePulsePower"],
                    "WhitePulseOffsetCycles": TARGET["Spring"]["WhitePulseOffsetCycles"],
                    "Turns": TARGET["Spring"]["Turns"],
                    "TubeShadeAmount": TARGET["Spring"]["TubeShadeAmount"],
                },
                "ue_graph": "Pulse = (0.5 + 0.5*cos((U*8 - 0.15)*2*pi))^8; Color = lerp(Tint, WhiteTint, Pulse); Emissive = Color * EmissiveGain * Brightness * Fade * (1 - 0.35*Fresnel)",
                "current_f36_override": "odd segments MI_XSWL_CoreRed_Stock; even segments MI_TLS_01_Beam4",
                "action": "cancel both and remove the odd/even material switch; apply one Spring material to every segment",
            },
            {
                "index": 3,
                "slot": "Arc",
                "blender_material": "Arc",
                "ue_blend_mode": "Additive",
                "ue_shading_model": "Unlit",
                "target": {
                    "EmissiveGain": TARGET["Arc"]["EmissiveGain"],
                    "FacingProfile": [
                        {"position": pos, "linear_rgb": list(col)} for pos, col in ARC_STOPS
                    ],
                    "EndFadeUV": TARGET["Arc"]["EndFadeUV"],
                },
                "ue_graph": "Emissive = ArcProfile(saturate(Fresnel)) * EmissiveGain * Brightness * Fade * smoothstep(0,0.03,U) * smoothstep(0,0.03,1-U)",
                "current_f36_override": "MI_TLS_01_Beam4",
                "action": "cancel this override for the candidate",
            },
        ],
        "runtime_overrides_to_cancel": [
            {"slot": 0, "override": "MI_XSWL_CoreBlueStock", "what": "full slot override"},
            {"slot": 1, "override": "M_Hidden", "what": "full slot override; except for the Halo-off variant"},
            {"slot": 2, "override": "MI_XSWL_CoreRed_Stock / MI_TLS_01_Beam4", "what": "odd/even segment switch and both slot overrides"},
            {"slot": 3, "override": "MI_TLS_01_Beam4", "what": "full slot override"},
        ],
        "halo_off": {
            "how": "Set XSWL_Controls.HaloOpacity = 0 (Blender) or scale Halo emission by 0 (UE); equivalently keep M_Hidden on slot 1.",
            "effect": "Removes the additive cyan-white outer halo; the core becomes a thinner, crisper white-cyan line; Spring and Arc are unchanged.",
            "preview_files": [
                "preview/halo_off_dark_side.png",
                "preview/halo_off_dark_oblique.png",
                "preview/halo_off_day_side.png",
                "preview/halo_off_day_oblique.png",
            ],
        },
        "overrides_note": "No Lua may be changed by this art task. The main project owns the override switch, material application, and destruction.",
        "preview": PREVIEW_SETTINGS,
        "ue_validation": "not performed; input/Content historical assets and reference UE PNGs were not used as candidate output",
        "source_files": {
            "reference_blend_sha256": sha256_file(source),
            "reference_fbx_sha256": sha256_file(REFERENCE_FBX) if REFERENCE_FBX.exists() else None,
        },
        "two_segment_join": {
            "seam_x_blender": 160.0,
            "seam_x_cm": 16000.0,
            "object_b_location_x": 160.0,
            "gap_blender": 0.0,
            "slot_material_identity": "same linked mesh, same slots, same materials on both segments",
            "spring_periodicity": "U*8 cycles per segment: value at U=1 equals value at U=0",
            "arc_note": "Original arc geometry is non-periodic at segment ends; Arc material adds a 3% UV soft taper at both ends. Core/Halo/Spring are geometrically and materially continuous at the seam.",
        },
    }
    (HERE / "material_targets.json").write_text(
        json.dumps(report, indent=2, ensure_ascii=False) + "\n", encoding="utf-8"
    )
    (HERE / "preview_settings.json").write_text(
        json.dumps(PREVIEW_SETTINGS, indent=2, ensure_ascii=False) + "\n", encoding="utf-8"
    )

    # UE parameter reference as CSV (linear RGB values, same table as report)
    rows = [
        ["Slot", "Blender material", "UE blend", "UE shading", "Parameter", "Type", "Target", "Notes"],
        ["global", "XSWL_Controls", "Additive", "Unlit", "Brightness", "Scalar", f"{GLOBAL['Brightness']:.2f}", "multiplies all four emission strengths"],
        ["global", "XSWL_Controls", "Additive", "Unlit", "Fade", "Scalar", f"{GLOBAL['Fade']:.2f}", "1 = beam, 0 = fully transparent; drive for decay"],
        ["global", "XSWL_Controls", "Additive", "Unlit", "HaloOpacity", "Scalar", f"{GLOBAL['HaloOpacity']:.2f}", "0 = Halo off / M_Hidden equivalent"],
    ]
    rows += [
        ["0", "Core", "Additive", "Unlit", "EmissiveGain", "Scalar", f"{TARGET['Core']['EmissiveGain']:.2f}", "Facing-driven 5-stop ramp"],
        *[
            ["0", "Core", "Additive", "Unlit", f"CoreStop{i}", "Vector3 linear", f"({c[0]:.3f}, {c[1]:.3f}, {c[2]:.3f})", f"Facing {p:.2f}"]
            for i, (p, c) in enumerate(CORE_STOPS)
        ],
        ["1", "Halo", "Additive", "Unlit", "EmissiveGain", "Scalar", f"{TARGET['Halo']['EmissiveGain']:.2f}", ""],
        ["1", "Halo", "Additive", "Unlit", "OpacityGain", "Scalar", f"{TARGET['Halo']['OpacityGain']:.2f}", "multiplies Fresnel*(1-Fresnel)"],
        ["1", "Halo", "Additive", "Unlit", "Tint", "Vector3 linear", f"({TARGET['Halo']['Tint'][0]:.3f}, {TARGET['Halo']['Tint'][1]:.3f}, {TARGET['Halo']['Tint'][2]:.3f})", ""],
        ["2", "Spring", "Additive", "Unlit", "EmissiveGain", "Scalar", f"{TARGET['Spring']['EmissiveGain']:.2f}", ""],
        ["2", "Spring", "Additive", "Unlit", "Tint", "Vector3 linear", f"({TARGET['Spring']['Tint'][0]:.3f}, {TARGET['Spring']['Tint'][1]:.3f}, {TARGET['Spring']['Tint'][2]:.3f})", "red body"],
        ["2", "Spring", "Additive", "Unlit", "WhiteTint", "Vector3 linear", f"({TARGET['Spring']['WhiteTint'][0]:.3f}, {TARGET['Spring']['WhiteTint'][1]:.3f}, {TARGET['Spring']['WhiteTint'][2]:.3f})", "warm white highlight"],
        ["2", "Spring", "Additive", "Unlit", "WhitePulsePower", "Scalar", f"{TARGET['Spring']['WhitePulsePower']:.2f}", "power on cosine pulse"],
        ["2", "Spring", "Additive", "Unlit", "WhitePulseOffsetCycles", "Scalar", f"{TARGET['Spring']['WhitePulseOffsetCycles']:.2f}", "subtract from U*8"],
        ["2", "Spring", "Additive", "Unlit", "Turns", "Scalar", f"{TARGET['Spring']['Turns']:.2f}", "eight helix turns"],
        ["2", "Spring", "Additive", "Unlit", "TubeShadeAmount", "Scalar", f"{TARGET['Spring']['TubeShadeAmount']:.2f}", "brightness multiplier 1 - 0.35*Fresnel"],
        ["3", "Arc", "Additive", "Unlit", "EmissiveGain", "Scalar", f"{TARGET['Arc']['EmissiveGain']:.2f}", ""],
        *[
            ["3", "Arc", "Additive", "Unlit", f"ArcStop{i}", "Vector3 linear", f"({c[0]:.3f}, {c[1]:.3f}, {c[2]:.3f})", f"Facing {p:.2f}"]
            for i, (p, c) in enumerate(ARC_STOPS)
        ],
        ["3", "Arc", "Additive", "Unlit", "EndFadeUV", "Scalar", f"{TARGET['Arc']['EndFadeUV']:.2f}", "smoothstep end taper on U and 1-U"],
    ]
    with (HERE / "ue_material_parameters.csv").open("w", newline="", encoding="utf-8-sig") as fh:
        csv.writer(fh).writerows(rows)

    # save candidate blend
    bpy.context.preferences.filepaths.save_version = 0
    bpy.ops.wm.save_as_mainfile(filepath=str(OUTPUT_BLEND), check_existing=False)
    print("XSWL_F36_MATERIALS_OK", OUTPUT_BLEND)
    print("GEOMETRY", json.dumps(geometry, ensure_ascii=False))
    print("MESH_SIGNATURE", before_mesh["signature_sha256"])


if __name__ == "__main__":
    main()
