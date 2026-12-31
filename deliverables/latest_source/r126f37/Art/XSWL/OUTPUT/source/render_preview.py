"""F36-H1 / 01_XSWL — render all candidate previews from OUTPUT/source.

Run with Blender 5.2 (background):
    blender.exe -b --factory-startup --disable-autoexec -t 4 \
        --python-exit-code 1 -P OUTPUT/source/render_preview.py

All images are Blender/Cycles offline previews.  No UE capture and no game
screenshot is produced here.
"""
from __future__ import annotations

import json
import math
import shutil
import time
from pathlib import Path

import bpy
from mathutils import Matrix, Vector

HERE = Path(__file__).resolve().parent
OUT = HERE.parent
PREVIEW = OUT / "preview"
PACKAGE = OUT.parent
WORK = PACKAGE / "work" / "preview_cache"
FRAMES = WORK / "decay_frames"
BLEND = HERE / "XSWL_ElectricBeam_F36-H1.blend"
SETTINGS = json.loads((HERE / "preview_settings.json").read_text(encoding="utf-8"))


# --------------------------------------------------------------------------
# scene helpers
# --------------------------------------------------------------------------
def configure_scene(scene, width, height, samples):
    scene.render.engine = "CYCLES"
    scene.cycles.samples = samples
    scene.cycles.use_denoising = True
    scene.cycles.max_bounces = 3
    scene.cycles.transparent_max_bounces = 16
    scene.render.resolution_x = int(width)
    scene.render.resolution_y = int(height)
    scene.render.resolution_percentage = 100
    scene.render.image_settings.file_format = "PNG"
    scene.render.image_settings.color_mode = "RGB"
    scene.render.image_settings.color_depth = "8"
    scene.render.film_transparent = False
    scene.render.use_compositing = True
    scene.view_settings.view_transform = SETTINGS["view_transform"]
    scene.view_settings.look = SETTINGS["look"]
    scene.view_settings.exposure = SETTINGS["exposure_ev"]
    scene.view_settings.gamma = 1.0


def apply_bloom(scene):
    comp = scene.compositing_node_group
    if comp is None:
        raise RuntimeError("Candidate blend has no compositor node group")
    glow = comp.nodes.get("Bloom")
    if glow is None:
        raise RuntimeError("Bloom node missing")
    glow.inputs["Type"].default_value = SETTINGS["bloom"]["type"]
    glow.inputs["Quality"].default_value = SETTINGS["bloom"]["quality"]
    glow.inputs["Threshold"].default_value = SETTINGS["bloom"]["threshold"]
    glow.inputs["Strength"].default_value = SETTINGS["bloom"]["strength"]
    glow.inputs["Size"].default_value = SETTINGS["bloom"]["size"]


def set_control(controls, name, value):
    controls.nodes[name].outputs[0].default_value = float(value)


def dark_world(scene):
    bg = scene.world.node_tree.nodes.get("Background")
    bg.inputs[0].default_value = (*SETTINGS["dark_world_color"], 1.0)
    bg.inputs[1].default_value = 1.0


