"""Author F36-H1 / 02_AESM runtime assets inside mesh_cook/Live.uproject (UE 5.4.4).

Creates in /Game/Mods/AESM/FX:
  - T_AESM_Ripple_Radial (Texture2D)
  - M_AESM_Ripple (art-spec, explicit RippleSize/RippleMagnitude)
  - M_AESM_Ripple_Runtime (self-animating via world Time - StartTime; exact r73 envelope)
  - M_AESM_Field_Shell, M_AESM_Field_Ring, MI_AESM_Field_RingA/B
  - SM_AESM_Ripple_Card, SM_AESM_Field_Sphere, SM_AESM_Field_Ring (imported candidate OBJs)
  - BP_AESM_Field (Shell+RingA+RingB components, tags, initial roll/yaw)
  - BP_AESM_Ripple (RippleCard component, tag, -90 yaw so local +Y faces actor +X)

The Blueprints are runtime actor Blueprints with components/materials/tags.
Per-frame animation is driven by the runtime material (ripple envelope, field pulse)
and by the existing Lua adapter (ring spin, billboard spawn, start time, lifetime).
This script is run in the isolated mesh_cook editor commandlet, never in game.
"""
import unreal
import os
import json

NS = "/Game/Mods/AESM/FX"
MESH_NS = NS + "/Meshes"
TEX_NS = NS + "/Textures"
SRC = r"E:\AceCombat Programs\DeepSeek's Workspace\F36-H1-02_AESM\02_AESM\OUTPUT\source\assets"
REPORT = r"E:\AceCombat Programs\DeepSeek's Workspace\F36-H1-02_AESM\02_AESM\work\aesm_integration\ue_author_report.json"

TINT = (0.07227185, 0.80695226, 1.0)
TINT_INNER = (0.15896084, 0.59720179, 1.0)
INK_TINT = (0.00151763, 0.00856813, 0.02217388)
SHELL_TINT = (0.04817182, 0.27467731, 0.47932018)
RING_A_TINT = (0.21223076, 0.81484657, 1.0)
RING_B_TINT = (0.38132601, 0.57758044, 1.0)

# ---------------------------------------------------------------------------
# HLSL (must stay in sync with OUTPUT/source materials; runtime adds envelope)
# ---------------------------------------------------------------------------
RIPPLE_RADIAL = r'''
float span = max(UvRadialSpan, 0.0001);
float r = saturate(UV.y / max(Size * span, 0.0001));
float3 tx = Texture2DSample(Tex, TexSampler, float2(r, 0.5)).rgb;
float core = tx.r;
float glow = tx.g;
float inner = 1.0 - smoothstep(0.40, 0.56, r);
float3 hot = lerp(Tint, TintInner, inner);
float3 col = lerp(InkTint, hot, saturate(core * 1.15 + glow * 0.35));
col *= 0.90 + 0.55 * core;
return col;
'''

RIPPLE_OPACITY = r'''
float span = max(UvRadialSpan, 0.0001);
float r = saturate(UV.y / max(Size * span, 0.0001));
float3 tx = Texture2DSample(Tex, TexSampler, float2(r, 0.5)).rgb;
float m = saturate(Magnitude) * saturate(Pulse) * saturate(Opacity);
float aCore = tx.r * 0.64 * m;
float aGlow = tx.g * 0.10 * m;
float aInk  = tx.b * 0.30 * m;
return 1.0 - (1.0 - aCore) * (1.0 - aGlow) * (1.0 - aInk);
'''

