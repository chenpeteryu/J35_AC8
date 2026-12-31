"""F36-H1 / 01_XSWL -> UE 5.4 source materials (Additive / Unlit).

Run through UnrealEditor-Cmd.exe inside the isolated UE_XSWL project:
  -run=pythonscript -script=UEScripts/build_ue_materials.py -nullrhi -DDC=BeamLocal

The existing four material assets under /Game/Mods/AC8XSWL/FX/ElectricBeam are
rebuilt in place.  The mesh's four material slots already reference those
exact package paths (Core, Halo, Spring, Arc), so no mesh remodelling or
reimport is needed.  All four materials expose a scalar parameter "Fade"
(plus "Brightness") for the runtime lifetime integration.
"""
import json
import os
import unreal

BASE = "/Game/Mods/AC8XSWL/FX/ElectricBeam"
MEL = unreal.MaterialEditingLibrary
EAL = unreal.EditorAssetLibrary
HERE = os.path.dirname(os.path.abspath(__file__))
SUMMARY = os.path.normpath(os.path.join(HERE, "..", "ue_validation", "ue_build_summary.json"))

CORE_STOPS = [
    (0.560, 0.860, 1.000),
    (0.380, 0.770, 1.000),
    (0.100, 0.500, 1.000),
    (0.025, 0.220, 1.000),
    (0.012, 0.090, 0.800),
]
ARC_STOPS = [
    (0.720, 0.900, 1.000),
    (0.420, 0.760, 1.000),
    (0.120, 0.440, 1.000),
    (0.025, 0.200, 0.950),
    (0.010, 0.060, 0.600),
]

CORE_CODE = r'''
float f = saturate(Facing);
float3 c = lerp(CoreStop0.rgb, CoreStop1.rgb, saturate(f / 0.22));
c = lerp(c, CoreStop2.rgb, saturate((f - 0.22) / 0.33));
c = lerp(c, CoreStop3.rgb, saturate((f - 0.55) / 0.27));
c = lerp(c, CoreStop4.rgb, saturate((f - 0.82) / 0.18));
return c * (EmissiveGain * Brightness * Fade);
'''

HALO_CODE = r'''
float f = saturate(Facing);
float band = f * (1.0 - f);
return Tint.rgb * (EmissiveGain * OpacityGain * Brightness * Fade * HaloOpacity * band);
'''

SPRING_CODE = r'''
float f = saturate(Facing);
float phase = (UV.x * Turns - WhitePulseOffsetCycles) * 6.283185307179586;
float pulse = pow(saturate(0.5 + 0.5 * cos(phase)), WhitePulsePower);
float3 c = lerp(Tint.rgb, WhiteTint.rgb, pulse);
float shade = 1.0 - TubeShadeAmount * f;
return c * (EmissiveGain * Brightness * Fade * shade);
'''

ARC_CODE = r'''
float f = saturate(Facing);
float3 c = lerp(ArcStop0.rgb, ArcStop1.rgb, saturate(f / 0.28));
c = lerp(c, ArcStop2.rgb, saturate((f - 0.28) / 0.34));
c = lerp(c, ArcStop3.rgb, saturate((f - 0.62) / 0.26));
c = lerp(c, ArcStop4.rgb, saturate((f - 0.88) / 0.12));
float e = max(EndFadeUV, 0.0001);
float edge = smoothstep(0.0, e, UV.x) * smoothstep(0.0, e, 1.0 - UV.x);
return c * (EmissiveGain * Brightness * Fade * edge);
'''


def log(message):
    unreal.log("XSWL_UE " + str(message))


def make_custom_input(name):
    ci = unreal.CustomInput()
    ci.set_editor_property("input_name", name)
    return ci


def set_inputs(custom, names):
    custom.set_editor_property("inputs", [make_custom_input(n) for n in names])


def scalar(mat, name, value, x, y):
    e = MEL.create_material_expression(mat, unreal.MaterialExpressionScalarParameter, x, y)
    e.set_editor_property("parameter_name", name)
    e.set_editor_property("default_value", float(value))
    return e


