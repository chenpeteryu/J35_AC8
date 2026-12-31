"""Bake the approved closure into a separate J-35 Blender animation asset."""
from pathlib import Path
import math

import bpy

scene = bpy.context.scene
nodes = [bpy.data.objects[name] for name in ("WT blister", "WT blister1", "WT blister2")]
samples = []
for frame in range(1, 102):
    fraction = (frame - 1) / 100
    source_frame = 101 - 100 * fraction
    whole = math.floor(source_frame)
    scene.frame_set(whole, subframe=source_frame - whole)
    samples.append([node.matrix_basis.copy() for node in nodes])
for node in nodes:
    node.animation_data_clear()
    node.rotation_mode = "QUATERNION"
    previous = None
    for frame, poses in enumerate(samples, 1):
        location, rotation, scale = poses[nodes.index(node)].decompose()
        if previous is not None and rotation.dot(previous) < 0:
            rotation.negate()
        previous = rotation.copy()
        node.location, node.rotation_quaternion, node.scale = location, rotation, scale
        for channel in ("location", "rotation_quaternion", "scale"):
            node.keyframe_insert(data_path=channel, frame=frame)
    action = node.animation_data.action
    action.name = f"r126F25 {node.name} closure"
    slot = node.animation_data.action_slot
    for layer in action.layers:
        for strip in layer.strips:
            for curve in strip.channelbag(slot).fcurves:
                for key in curve.keyframe_points:
                    key.interpolation = "LINEAR"

for frame, poses in enumerate(samples, 1):
    scene.frame_set(frame)
    for node, pose in zip(nodes, poses):
        error = max(abs(a - b) for actual, expected in zip(node.matrix_basis, pose)
                    for a, b in zip(actual, expected))
        assert error < 1e-5, (frame, node.name, error)

scene.frame_set(1)
scene["Canopy closure"] = "r126F25 101 to 1"
bpy.context.preferences.filepaths.save_version = 0
bpy.ops.wm.save_as_mainfile(filepath=str(Path(__file__).resolve().with_name("J35-Canopy-r126F25.blend")))
print("Verified all 101 frames for all three canopy transforms")

