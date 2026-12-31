"""UE 5.4 candidate asset authoring (mirrors OUTPUT/source material specs).

Run inside an isolated UE 5.4 project via:
  UnrealEditor-Cmd.exe <project>.uproject -run=pythonscript -script=<this file>

Writes /Game/F36H1_Candidate/* (materials, texture, ring material instances).
It creates every candidate material from scratch; no legacy M_AESM_Ripple
copy is required.  This is a material compile/save check, NOT a UE render or
an in-game test.
"""

import unreal
import os

BASE = "/Game/F36H1_Candidate"
TEX_DIR = BASE + "/Textures"
HERE = os.path.dirname(os.path.abspath(__file__))
PIN = os.path.normpath(os.path.join(HERE, ".."))   # OUTPUT/source (contains assets/)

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

TINT = (0.07227185, 0.80695226, 1.0)
TINT_INNER = (0.15896084, 0.59720179, 1.0)
INK_TINT = (0.00151763, 0.00856813, 0.02217388)
SHELL_TINT = (0.04817182, 0.27467731, 0.47932018)
RING_A_TINT = (0.21223076, 0.81484657, 1.0)
RING_B_TINT = (0.38132601, 0.57758044, 1.0)


def log(msg):
    unreal.log("AESM_UE " + str(msg))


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
    arr = []
    for n in names:
        arr.append(make_ci(n))
    custom.set_editor_property("inputs", arr)


def add_inputs(custom, names):
    cur = custom.get_editor_property("inputs")
    arr = [cur[i] for i in range(len(cur))]
    for n in names:
        arr.append(make_ci(n))
    custom.set_editor_property("inputs", arr)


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
        log("CONNECT_PROP_FAIL %s -> %s" % (src.get_name(), prop))
    return ok


def import_texture():
    png = os.path.join(PIN, "assets", "T_AESM_Ripple_Radial.png").replace("\\", "/")
    task = unreal.AssetImportTask()
    task.set_editor_property("filename", png)
    task.set_editor_property("destination_path", TEX_DIR)
    task.set_editor_property("destination_name", "T_AESM_Ripple_Radial")
    task.set_editor_property("replace_existing", True)
    task.set_editor_property("automated", True)
    task.set_editor_property("save", True)
    unreal.AssetToolsHelpers.get_asset_tools().import_asset_tasks([task])
    tex = unreal.EditorAssetLibrary.load_asset(TEX_DIR + "/T_AESM_Ripple_Radial")
    log("TEXTURE " + str(tex))
    if tex:
        tryset(tex, "srgb", False)
        tryset(tex, "compression_settings", unreal.TextureCompressionSettings.TC_MASKS)
        tryset(tex, "address_x", unreal.TextureAddress.TA_CLAMP)
        tryset(tex, "address_y", unreal.TextureAddress.TA_CLAMP)
        tryset(tex, "filter", unreal.TextureFilter.TF_BILINEAR)
        tryset(tex, "mip_gen_settings", unreal.TextureMipGenSettings.TMGS_NO_MIPMAPS)
        unreal.EditorAssetLibrary.save_loaded_asset(tex, False)
    return tex