ENVELOPE = r'''
float elapsed = max(Clock - StartTime, 0.0);
float t = saturate(elapsed / 2.5);
float t2 = t * t;
float t3 = t2 * t;
float rawSize = (-2.0 * t3 + 3.0 * t2) + (t3 - t2) * (2.5 * 1.01658165);
float Size = (1.0 + 2.0 * rawSize) / 3.0;
float ec = clamp(elapsed, 0.0, 2.5);
float b = ec / 0.5;
float b2 = b * b;
float b3 = b2 * b;
float magBefore = (-2.0 * b3 + 3.0 * b2) + (b3 - b2) * (-0.5 * 1.20007896);
float c = (ec - 0.5) / 2.0;
float c2 = c * c;
float c3 = c2 * c;
float magAfter = (2.0 * c3 - 3.0 * c2 + 1.0) + (c3 - 2.0 * c2 + c) * (-2.0 * 1.20007813);
float Magnitude = saturate(ec < 0.5 ? magBefore : magAfter);
'''

RIPPLE_RUNTIME_RADIAL = ENVELOPE + r'''
float span = max(UvRadialSpan, 0.0001);
float cardScale = max(SizeScale, 0.0001);
float r = saturate(UV.y / max(Size * span * cardScale, 0.0001));
float3 tx = Texture2DSample(Tex, TexSampler, float2(r, 0.5)).rgb;
float core = tx.r;
float glow = tx.g;
float inner = 1.0 - smoothstep(0.40, 0.56, r);
float3 hot = lerp(Tint, TintInner, inner);
float3 col = lerp(InkTint, hot, saturate(core * 1.15 + glow * 0.35));
col *= 0.90 + 0.55 * core;
return col;
'''

RIPPLE_RUNTIME_OPACITY = ENVELOPE + r'''
float span = max(UvRadialSpan, 0.0001);
float cardScale = max(SizeScale, 0.0001);
float r = saturate(UV.y / max(Size * span * cardScale, 0.0001));
float3 tx = Texture2DSample(Tex, TexSampler, float2(r, 0.5)).rgb;
float m = saturate(Magnitude) * saturate(Opacity);
float aCore = tx.r * 0.64 * m;
float aGlow = tx.g * 0.10 * m;
float aInk  = tx.b * 0.30 * m;
return 1.0 - (1.0 - aCore) * (1.0 - aGlow) * (1.0 - aInk);
'''

SHELL_OPACITY = r'''
float pulse = 1.0 + PulseAmplitude * sin(6.28318530718 * Time / max(PulsePeriod, 0.01) + PulsePhase);
return saturate(ShellOpacity * pulse * FieldOpacityScale);
'''

RING_EMISSIVE = r'''
float edge = smoothstep(0.0, 0.18, UV.y) * (1.0 - smoothstep(0.82, 1.0, UV.y));
return RingTint * (0.85 + 0.15 * edge);
'''

RING_OPACITY = r'''
float edge = smoothstep(0.0, 0.18, UV.y) * (1.0 - smoothstep(0.82, 1.0, UV.y));
float pulse = 1.0 + PulseAmplitude * sin(6.28318530718 * Time / max(PulsePeriod, 0.01) + PulsePhase);
return saturate(RingOpacity * edge * pulse * FieldOpacityScale);
'''


def log(msg):
    unreal.log("AESM_RT " + str(msg))


def tryset(obj, name, value):
    try:
        obj.set_editor_property(name, value)
        return True
    except Exception as e:
        log("SET_FAIL %s.%s %s" % (obj.get_name(), name, e))
        return False


def make_ci(name):
    ci = unreal.CustomInput()
    ci.set_editor_property("input_name", name)
    return ci


def set_inputs(custom, names):
    custom.set_editor_property("inputs", [make_ci(n) for n in names])


def create_scalar(mat, name, value, x=-900, y=0):
    e = unreal.MaterialEditingLibrary.create_material_expression(
        mat, unreal.MaterialExpressionScalarParameter, x, y)
    e.set_editor_property("parameter_name", name)
    e.set_editor_property("default_value", float(value))
    return e


def create_vector(mat, name, rgb, x=-900, y=0):
    e = unreal.MaterialEditingLibrary.create_material_expression(
        mat, unreal.MaterialExpressionVectorParameter, x, y)
    e.set_editor_property("parameter_name", name)
    e.set_editor_property("default_value", unreal.LinearColor(rgb[0], rgb[1], rgb[2], 1.0))
    return e