def vector(mat, name, rgb, x, y):
    e = MEL.create_material_expression(mat, unreal.MaterialExpressionVectorParameter, x, y)
    e.set_editor_property("parameter_name", name)
    e.set_editor_property("default_value", unreal.LinearColor(rgb[0], rgb[1], rgb[2], 1.0))
    return e


def fresnel(mat, x, y):
    e = MEL.create_material_expression(mat, unreal.MaterialExpressionFresnel, x, y)
    e.set_editor_property("exponent", 1.0)
    e.set_editor_property("base_reflect_fraction", 0.0)
    return e


def texcoord(mat, x, y):
    return MEL.create_material_expression(mat, unreal.MaterialExpressionTextureCoordinate, x, y)


def custom(mat, description, code, input_names, x=-350, y=0):
    e = MEL.create_material_expression(mat, unreal.MaterialExpressionCustom, x, y)
    e.set_editor_property("description", description)
    e.set_editor_property("output_type", unreal.CustomMaterialOutputType.CMOT_FLOAT3)
    e.set_editor_property("code", code)
    set_inputs(e, input_names)
    return e


def connect(src, dst, input_name):
    ok = MEL.connect_material_expressions(src, "", dst, input_name)
    if not ok:
        raise RuntimeError("connect failed: %s -> %s" % (src.get_name(), input_name))


def load_or_create_material(name):
    path = BASE + "/" + name
    mat = EAL.load_asset(path)
    if mat is None:
        raise RuntimeError("material asset missing, refusing to silently create a new package: " + path)
    MEL.delete_all_material_expressions(mat)
    mat.set_editor_property("blend_mode", unreal.BlendMode.BLEND_ADDITIVE)
    mat.set_editor_property("shading_model", unreal.MaterialShadingModel.MSM_UNLIT)
    mat.set_editor_property("two_sided", True)
    return mat


def build_core():
    mat = load_or_create_material("M_XSWL_Beam_Core")
    face = fresnel(mat, -900, -240)
    stops = [vector(mat, "CoreStop%d" % i, rgb, -900, -120 + i * 90) for i, rgb in enumerate(CORE_STOPS)]
    gain = scalar(mat, "EmissiveGain", 3.40, -900, 380)
    brightness = scalar(mat, "Brightness", 1.0, -900, 460)
    fade = scalar(mat, "Fade", 1.0, -900, 540)
    names = ["Facing", "CoreStop0", "CoreStop1", "CoreStop2", "CoreStop3", "CoreStop4",
             "EmissiveGain", "Brightness", "Fade"]
    node = custom(mat, "XSWLCore", CORE_CODE, names, -350, 0)
    connect(face, node, "Facing")
    for i, stop in enumerate(stops):
        connect(stop, node, "CoreStop%d" % i)
    for e, n in ((gain, "EmissiveGain"), (brightness, "Brightness"), (fade, "Fade")):
        connect(e, node, n)
    if not MEL.connect_material_property(node, "", unreal.MaterialProperty.MP_EMISSIVE_COLOR):
        raise RuntimeError("Core emissive connect failed")
    return mat


def build_halo():
    mat = load_or_create_material("M_XSWL_Beam_Halo")
    face = fresnel(mat, -900, -240)
    tint = vector(mat, "Tint", (0.04, 0.28, 1.0), -900, -120)
    gain = scalar(mat, "EmissiveGain", 2.20, -900, 280)
    opgain = scalar(mat, "OpacityGain", 3.20, -900, 360)
    brightness = scalar(mat, "Brightness", 1.0, -900, 440)
    fade = scalar(mat, "Fade", 1.0, -900, 520)
    hopacity = scalar(mat, "HaloOpacity", 1.0, -900, 600)
    names = ["Facing", "Tint", "EmissiveGain", "OpacityGain", "Brightness", "Fade", "HaloOpacity"]
    node = custom(mat, "XSWLHalo", HALO_CODE, names, -350, 0)
    connect(face, node, "Facing")
    connect(tint, node, "Tint")
    for e, n in ((gain, "EmissiveGain"), (opgain, "OpacityGain"), (brightness, "Brightness"),
                 (fade, "Fade"), (hopacity, "HaloOpacity")):
        connect(e, node, n)
    if not MEL.connect_material_property(node, "", unreal.MaterialProperty.MP_EMISSIVE_COLOR):
        raise RuntimeError("Halo emissive connect failed")
    return mat


