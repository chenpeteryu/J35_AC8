"""Generate the original XSWL beam geometry and export it from Blender."""
import math
import random
from pathlib import Path

import bpy
from mathutils import Matrix, Vector

ROOT = Path(__file__).resolve().parents[1]
LENGTH = 160.0
PALETTE = {
    "Core": ((0.010, 0.15, 1.0), 7.0, 1.0),
    "Halo": ((0.63, 0.83, 1.0), 2.4, 0.48),
    "Spring": ((1.0, 0.027, 0.055), 4.0, 1.0),
    "Arc": ((0.78, 0.91, 1.0), 5.0, 1.0),
}
rng = random.Random(352026)
vertices, faces, slots, vertex_v = [], [], [], []


def tube(points, radii, slot, sides):
    first = len(vertices)
    for i, (point, radius) in enumerate(zip(points, radii)):
        tangent = (points[min(i+1, len(points)-1)] - points[max(0, i-1)]).normalized()
        n = tangent.cross(Vector((0, 0, 1))).normalized()
        b = tangent.cross(n)
        for j in range(sides):
            angle = math.tau * j / sides
            vertex = point + radius * (math.cos(angle) * n + math.sin(angle) * b)
            vertex.x = min(LENGTH, max(0.0, vertex.x))
            vertices.append(vertex)
            vertex_v.append(j / sides)
    for i in range(len(points)-1):
        for j in range(sides):
            a = first + i * sides + j
            b = first + i * sides + (j+1) % sides
            faces.append((a, b, b+sides, a+sides))
            slots.append(slot)


axis = [Vector((0, 0, 0)), Vector((LENGTH, 0, 0))]
tube(axis, [0.19, 0.19], 0, 32)
tube(axis, [0.47, 0.47], 1, 48)
spring = []
for i in range(561):
    t = i / 560
    angle = math.tau * 8 * t
    spring.append(Vector((LENGTH*t, 3.7*math.cos(angle), 3.7*math.sin(angle))))
tube(spring, [0.073] * len(spring), 2, 8)

for arm in range(3):
    path, radii = [], []
    phase = math.tau * arm / 3
    for i in range(99):
        t = i / 98
        angle = phase + math.tau * 0.82 * t + 0.35 * math.sin(t*19 + phase)
        width = 1.2 + 3.7 * abs(math.sin(t*8.6 + phase)) + rng.uniform(-0.38, 0.38)
        x = t * LENGTH + (rng.uniform(-0.54, 0.54) if 0 < i < 98 else 0)
        path.append(Vector((x, width*math.cos(angle) + rng.uniform(-0.66, 0.66),
                            width*math.sin(angle) + rng.uniform(-0.66, 0.66))))
        radii.append(rng.uniform(0.055, 0.095))
    tube(path, radii, 3, 8)
    for start in sorted(rng.sample(range(3, 93), 11)):
        point = path[start]
        radial = Vector((0, point.y, point.z)).normalized()
        lateral = Vector((0, -radial.z, radial.y))
        steps = rng.randint(4, 8)
        direction = rng.choice((-1, 1))
        branch = [point]
        for i in range(1, steps+1):
            branch.append(point + Vector((direction*i*rng.uniform(0.72, 0.94), 0, 0))
                          + radial*(i*0.22 + rng.uniform(-0.35, 0.35))
                          + lateral*rng.uniform(-0.60, 0.60))
        tube(branch, [0.058*(1-i/steps) + 0.012 for i in range(steps+1)], 3, 6)

bpy.ops.object.select_all(action="SELECT")
bpy.ops.object.delete(use_global=False)
mesh = bpy.data.meshes.new("SM_XSWL_ElectricBeam")
mesh.from_pydata(vertices, [], faces)
assert not mesh.validate()
mesh.update()
obj = bpy.data.objects.new(mesh.name, mesh)
bpy.context.collection.objects.link(obj)
uv = mesh.uv_layers.new(name="BeamUV")
for poly, slot in zip(mesh.polygons, slots):
    poly.use_smooth = True
    indices = [mesh.loops[loop].vertex_index for loop in poly.loop_indices]
    seam = max(vertex_v[i] for i in indices) > 0.8 and min(vertex_v[i] for i in indices) == 0
    for loop in poly.loop_indices:
        index = mesh.loops[loop].vertex_index
        v = 1.0 if seam and vertex_v[index] == 0 else vertex_v[index]
        uv.data[loop].uv = (vertices[index].x / LENGTH, v)

for key in PALETTE:
    mesh.materials.append(bpy.data.materials.new(key))
for poly, slot in zip(mesh.polygons, slots):
    poly.material_index = slot