def create_custom(mat, description, output_type, code, x=-350, y=0):
    e = unreal.MaterialEditingLibrary.create_material_expression(
        mat, unreal.MaterialExpressionCustom, x, y)
    e.set_editor_property("description", description)
    e.set_editor_property("output_type", output_type)
    e.set_editor_property("code", code)
    return e


def connect(src, dst, input_name):
    ok = unreal.MaterialEditingLibrary.connect_material_expressions(src, "", dst, input_name)
    if not ok:
        log("CONNECT_FAIL %s -> %s" % (src.get_name(), input_name))
    return ok


def connect_prop(src, prop):
    ok = unreal.MaterialEditingLibrary.connect_material_property(src, "", prop)
    if not ok:
        log("CONNECT_PROP_FAIL %s -> %r" % (src.get_name(), prop))
    return ok


def new_material(name):
    path = NS + "/" + name
    if unreal.EditorAssetLibrary.does_asset_exist(path):
        unreal.EditorAssetLibrary.delete_asset(path)
    mat = unreal.AssetToolsHelpers.get_asset_tools().create_asset(
        name, NS, unreal.Material, unreal.MaterialFactoryNew())
    mat.set_editor_property("blend_mode", unreal.BlendMode.BLEND_TRANSLUCENT)
    mat.set_editor_property("shading_model", unreal.MaterialShadingModel.MSM_UNLIT)
    mat.set_editor_property("two_sided", True)
    return mat


def import_texture():
    path = TEX_NS + "/T_AESM_Ripple_Radial"
    if unreal.EditorAssetLibrary.does_asset_exist(path):
        unreal.EditorAssetLibrary.delete_asset(path)
    png = os.path.join(SRC, "T_AESM_Ripple_Radial.png").replace("\\", "/")
    task = unreal.AssetImportTask()
    task.set_editor_property("filename", png)
    task.set_editor_property("destination_path", TEX_NS)
    task.set_editor_property("destination_name", "T_AESM_Ripple_Radial")
    task.set_editor_property("replace_existing", True)
    task.set_editor_property("automated", True)
    task.set_editor_property("save", True)
    unreal.AssetToolsHelpers.get_asset_tools().import_asset_tasks([task])
    tex = unreal.EditorAssetLibrary.load_asset(path)
    if tex is None:
        raise RuntimeError("texture import failed")
    tryset(tex, "srgb", False)
    tryset(tex, "compression_settings", unreal.TextureCompressionSettings.TC_MASKS)
    tryset(tex, "address_x", unreal.TextureAddress.TA_CLAMP)
    tryset(tex, "address_y", unreal.TextureAddress.TA_CLAMP)
    tryset(tex, "filter", unreal.TextureFilter.TF_BILINEAR)
    tryset(tex, "mip_gen_settings", unreal.TextureMipGenSettings.TMGS_NO_MIPMAPS)
    unreal.EditorAssetLibrary.save_loaded_asset(tex, False)
    log("TEXTURE_IMPORTED " + tex.get_path_name())
    return tex


def make_texture_object_param(mat, tex, x=-900, y=100):
    e = unreal.MaterialEditingLibrary.create_material_expression(
        mat, unreal.MaterialExpressionTextureObjectParameter, x, y)
    e.set_editor_property("parameter_name", "RippleTex")
    e.set_editor_property("texture", tex)
    e.set_editor_property("sampler_type", unreal.MaterialSamplerType.SAMPLERTYPE_MASKS)
    return e