def make_ripple_material(tex):
    mat = make_simple_material("M_AESM_Ripple")
    mel = unreal.MaterialEditingLibrary

    uv = mel.create_material_expression(mat, unreal.MaterialExpressionTextureCoordinate, -900, 0)
    tex_param = mel.create_material_expression(
        mat, unreal.MaterialExpressionTextureObjectParameter, -900, 100)
    tex_param.set_editor_property("parameter_name", "RippleTex")
    tex_param.set_editor_property("texture", tex)
    tex_param.set_editor_property("sampler_type", unreal.MaterialSamplerType.SAMPLERTYPE_MASKS)

    tint = create_vector(mat, "Tint", TINT, -900, 200)
    tint_inner = create_vector(mat, "TintInner", TINT_INNER, -900, 300)
    ink_tint = create_vector(mat, "InkTint", INK_TINT, -900, 400)
    pulse = create_scalar(mat, "Pulse", 1.0, -900, 500)
    ripple_size = create_scalar(mat, "RippleSize", 1.0, -900, 580)
    ripple_mag = create_scalar(mat, "RippleMagnitude", 1.0, -900, 660)
    opacity = create_scalar(mat, "Opacity", 1.0, -900, 740)
    uv_span = create_scalar(mat, "UvRadialSpan", 1.0, -900, 820)

    radial = create_custom(mat, "RippleRadial", unreal.CustomMaterialOutputType.CMOT_FLOAT3,
                           RIPPLE_RADIAL, -350, 0)
    set_inputs(radial, ["UV", "Tex", "Tint", "Pulse", "Size", "TintInner", "InkTint",
                        "UvRadialSpan"])
    connect(uv, radial, "UV")
    connect(tex_param, radial, "Tex")
    connect(tint, radial, "Tint")
    connect(pulse, radial, "Pulse")
    connect(ripple_size, radial, "Size")
    connect(tint_inner, radial, "TintInner")
    connect(ink_tint, radial, "InkTint")
    connect(uv_span, radial, "UvRadialSpan")
    connect_prop(radial, unreal.MaterialProperty.MP_EMISSIVE_COLOR)

    op_node = create_custom(mat, "RippleOpacity", unreal.CustomMaterialOutputType.CMOT_FLOAT1,
                            RIPPLE_OPACITY, -350, 300)
    set_inputs(op_node, ["UV", "Tex", "Opacity", "Size", "Magnitude", "Pulse", "UvRadialSpan"])
    connect(uv, op_node, "UV")
    connect(tex_param, op_node, "Tex")
    connect(opacity, op_node, "Opacity")
    connect(ripple_size, op_node, "Size")
    connect(ripple_mag, op_node, "Magnitude")
    connect(pulse, op_node, "Pulse")
    connect(uv_span, op_node, "UvRadialSpan")
    connect_prop(op_node, unreal.MaterialProperty.MP_OPACITY)

    tryset(mat, "cast_shadow", False)
    mel.recompile_material(mat)
    try:
        log("RIPPLE_STATS " + str(mel.get_statistics(mat)))
    except Exception as e:
        log("RIPPLE_STATS_ERR " + str(e))
    unreal.EditorAssetLibrary.save_loaded_asset(mat, False)
    log("RIPPLE_SAVED /Game/F36H1_Candidate/M_AESM_Ripple")
    return mat


def make_simple_material(name):
    dst = BASE + "/" + name
    if unreal.EditorAssetLibrary.does_asset_exist(dst):
        unreal.EditorAssetLibrary.delete_asset(dst)
    mat = unreal.AssetToolsHelpers.get_asset_tools().create_asset(
        name, BASE, unreal.Material, unreal.MaterialFactoryNew())
    mat.set_editor_property("blend_mode", unreal.BlendMode.BLEND_TRANSLUCENT)
    mat.set_editor_property("shading_model", unreal.MaterialShadingModel.MSM_UNLIT)
    mat.set_editor_property("two_sided", True)
    return mat


def make_shell_material():
    mat = make_simple_material("M_AESM_Field_Shell")
    mel = unreal.MaterialEditingLibrary
    shell_tint = create_vector(mat, "ShellTint", SHELL_TINT, -900, 0)
    shell_opacity = create_scalar(mat, "ShellOpacity", 0.18, -900, 120)
    amp = create_scalar(mat, "PulseAmplitude", 0.12, -900, 200)
    period = create_scalar(mat, "PulsePeriod", 2.4, -900, 280)
    phase = create_scalar(mat, "PulsePhase", 0.0, -900, 360)
    scale = create_scalar(mat, "FieldOpacityScale", 1.0, -900, 440)
    time = mel.create_material_expression(mat, unreal.MaterialExpressionTime, -900, 520)
    custom = create_custom(mat, "FieldShellOpacity", unreal.CustomMaterialOutputType.CMOT_FLOAT1,
                           SHELL_OPACITY, -350, 200)
    set_inputs(custom, ["Time", "ShellOpacity", "PulseAmplitude", "PulsePeriod", "PulsePhase",
                        "FieldOpacityScale"])
    connect(time, custom, "Time")
    connect(shell_opacity, custom, "ShellOpacity")
    connect(amp, custom, "PulseAmplitude")
    connect(period, custom, "PulsePeriod")
    connect(phase, custom, "PulsePhase")
    connect(scale, custom, "FieldOpacityScale")
    connect_prop(shell_tint, unreal.MaterialProperty.MP_EMISSIVE_COLOR)
    connect_prop(custom, unreal.MaterialProperty.MP_OPACITY)
    mel.recompile_material(mat)
    try:
        log("SHELL_STATS " + str(mel.get_statistics(mat)))
    except Exception as e:
        log("SHELL_STATS_ERR " + str(e))
    unreal.EditorAssetLibrary.save_loaded_asset(mat, False)
    log("SHELL_SAVED")
    return mat