# --------------------------------------------------------------------------
# day backdrop (camera-facing emissive plane; same exposure as dark shots)
# --------------------------------------------------------------------------
def make_sky(scene):
    mesh = bpy.data.meshes.new("SkyBackdropMesh")
    mesh.from_pydata(
        [(-300, -180, 0), (300, -180, 0), (300, 180, 0), (-300, 180, 0)],
        [],
        [(0, 1, 2, 3)],
    )
    mesh.update()
    plane = bpy.data.objects.new("Sky Backdrop", mesh)
    scene.collection.objects.link(plane)
    plane.visible_shadow = False
    plane.visible_diffuse = False
    plane.visible_glossy = False

    mat = bpy.data.materials.new("Sky Backdrop")
    mat.use_nodes = True
    tree = mat.node_tree
    tree.nodes.clear()
    out = tree.nodes.new("ShaderNodeOutputMaterial")
    out.location = (600, 0)
    coords = tree.nodes.new("ShaderNodeTexCoord")
    coords.location = (-1000, 80)
    separate = tree.nodes.new("ShaderNodeSeparateXYZ")
    separate.location = (-820, 80)
    tree.links.new(coords.outputs["Generated"], separate.inputs[0])

    ramp = tree.nodes.new("ShaderNodeValToRGB")
    ramp.name = "SkyGradient"
    ramp.location = (-560, 160)
    cr = ramp.color_ramp
    cr.interpolation = "EASE"
    spec = SETTINGS["day_backdrop"]
    cr.elements[0].position = 0.0
    cr.elements[0].color = (*spec["horizon"], 1.0)
    cr.elements[1].position = 1.0
    cr.elements[1].color = (*spec["top"], 1.0)
    mid = cr.elements.new(0.5)
    mid.color = (*spec["mid"], 1.0)
    tree.links.new(separate.outputs["Y"], ramp.inputs[0])

    mapping = tree.nodes.new("ShaderNodeMapping")
    mapping.location = (-820, -260)
    mapping.inputs["Scale"].default_value = (4.2, 2.8, 1.0)
    tree.links.new(coords.outputs["Generated"], mapping.inputs["Vector"])
    noise = tree.nodes.new("ShaderNodeTexNoise")
    noise.location = (-600, -260)
    noise.inputs["Scale"].default_value = 1.0
    noise.inputs["Detail"].default_value = 4.0
    noise.inputs["Roughness"].default_value = 0.55
    noise.inputs["Distortion"].default_value = 0.2
    tree.links.new(mapping.outputs[0], noise.inputs["Vector"])
    cloud_ramp = tree.nodes.new("ShaderNodeValToRGB")
    cloud_ramp.location = (-360, -260)
    cc = cloud_ramp.color_ramp
    cc.elements[0].position = 0.52
    cc.elements[0].color = (0.0, 0.0, 0.0, 1.0)
    cc.elements[1].position = 0.70
    cc.elements[1].color = (1.0, 1.0, 1.0, 1.0)
    tree.links.new(noise.outputs["Fac"], cloud_ramp.inputs[0])
    cloud_factor = tree.nodes.new("ShaderNodeMath")
    cloud_factor.operation = "MULTIPLY"
    cloud_factor.location = (-100, -260)
    cloud_factor.inputs[1].default_value = spec["cloud_amount"]
    tree.links.new(cloud_ramp.outputs["Color"], cloud_factor.inputs[0])
    mix = tree.nodes.new("ShaderNodeMixRGB")
    mix.blend_type = "MIX"
    mix.location = (120, 80)
    mix.inputs[2].default_value = (*spec["cloud"], 1.0)
    tree.links.new(cloud_factor.outputs[0], mix.inputs[0])
    tree.links.new(ramp.outputs["Color"], mix.inputs[1])
    emit = tree.nodes.new("ShaderNodeEmission")
    emit.location = (360, 0)
    emit.inputs["Strength"].default_value = 1.0
    tree.links.new(mix.outputs[0], emit.inputs["Color"])
    tree.links.new(emit.outputs[0], out.inputs["Surface"])
    plane.data.materials.append(mat)
    plane.hide_render = True
    return plane


def place_sky(plane, camera, target):
    cam_quat = camera.matrix_world.to_quaternion()
    forward = cam_quat @ Vector((0.0, 0.0, -1.0))
    plane.matrix_world = (
        Matrix.Translation(Vector(target) + forward * 260.0)
        @ cam_quat.to_matrix().to_4x4()
    )
    plane.hide_render = False


# --------------------------------------------------------------------------
# camera helper for the two-segment views
# --------------------------------------------------------------------------
def make_camera(scene, name, target, offset, ortho_scale):
    data = bpy.data.cameras.new(name)
    camera = bpy.data.objects.new(name, data)
    scene.collection.objects.link(camera)
    camera.location = Vector(target) + Vector(offset)
    back = (camera.location - Vector(target)).normalized()
    axis = Vector((1.0, 0.0, 0.0))
    right = axis - axis.dot(back) * back
    if right.length < 1e-5:
        right = Vector((0.0, 1.0, 0.0))
    right.normalize()
    up = back.cross(right)
    camera.rotation_euler = Matrix((right, up, back)).transposed().to_euler()
    data.type = "ORTHO"
    data.ortho_scale = ortho_scale
    return camera