def build_ripple_art_material(tex):
    mat = new_material("M_AESM_Ripple")
    mel = unreal.MaterialEditingLibrary
    uv = mel.create_material_expression(mat, unreal.MaterialExpressionTextureCoordinate, -1100, 0)
    tex_param = make_texture_object_param(mat, tex, -1100, 100)
    tint = create_vector(mat, "Tint", TINT, -1100, 200)
    tint_inner = create_vector(mat, "TintInner", TINT_INNER, -1100, 300)
    ink_tint = create_vector(mat, "InkTint", INK_TINT, -1100, 400)
    pulse = create_scalar(mat, "Pulse", 1.0, -1100, 500)
    ripple_size = create_scalar(mat, "RippleSize", 1.0, -1100, 580)
    ripple_mag = create_scalar(mat, "RippleMagnitude", 1.0, -1100, 660)
    opacity = create_scalar(mat, "Opacity", 1.0, -1100, 740)
    uv_span = create_scalar(mat, "UvRadialSpan", 1.0, -1100, 820)

    radial = create_custom(mat, "RippleRadial", unreal.CustomMaterialOutputType.CMOT_FLOAT3,
                           RIPPLE_RADIAL, -420, 0)
    set_inputs(radial, ["UV", "Tex", "Tint", "Pulse", "Size", "TintInner", "InkTint", "UvRadialSpan"])
    for src, pin in ((uv, "UV"), (tex_param, "Tex"), (tint, "Tint"), (pulse, "Pulse"),
                     (ripple_size, "Size"), (tint_inner, "TintInner"), (ink_tint, "InkTint"),
                     (uv_span, "UvRadialSpan")):
        connect(src, radial, pin)
    connect_prop(radial, unreal.MaterialProperty.MP_EMISSIVE_COLOR)

    op = create_custom(mat, "RippleOpacity", unreal.CustomMaterialOutputType.CMOT_FLOAT1,
                       RIPPLE_OPACITY, -420, 320)
    set_inputs(op, ["UV", "Tex", "Opacity", "Size", "Magnitude", "Pulse", "UvRadialSpan"])
    for src, pin in ((uv, "UV"), (tex_param, "Tex"), (opacity, "Opacity"), (ripple_size, "Size"),
                     (ripple_mag, "Magnitude"), (pulse, "Pulse"), (uv_span, "UvRadialSpan")):
        connect(src, op, pin)
    connect_prop(op, unreal.MaterialProperty.MP_OPACITY)
    mel.recompile_material(mat)
    unreal.EditorAssetLibrary.save_loaded_asset(mat, False)
    log("MATERIAL_SAVED M_AESM_Ripple")
    return mat


def build_ripple_runtime_material(tex):
    mat = new_material("M_AESM_Ripple_Runtime")
    mel = unreal.MaterialEditingLibrary
    uv = mel.create_material_expression(mat, unreal.MaterialExpressionTextureCoordinate, -1200, 0)
    clock = mel.create_material_expression(mat, unreal.MaterialExpressionTime, -1200, 80)
    tex_param = make_texture_object_param(mat, tex, -1200, 160)
    tint = create_vector(mat, "Tint", TINT, -1200, 260)
    tint_inner = create_vector(mat, "TintInner", TINT_INNER, -1200, 360)
    ink_tint = create_vector(mat, "InkTint", INK_TINT, -1200, 460)
    start_time = create_scalar(mat, "StartTime", 0.0, -1200, 560)
    opacity = create_scalar(mat, "Opacity", 1.0, -1200, 640)
    uv_span = create_scalar(mat, "UvRadialSpan", 1.0, -1200, 720)
    size_scale = create_scalar(mat, "SizeScale", 1.0, -1200, 800)

    radial = create_custom(mat, "RippleRuntimeRadial", unreal.CustomMaterialOutputType.CMOT_FLOAT3,
                           RIPPLE_RUNTIME_RADIAL, -450, 0)
    set_inputs(radial, ["UV", "Clock", "StartTime", "Tex", "Tint", "TintInner", "InkTint", "UvRadialSpan", "SizeScale"])
    for src, pin in ((uv, "UV"), (clock, "Clock"), (start_time, "StartTime"), (tex_param, "Tex"),
                     (tint, "Tint"), (tint_inner, "TintInner"), (ink_tint, "InkTint"),
                     (uv_span, "UvRadialSpan"), (size_scale, "SizeScale")):
        connect(src, radial, pin)
    connect_prop(radial, unreal.MaterialProperty.MP_EMISSIVE_COLOR)

    op = create_custom(mat, "RippleRuntimeOpacity", unreal.CustomMaterialOutputType.CMOT_FLOAT1,
                       RIPPLE_RUNTIME_OPACITY, -450, 320)
    set_inputs(op, ["UV", "Clock", "StartTime", "Tex", "Opacity", "UvRadialSpan", "SizeScale"])
    for src, pin in ((uv, "UV"), (clock, "Clock"), (start_time, "StartTime"), (tex_param, "Tex"),
                     (opacity, "Opacity"), (uv_span, "UvRadialSpan"), (size_scale, "SizeScale")):
        connect(src, op, pin)
    connect_prop(op, unreal.MaterialProperty.MP_OPACITY)
    mel.recompile_material(mat)
    unreal.EditorAssetLibrary.save_loaded_asset(mat, False)
    log("MATERIAL_SAVED M_AESM_Ripple_Runtime")
    return mat