def make_ring_material():
    mat = make_simple_material("M_AESM_Field_Ring")
    mel = unreal.MaterialEditingLibrary
    ring_tint = create_vector(mat, "RingTint", RING_A_TINT, -900, 0)
    ring_opacity = create_scalar(mat, "RingOpacity", 0.34, -900, 120)
    amp = create_scalar(mat, "PulseAmplitude", 0.12, -900, 200)
    period = create_scalar(mat, "PulsePeriod", 2.4, -900, 280)
    phase = create_scalar(mat, "PulsePhase", 0.0, -900, 360)
    scale = create_scalar(mat, "FieldOpacityScale", 1.0, -900, 440)
    time = mel.create_material_expression(mat, unreal.MaterialExpressionTime, -900, 520)
    uv = mel.create_material_expression(mat, unreal.MaterialExpressionTextureCoordinate, -900, 600)

    emissive = create_custom(mat, "FieldRingEmissive", unreal.CustomMaterialOutputType.CMOT_FLOAT3,
                             RING_EMISSIVE, -350, 0)
    set_inputs(emissive, ["UV", "RingTint"])
    connect(uv, emissive, "UV")
    connect(ring_tint, emissive, "RingTint")
    connect_prop(emissive, unreal.MaterialProperty.MP_EMISSIVE_COLOR)

    opacity = create_custom(mat, "FieldRingOpacity", unreal.CustomMaterialOutputType.CMOT_FLOAT1,
                            RING_OPACITY, -350, 250)
    set_inputs(opacity, ["UV", "RingOpacity", "Time", "PulseAmplitude", "PulsePeriod",
                         "PulsePhase", "FieldOpacityScale"])
    connect(uv, opacity, "UV")
    connect(ring_opacity, opacity, "RingOpacity")
    connect(time, opacity, "Time")
    connect(amp, opacity, "PulseAmplitude")
    connect(period, opacity, "PulsePeriod")
    connect(phase, opacity, "PulsePhase")
    connect(scale, opacity, "FieldOpacityScale")
    connect_prop(opacity, unreal.MaterialProperty.MP_OPACITY)
    mel.recompile_material(mat)
    try:
        log("RING_STATS " + str(mel.get_statistics(mat)))
    except Exception as e:
        log("RING_STATS_ERR " + str(e))
    unreal.EditorAssetLibrary.save_loaded_asset(mat, False)
    log("RING_SAVED")
    return mat


def make_ring_instance(name, parent, tint, opacity):
    dst = BASE + "/" + name
    if unreal.EditorAssetLibrary.does_asset_exist(dst):
        unreal.EditorAssetLibrary.delete_asset(dst)
    mi = unreal.AssetToolsHelpers.get_asset_tools().create_asset(
        name, BASE, unreal.MaterialInstanceConstant, unreal.MaterialInstanceConstantFactoryNew())
    mel = unreal.MaterialEditingLibrary
    mel.set_material_instance_parent(mi, parent)
    mel.set_material_instance_vector_parameter_value(mi, "RingTint", unreal.LinearColor(tint[0], tint[1], tint[2], 1.0))
    mel.set_material_instance_scalar_parameter_value(mi, "RingOpacity", float(opacity))
    mel.update_material_instance(mi)
    unreal.EditorAssetLibrary.save_loaded_asset(mi, False)
    log("MI_SAVED " + name)
    return mi


def main():
    log("BEGIN")
    tex = import_texture()
    make_ripple_material(tex)
    shell = make_shell_material()
    ring = make_ring_material()
    make_ring_instance("MI_AESM_Field_RingA", ring, RING_A_TINT, 0.34)
    make_ring_instance("MI_AESM_Field_RingB", ring, RING_B_TINT, 0.26)
    try:
        ok = unreal.EditorAssetLibrary.save_directory(BASE, only_if_is_dirty=False, recursive=True)
        log("SAVE_DIR " + str(ok))
    except Exception as e:
        log("SAVE_DIR_ERR " + str(e))
    log("END")


main()