# --------------------------------------------------------------------------
# main
# --------------------------------------------------------------------------
def main():
    started = time.time()
    if not BLEND.is_file():
        raise FileNotFoundError(BLEND)
    PREVIEW.mkdir(parents=True, exist_ok=True)
    FRAMES.mkdir(parents=True, exist_ok=True)

    bpy.ops.wm.open_mainfile(filepath=str(BLEND), load_ui=False)
    scene = bpy.context.scene
    beam = bpy.data.objects.get("SM_XSWL_ElectricBeam")
    if beam is None:
        raise RuntimeError("SM_XSWL_ElectricBeam not found in candidate blend")
    controls = bpy.data.node_groups.get("XSWL_Controls")
    if controls is None:
        raise RuntimeError("XSWL_Controls node group missing")
    cameras = {
        name: bpy.data.objects[name]
        for name in ("side", "oblique", "rolled")
    }
    configure_scene(scene, SETTINGS["stills"]["width"], SETTINGS["stills"]["height"],
                    SETTINGS["stills"]["samples"])
    apply_bloom(scene)
    dark_world(scene)
    scene.frame_set(0)
    set_control(controls, "Brightness", SETTINGS["brightness"])
    set_control(controls, "Fade", 1.0)
    set_control(controls, "HaloOpacity", SETTINGS["halo_opacity"])

    sky = make_sky(scene)

    # ---- still views -----------------------------------------------------
    still_jobs = [
        ("dark_side", "side", False, 1.0),
        ("dark_oblique", "oblique", False, 1.0),
        ("day_side", "side", True, 1.0),
        ("day_oblique", "oblique", True, 1.0),
        ("halo_off_dark_side", "side", False, 0.0),
        ("halo_off_dark_oblique", "oblique", False, 0.0),
        ("halo_off_day_side", "side", True, 0.0),
        ("halo_off_day_oblique", "oblique", True, 0.0),
    ]
    for name, cam_name, day, halo_opacity in still_jobs:
        scene.camera = cameras[cam_name]
        set_control(controls, "HaloOpacity", halo_opacity)
        set_control(controls, "Fade", 1.0)
        set_control(controls, "Brightness", SETTINGS["brightness"])
        if day:
            place_sky(sky, cameras[cam_name], (80.0, 0.0, 0.0))
        else:
            sky.hide_render = True
            dark_world(scene)
        scene.render.filepath = str(PREVIEW / f"{name}.png")
        bpy.ops.render.render(write_still=True)
        print("XSWL_F36_RENDERED", name)
    set_control(controls, "HaloOpacity", SETTINGS["halo_opacity"])

    # ---- two-segment head-to-tail join ----------------------------------
    segment2 = bpy.data.objects.new("SM_XSWL_ElectricBeam_segment2", beam.data)
    scene.collection.objects.link(segment2)
    segment2.location = (160.0, 0.0, 0.0)
    seam_gap = (beam.location.x + max(v.co.x for v in beam.data.vertices)) - (
        segment2.location.x + min(v.co.x for v in segment2.data.vertices)
    )
    slot_names_a = [slot.material.name if slot.material else None for slot in beam.material_slots]
    slot_names_b = [slot.material.name if slot.material else None for slot in segment2.material_slots]
    join_check = {
        "seam_x_blender": 160.0,
        "gap_blender": round(seam_gap, 9),
        "same_linked_mesh_data": segment2.data == beam.data,
        "same_material_slot_names": slot_names_a == slot_names_b,
        "spring_phase_u0": math.cos((0.0 * 8.0 - 0.15) * 2.0 * math.pi),
        "spring_phase_u1": math.cos((1.0 * 8.0 - 0.15) * 2.0 * math.pi),
    }

    configure_scene(scene, SETTINGS["join"]["width"], SETTINGS["join"]["height"],
                    SETTINGS["join"]["samples"])
    apply_bloom(scene)
    sky.hide_render = True
    dark_world(scene)
    join_cameras = {
        "join_dark_side": make_camera(
            scene, "join_side", (160.0, 0.0, 0.0), (0.0, -300.0, 0.0),
            SETTINGS["join"]["ortho_side"],
        ),
        "join_dark_oblique": make_camera(
            scene, "join_oblique", (160.0, 0.0, 0.0), (-105.0, -130.0, 103.0),
            SETTINGS["join"]["ortho_oblique"],
        ),
    }
    for name, camera in join_cameras.items():
        scene.camera = camera
        scene.render.filepath = str(PREVIEW / f"{name}.png")
        bpy.ops.render.render(write_still=True)
        print("XSWL_F36_RENDERED", name)

    configure_scene(scene, SETTINGS["join"]["closeup_width"], SETTINGS["join"]["closeup_height"],
                    SETTINGS["join"]["closeup_samples"])
    apply_bloom(scene)
    close_camera = make_camera(
        scene, "join_close", (160.0, 0.0, 0.0), (0.0, -150.0, 0.0),
        SETTINGS["join"]["closeup_ortho"],
    )
    scene.camera = close_camera
    scene.render.filepath = str(PREVIEW / "join_closeup_dark.png")
    bpy.ops.render.render(write_still=True)
    print("XSWL_F36_RENDERED join_closeup_dark")

    # ---- 3 s decay animation --------------------------------------------
    segment2.hide_render = True
    configure_scene(scene, SETTINGS["animation"]["width"], SETTINGS["animation"]["height"],
                    SETTINGS["animation"]["samples"])
    apply_bloom(scene)
    sky.hide_render = True
    dark_world(scene)
    scene.camera = cameras["side"]
    set_control(controls, "HaloOpacity", SETTINGS["halo_opacity"])
    set_control(controls, "Brightness", SETTINGS["brightness"])
    frame_count = int(SETTINGS["animation"]["frames"])
    for frame in range(frame_count):
        p = frame / float(frame_count - 1)
        fade = 1.0 - (p * p * (3.0 - 2.0 * p))  # smoothstep 1 -> 0
        set_control(controls, "Fade", fade)
        scene.frame_set(frame)
        scene.render.filepath = str(FRAMES / f"frame_{frame:04d}.png")
        bpy.ops.render.render(write_still=True)
    shutil.copyfile(FRAMES / "frame_0000.png", PREVIEW / "decay_first.png")
    shutil.copyfile(FRAMES / f"frame_{frame_count - 1:04d}.png", PREVIEW / "decay_last.png")
    print("XSWL_F36_RENDERED decay_frames")

    set_control(controls, "Fade", 1.0)
    scene.frame_set(0)

    # ---- manifest -------------------------------------------------------
    generated = sorted(p.name for p in PREVIEW.glob("*") if p.is_file())
    manifest = {
        "task": "F36-H1-01_XSWL",
        "renderer": f"Blender {bpy.app.version_string} / Cycles (offline, CPU class)",
        "blend": str(BLEND.relative_to(PACKAGE)).replace("\\", "/"),
        "settings": SETTINGS,
        "join_check": join_check,
        "animation": {
            "frames": frame_count,
            "fps": SETTINGS["animation"]["fps"],
            "duration_seconds": frame_count / float(SETTINGS["animation"]["fps"]),
            "curve": "fade = 1 - smoothstep(0, 1, frame/(frames-1))",
            "first_frame": "decay_first.png",
            "last_frame": "decay_last.png",
            "last_frame_expected": "background only (Fade = 0, every slot transparent)",
            "frame_directory": str(FRAMES).replace("\\", "/"),
        },
        "generated_preview_files": generated,
        "status": "offline Cycles previews only; no UE preview and no in-game verification",
        "elapsed_seconds": round(time.time() - started, 1),
    }
    (HERE / "preview_manifest.json").write_text(
        json.dumps(manifest, indent=2, ensure_ascii=False) + "\n", encoding="utf-8"
    )
    print("XSWL_F36_PREVIEW_OK")
    print(json.dumps(join_check, ensure_ascii=False))


if __name__ == "__main__":
    main()