def build_shell_material():
    mat = new_material("M_AESM_Field_Shell")
    mel = unreal.MaterialEditingLibrary
    shell_tint = create_vector(mat, "ShellTint", SHELL_TINT, -1000, 0)
    shell_opacity = create_scalar(mat, "ShellOpacity", 0.18, -1000, 110)
    amp = create_scalar(mat, "PulseAmplitude", 0.12, -1000, 190)
    period = create_scalar(mat, "PulsePeriod", 2.4, -1000, 270)
    phase = create_scalar(mat, "PulsePhase", 0.0, -1000, 350)
    scale = create_scalar(mat, "FieldOpacityScale", 1.0, -1000, 430)
    time = mel.create_material_expression(mat, unreal.MaterialExpressionTime, -1000, 520)
    custom = create_custom(mat, "FieldShellOpacity", unreal.CustomMaterialOutputType.CMOT_FLOAT1,
                           SHELL_OPACITY, -420, 200)
    set_inputs(custom, ["Time", "ShellOpacity", "PulseAmplitude", "PulsePeriod", "PulsePhase",
                        "FieldOpacityScale"])
    for src, pin in ((time, "Time"), (shell_opacity, "ShellOpacity"), (amp, "PulseAmplitude"),
                     (period, "PulsePeriod"), (phase, "PulsePhase"), (scale, "FieldOpacityScale")):
        connect(src, custom, pin)
    connect_prop(shell_tint, unreal.MaterialProperty.MP_EMISSIVE_COLOR)
    connect_prop(custom, unreal.MaterialProperty.MP_OPACITY)
    mel.recompile_material(mat)
    unreal.EditorAssetLibrary.save_loaded_asset(mat, False)
    log("MATERIAL_SAVED M_AESM_Field_Shell")
    return mat