bpy.context.view_layer.objects.active = obj
obj.select_set(True)
bpy.ops.export_scene.fbx(filepath=str(ROOT / "source/SM_XSWL_ElectricBeam.fbx"),
                          use_selection=True, object_types={"MESH"}, add_leaf_bones=False,
                          axis_forward="-Y", axis_up="Z")

# The preview uses the same mesh and optical profiles as the UE material.
for mat, (rgb, gain, opacity) in zip(mesh.materials, PALETTE.values()):
    mat.use_nodes = True
    tree = mat.node_tree
    tree.nodes.clear()
    new, link = tree.nodes.new, tree.links.new
    out = new("ShaderNodeOutputMaterial")
    emission = new("ShaderNodeEmission")
    emission.inputs["Strength"].default_value = gain
    emission.inputs["Color"].default_value = (*rgb, 1)
    link(emission.outputs[0], out.inputs[0])
    if mat.name == "Spring":
        def math_node(op, source, value):
            node = new("ShaderNodeMath")
            node.operation = op
            link(source, node.inputs[0])
            node.inputs[1].default_value = value
            return node.outputs[0]
        uv_coords = new("ShaderNodeTexCoord")
        separate = new("ShaderNodeSeparateXYZ")
        link(uv_coords.outputs["UV"], separate.inputs[0])
        wave = math_node("MULTIPLY", separate.outputs[0], 8*math.tau)
        wave = math_node("COSINE", wave, 0)
        wave = math_node("MULTIPLY", wave, 0.5)
        wave = math_node("ADD", wave, 0.5)
        wave = math_node("POWER", wave, 2.5)
        mix = new("ShaderNodeMixRGB")
        mix.inputs[1].default_value = (*rgb, 1)
        mix.inputs[2].default_value = (1, 0.86, 0.83, 1)
        link(wave, mix.inputs[0])
        link(mix.outputs[0], emission.inputs["Color"])
    if mat.name == "Halo":
        facing = new("ShaderNodeLayerWeight")
        fade = new("ShaderNodeValToRGB")
        stops = fade.color_ramp.elements
        for at, value in [(0.0, 0.02), (0.50, opacity), (0.82, 0.18), (1.0, 0.0)]:
            element = stops[0] if at == 0 else stops[-1] if at == 1 else stops.new(at)
            element.position = at
            element.color = (value, value, value, 1)
        link(facing.outputs["Facing"], fade.inputs[0])
        blend = new("ShaderNodeMixShader")
        link(fade.outputs[0], blend.inputs[0])
        link(new("ShaderNodeBsdfTransparent").outputs[0], blend.inputs[1])
        link(emission.outputs[0], blend.inputs[2])
        link(blend.outputs[0], out.inputs[0])

scene = bpy.context.scene
scene.render.engine = "CYCLES"
scene.cycles.samples = 12
scene.world.use_nodes = True
scene.world.node_tree.nodes.get("Background").inputs[0].default_value = (0.018, 0.029, 0.050, 1)
scene.view_settings.view_transform = "AgX"
scene.render.resolution_x = 1720
scene.render.resolution_y = 360
scene.render.resolution_percentage = 100
tree = bpy.data.node_groups.new("Beam Bloom", "CompositorNodeTree")
scene.compositing_node_group = tree
tree.interface.new_socket(name="Image", in_out="OUTPUT", socket_type="NodeSocketColor")
layer = tree.nodes.new("CompositorNodeRLayers")
glow = tree.nodes.new("CompositorNodeGlare")
glow.inputs["Type"].default_value = "Fog Glow"
glow.inputs["Threshold"].default_value = 0.75
glow.inputs["Strength"].default_value = 0.55
output = tree.nodes.new("NodeGroupOutput")
tree.links.new(layer.outputs["Image"], glow.inputs["Image"])
tree.links.new(glow.outputs["Image"], output.inputs["Image"])

for name, offset in [("side", (0, -180, 0)), ("oblique", (-105, -130, 103)),
                     ("rolled", (0, 0, 180))]:
    camera = bpy.data.objects.new(name, bpy.data.cameras.new(name))
    bpy.context.collection.objects.link(camera)
    target = Vector((LENGTH/2, 0, 0))
    camera.location = target + Vector(offset)
    back = (camera.location - target).normalized()
    axis = Vector((1, 0, 0))
    right = (axis - axis.dot(back) * back).normalized()
    up = back.cross(right)
    camera.rotation_euler = Matrix((right, up, back)).transposed().to_euler()
    camera.data.type = "ORTHO"
    camera.data.ortho_scale = 175 if name != "oblique" else 153
    scene.camera = camera
    scene.render.filepath = str(ROOT / "preview" / f"{name}.png")
    bpy.ops.render.render(write_still=True)
scene.camera = bpy.data.objects["side"]
bpy.ops.wm.save_as_mainfile(filepath=str(ROOT / "source/XSWL_ElectricBeam.blend"))