def build_spring():
    mat = load_or_create_material("M_XSWL_Beam_Spring")
    uv = texcoord(mat, -1100, -260)
    face = fresnel(mat, -1100, -160)
    tint = vector(mat, "Tint", (0.950, 0.012, 0.022), -900, -120)
    white = vector(mat, "WhiteTint", (1.0, 0.48, 0.32), -900, -30)
    gain = scalar(mat, "EmissiveGain", 2.35, -900, 80)
    brightness = scalar(mat, "Brightness", 1.0, -900, 160)
    fade = scalar(mat, "Fade", 1.0, -900, 240)
    power = scalar(mat, "WhitePulsePower", 8.0, -900, 320)
    offset = scalar(mat, "WhitePulseOffsetCycles", 0.15, -900, 400)
    turns = scalar(mat, "Turns", 8.0, -900, 480)
    shade = scalar(mat, "TubeShadeAmount", 0.35, -900, 560)
    names = ["UV", "Facing", "Tint", "WhiteTint", "EmissiveGain", "Brightness", "Fade",
             "WhitePulsePower", "WhitePulseOffsetCycles", "Turns", "TubeShadeAmount"]
    node = custom(mat, "XSWLSpring", SPRING_CODE, names, -350, 0)
    for e, n in ((uv, "UV"), (face, "Facing"), (tint, "Tint"), (white, "WhiteTint"),
                 (gain, "EmissiveGain"), (brightness, "Brightness"), (fade, "Fade"),
                 (power, "WhitePulsePower"), (offset, "WhitePulseOffsetCycles"),
                 (turns, "Turns"), (shade, "TubeShadeAmount")):
        connect(e, node, n)
    if not MEL.connect_material_property(node, "", unreal.MaterialProperty.MP_EMISSIVE_COLOR):
        raise RuntimeError("Spring emissive connect failed")
    return mat


def build_arc():
    mat = load_or_create_material("M_XSWL_Beam_Arc")
    uv = texcoord(mat, -1100, -320)
    face = fresnel(mat, -1100, -220)
    stops = [vector(mat, "ArcStop%d" % i, rgb, -900, -120 + i * 90) for i, rgb in enumerate(ARC_STOPS)]
    gain = scalar(mat, "EmissiveGain", 2.0, -900, 400)
    brightness = scalar(mat, "Brightness", 1.0, -900, 480)
    fade = scalar(mat, "Fade", 1.0, -900, 560)
    endfade = scalar(mat, "EndFadeUV", 0.03, -900, 640)
    names = ["UV", "Facing", "ArcStop0", "ArcStop1", "ArcStop2", "ArcStop3", "ArcStop4",
             "EmissiveGain", "Brightness", "Fade", "EndFadeUV"]
    node = custom(mat, "XSWLArc", ARC_CODE, names, -350, 0)
    connect(uv, node, "UV")
    connect(face, node, "Facing")
    for i, stop in enumerate(stops):
        connect(stop, node, "ArcStop%d" % i)
    for e, n in ((gain, "EmissiveGain"), (brightness, "Brightness"), (fade, "Fade"),
                 (endfade, "EndFadeUV")):
        connect(e, node, n)
    if not MEL.connect_material_property(node, "", unreal.MaterialProperty.MP_EMISSIVE_COLOR):
        raise RuntimeError("Arc emissive connect failed")
    return mat