def build_ring_material():
    mat = new_material("M_AESM_Field_Ring")
    mel = unreal.MaterialEditingLibrary
    ring_tint = create_vector(mat, "RingTint", RING_A_TINT, -1000, 0)
    ring_opacity = create_scalar(mat, "RingOpacity", 0.34, -1000, 110)
    amp = create_scalar(mat, "PulseAmplitude", 0.12, -1000, 190)
    period = create_scalar(mat, "PulsePeriod", 2.4, -1000, 270)
    phase = create_scalar(mat, "PulsePhase", 0.0, -1000, 350)
    scale = create_scalar(mat, "FieldOpacityScale", 1.0, -1000, 430)
    time = mel.create_material_expression(mat, unreal.MaterialExpressionTime, -1000, 520)
    uv = mel.create_material_expression(mat, unreal.MaterialExpressionTextureCoordinate, -1000, 600)

    emissive = create_custom(mat, "FieldRingEmissive", unreal.CustomMaterialOutputType.CMOT_FLOAT3,
                             RING_EMISSIVE, -420, 0)
    set_inputs(emissive, ["UV", "RingTint"])
    connect(uv, emissive, "UV")
    connect(ring_tint, emissive, "RingTint")
    connect_prop(emissive, unreal.MaterialProperty.MP_EMISSIVE_COLOR)

    opacity = create_custom(mat, "FieldRingOpacity", unreal.CustomMaterialOutputType.CMOT_FLOAT1,
                            RING_OPACITY, -420, 250)
    set_inputs(opacity, ["UV", "RingOpacity", "Time", "PulseAmplitude", "PulsePeriod",
                         "PulsePhase", "FieldOpacityScale"])
    for src, pin in ((uv, "UV"), (ring_opacity, "RingOpacity"), (time, "Time"),
                     (amp, "PulseAmplitude"), (period, "PulsePeriod"), (phase, "PulsePhase"),
                     (scale, "FieldOpacityScale")):
        connect(src, opacity, pin)
    connect_prop(opacity, unreal.MaterialProperty.MP_OPACITY)
    mel.recompile_material(mat)
    unreal.EditorAssetLibrary.save_loaded_asset(mat, False)
    log("MATERIAL_SAVED M_AESM_Field_Ring")
    return mat


def make_instance(name, parent, tint, opacity):
    path = NS + "/" + name
    if unreal.EditorAssetLibrary.does_asset_exist(path):
        unreal.EditorAssetLibrary.delete_asset(path)
    mi = unreal.AssetToolsHelpers.get_asset_tools().create_asset(
        name, NS, unreal.MaterialInstanceConstant, unreal.MaterialInstanceConstantFactoryNew())
    mel = unreal.MaterialEditingLibrary
    mel.set_material_instance_parent(mi, parent)
    mel.set_material_instance_vector_parameter_value(mi, "RingTint", unreal.LinearColor(tint[0], tint[1], tint[2], 1.0))
    mel.set_material_instance_scalar_parameter_value(mi, "RingOpacity", float(opacity))
    mel.update_material_instance(mi)
    unreal.EditorAssetLibrary.save_loaded_asset(mi, False)
    log("MI_SAVED " + name)
    return mi


def import_mesh(name, material):
    path = MESH_NS + "/" + name
    if unreal.EditorAssetLibrary.does_asset_exist(path):
        unreal.EditorAssetLibrary.delete_asset(path)
    obj = os.path.join(SRC, name + ".obj").replace("\\", "/")
    task = unreal.AssetImportTask()
    task.set_editor_property("filename", obj)
    task.set_editor_property("destination_path", MESH_NS)
    task.set_editor_property("destination_name", name)
    task.set_editor_property("automated", True)
    task.set_editor_property("replace_existing", True)
    task.set_editor_property("replace_existing_settings", True)
    task.set_editor_property("save", True)
    unreal.AssetToolsHelpers.get_asset_tools().import_asset_tasks([task])
    mesh = unreal.EditorAssetLibrary.load_asset(path)
    if mesh is None:
        raise RuntimeError("mesh import failed " + name)
    # assign default material slot on the mesh itself
    slots = mesh.get_editor_property("static_materials")
    updated = [slot.copy() for slot in slots]
    for slot in updated:
        slot.set_editor_property("material_interface", material)
    mesh.set_editor_property("static_materials", updated)
    unreal.EditorAssetLibrary.save_loaded_asset(mesh, False)
    b = mesh.get_bounds()
    e = b.box_extent
    o = b.origin
    info = {"extent_cm": [e.x, e.y, e.z], "origin_cm": [o.x, o.y, o.z],
            "material": material.get_path_name(), "slots": len(updated)}
    log("MESH_IMPORTED %s %s" % (name, json.dumps(info)))
    return mesh, info


def add_static_mesh_component(bp, tree, data, root_handle, label, mesh, material, tag, rotation):
    params = unreal.AddNewSubobjectParams()
    params.set_editor_property("parent_handle", root_handle)
    params.set_editor_property("new_class", unreal.StaticMeshComponent)
    params.set_editor_property("blueprint_context", bp)
    handle, error = tree.add_new_subobject(params)
    if str(error):
        raise RuntimeError("add component failed " + str(error))
    tree.rename_subobject(handle, label)
    obj = data.get_object(data.get_data(handle))
    obj.set_static_mesh(mesh)
    obj.set_material(0, material)
    obj.set_editor_property("cast_shadow", False)
    obj.set_editor_property("mobility", unreal.ComponentMobility.MOVABLE)
    obj.set_collision_profile_name("NoCollision")
    obj.set_editor_property("component_tags", [unreal.Name(tag)])
    obj.set_editor_property("relative_location", unreal.Vector(0.0, 0.0, 0.0))
    obj.set_editor_property("relative_rotation", rotation)
    obj.set_editor_property("relative_scale3d", unreal.Vector(1.0, 1.0, 1.0))
    log("COMPONENT %s tag=%s mesh=%s mat=%s rot(p=%.1f,y=%.1f,r=%.1f)" % (
        label, tag, mesh.get_name(), material.get_name(),
        rotation.pitch, rotation.yaw, rotation.roll))
    return obj


def new_blueprint(name, parent_class):
    path = NS + "/" + name
    if unreal.EditorAssetLibrary.does_asset_exist(path):
        unreal.EditorAssetLibrary.delete_asset(path)
    factory = unreal.BlueprintFactory()
    factory.set_editor_property("parent_class", parent_class)
    bp = unreal.AssetToolsHelpers.get_asset_tools().create_asset(name, NS, unreal.Blueprint, factory)
    if bp is None:
        raise RuntimeError("blueprint create failed " + name)
    return bp


def build_field_bp(shell_mesh, ring_mesh, shell_mat, ring_a_mat, ring_b_mat):
    bp = new_blueprint("BP_AESM_Field", unreal.Actor)
    tree = unreal.get_engine_subsystem(unreal.SubobjectDataSubsystem)
    data = unreal.SubobjectDataBlueprintFunctionLibrary
    handles = tree.k2_gather_subobject_data_for_blueprint(bp)
    root = handles[0]
    add_static_mesh_component(bp, tree, data, root, "Shell", shell_mesh, shell_mat,
                              "AESM_Field_Shell", unreal.Rotator(pitch=0.0, yaw=0.0, roll=0.0))
    add_static_mesh_component(bp, tree, data, root, "RingA", ring_mesh, ring_a_mat,
                              "AESM_Field_RingA", unreal.Rotator(pitch=0.0, yaw=0.0, roll=25.0))
    add_static_mesh_component(bp, tree, data, root, "RingB", ring_mesh, ring_b_mat,
                              "AESM_Field_RingB", unreal.Rotator(pitch=0.0, yaw=90.0, roll=-25.0))
    unreal.BlueprintEditorLibrary.compile_blueprint(bp)
    ok = unreal.EditorAssetLibrary.save_loaded_asset(bp, False)
    log("BP_SAVED BP_AESM_Field " + str(ok))
    return bp


def build_ripple_bp(card_mesh, runtime_mat):
    bp = new_blueprint("BP_AESM_Ripple", unreal.Actor)
    tree = unreal.get_engine_subsystem(unreal.SubobjectDataSubsystem)
    data = unreal.SubobjectDataBlueprintFunctionLibrary
    handles = tree.k2_gather_subobject_data_for_blueprint(bp)
    root = handles[0]
    add_static_mesh_component(bp, tree, data, root, "RippleCard", card_mesh, runtime_mat,
                              "AESM_RippleCard", unreal.Rotator(pitch=0.0, yaw=-90.0, roll=0.0))
    unreal.BlueprintEditorLibrary.compile_blueprint(bp)
    # runtime fallback lifetime; the Lua adapter also calls SetLifeSpan(3.0)
    try:
        cdo = bp.generated_class().get_default_object()
        cdo.set_editor_property("initial_life_span", 3.0)
        log("CDO_LIFESPAN " + str(cdo.get_editor_property("initial_life_span")))
    except Exception as e:
        log("CDO_LIFESPAN_ERR " + str(e))
    ok = unreal.EditorAssetLibrary.save_loaded_asset(bp, False)
    log("BP_SAVED BP_AESM_Ripple " + str(ok))
    return bp