def material_info(mat):
    info = {
        "path": mat.get_path_name(),
        "blend_mode": str(mat.get_editor_property("blend_mode")),
        "shading_model": str(mat.get_editor_property("shading_model")),
        "two_sided": bool(mat.get_editor_property("two_sided")),
        "scalar_params": [str(x) for x in MEL.get_scalar_parameter_names(mat)],
        "vector_params": [str(x) for x in MEL.get_vector_parameter_names(mat)],
    }
    try:
        st = MEL.get_statistics(mat)
        info["stats"] = {
            "vertex_instructions": int(st.get_editor_property("num_vertex_shader_instructions")),
            "pixel_instructions": int(st.get_editor_property("num_pixel_shader_instructions")),
        }
    except Exception as e:
        info["stats_error"] = str(e)
    return info


def main():
    summary = {"engine": unreal.SystemLibrary.get_engine_version(), "materials": {}, "errors": []}
    log("BEGIN engine=" + summary["engine"])
    builders = {
        "M_XSWL_Beam_Core": build_core,
        "M_XSWL_Beam_Halo": build_halo,
        "M_XSWL_Beam_Spring": build_spring,
        "M_XSWL_Beam_Arc": build_arc,
    }
    for name, builder in builders.items():
        try:
            mat = builder()
            log("BUILT " + name)
            ok = MEL.recompile_material(mat)
            log("RECOMPILE %s ret=%s" % (name, ok))
            saved = EAL.save_loaded_asset(mat, False)
            log("SAVE %s ret=%s" % (name, saved))
            summary["materials"][name] = material_info(mat)
        except Exception as e:
            log("ERROR " + name + " " + str(e))
            summary["errors"].append(name + ": " + str(e))

    # Verify the four-slot wiring on the existing static mesh; do not re-save it if it is already correct.
    mesh = EAL.load_asset(BASE + "/SM_XSWL_ElectricBeam")
    if mesh is None:
        summary["errors"].append("mesh missing")
    else:
        mats = mesh.get_editor_property("static_materials")
        slots = []
        for i in range(len(mats)):
            sm = mats[i]
            rec = {}
            for p in ("imported_material_slot_name", "material_slot_name", "material_interface"):
                try:
                    rec[p] = str(sm.get_editor_property(p))
                except Exception as e:
                    rec[p] = "ERR:" + str(e)
            slots.append(rec)
        summary["mesh_slots"] = slots
        expected = ["Core", "Halo", "Spring", "Arc"]
        actual = [s.get("imported_material_slot_name") for s in slots]
        actual_paths = [s.get("material_interface", "") for s in slots]
        if actual != expected:
            summary["errors"].append("mesh slot order mismatch: %s" % actual)
        for slot_name, path in zip(expected, actual_paths):
            if ("M_XSWL_Beam_" + slot_name) not in path:
                summary["errors"].append("mesh slot %s not bound to expected material: %s" % (slot_name, path))
        b = mesh.get_bounds()
        summary["mesh_bounds"] = {
            "origin": [float(b.origin.x), float(b.origin.y), float(b.origin.z)],
            "extent": [float(b.box_extent.x), float(b.box_extent.y), float(b.box_extent.z)],
        }

    # Required scalar controls on every material.
    for name in builders:
        info = summary["materials"].get(name, {})
        for p in ("Fade", "Brightness", "EmissiveGain"):
            if p not in info.get("scalar_params", []):
                summary["errors"].append("%s missing scalar %s" % (name, p))
        if "MSM_UNLIT" not in info.get("shading_model", ""):
            summary["errors"].append(name + " not unlit")
        if "BLEND_ADDITIVE" not in info.get("blend_mode", ""):
            summary["errors"].append(name + " not additive")
        if not info.get("two_sided", False):
            summary["errors"].append(name + " not two-sided")

    summary["ok"] = len(summary["errors"]) == 0
    os.makedirs(os.path.dirname(SUMMARY), exist_ok=True)
    with open(SUMMARY, "w", encoding="utf-8") as fh:
        json.dump(summary, fh, indent=2, ensure_ascii=False)
    log("SUMMARY " + json.dumps(summary, ensure_ascii=True))
    log("END ok=" + str(summary["ok"]))
    if not summary["ok"]:
        raise RuntimeError("XSWL UE build checks failed: " + "; ".join(summary["errors"]))


main()