def delete_old_assets():
    for name in ("M_AESM_Dome", "M_AESM_RingInner", "M_AESM_RingOuter"):
        p = NS + "/" + name
        if unreal.EditorAssetLibrary.does_asset_exist(p):
            unreal.EditorAssetLibrary.delete_asset(p)
    for name in ("T_BarrierNoise01", "T_Electricity01", "T_PlasmaEnergy01"):
        p = TEX_NS + "/" + name
        if unreal.EditorAssetLibrary.does_asset_exist(p):
            unreal.EditorAssetLibrary.delete_asset(p)


def main():
    log("BEGIN")
    report = {"assets": {}, "errors": []}
    try:
        delete_old_assets()
        tex = import_texture()
        ripple_art = build_ripple_art_material(tex)
        ripple_runtime = build_ripple_runtime_material(tex)
        shell_mat = build_shell_material()
        ring_mat = build_ring_material()
        ring_a = make_instance("MI_AESM_Field_RingA", ring_mat, RING_A_TINT, 0.34)
        ring_b = make_instance("MI_AESM_Field_RingB", ring_mat, RING_B_TINT, 0.26)

        card_mesh, card_info = import_mesh("SM_AESM_Ripple_Card", ripple_runtime)
        sphere_mesh, sphere_info = import_mesh("SM_AESM_Field_Sphere", shell_mat)
        ring_mesh, ring_info = import_mesh("SM_AESM_Field_Ring", ring_a)
        report["assets"]["meshes"] = {"SM_AESM_Ripple_Card": card_info,
                                      "SM_AESM_Field_Sphere": sphere_info,
                                      "SM_AESM_Field_Ring": ring_info}

        build_field_bp(sphere_mesh, ring_mesh, shell_mat, ring_a, ring_b)
        build_ripple_bp(card_mesh, ripple_runtime)
        ok = unreal.EditorAssetLibrary.save_directory(NS, only_if_is_dirty=False, recursive=True)
        log("SAVE_DIR " + str(ok))

        # verify saved asset classes/parameters/components from loaded objects
        for name in ("BP_AESM_Field", "BP_AESM_Ripple"):
            bp = unreal.EditorAssetLibrary.load_asset(NS + "/" + name)
            report["assets"][name] = {"path": NS + "/" + name,
                                      "generated_class": bp.generated_class().get_path_name() if bp else None,
                                      "exists": bp is not None}
        for name in ("M_AESM_Ripple", "M_AESM_Ripple_Runtime", "M_AESM_Field_Shell", "M_AESM_Field_Ring"):
            mat = unreal.EditorAssetLibrary.load_asset(NS + "/" + name)
            mel = unreal.MaterialEditingLibrary
            report["assets"][name] = {
                "exists": mat is not None,
                "scalar": [str(x) for x in mel.get_scalar_parameter_names(mat)] if mat else [],
                "vector": [str(x) for x in mel.get_vector_parameter_names(mat)] if mat else [],
                "texture": [str(x) for x in mel.get_texture_parameter_names(mat)] if mat else [],
            }
        report["ok"] = True
    except Exception as e:
        import traceback
        report["errors"].append(traceback.format_exc())
        log("FATAL " + traceback.format_exc())
        raise
    finally:
        with open(REPORT, "w", encoding="utf-8") as f:
            json.dump(report, f, indent=2, ensure_ascii=False)
        log("END")


main()
