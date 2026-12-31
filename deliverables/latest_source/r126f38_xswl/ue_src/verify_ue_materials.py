import unreal
import json, os

BASE = "/Game/Mods/AC8XSWL/FX/ElectricBeam"
MEL = unreal.MaterialEditingLibrary
EAL = unreal.EditorAssetLibrary
HERE = os.path.dirname(os.path.abspath(__file__))
OUT = os.path.normpath(os.path.join(HERE, "..", "ue_validation", "ue_verify_summary.json"))

names = ["M_XSWL_Beam_Core", "M_XSWL_Beam_Halo", "M_XSWL_Beam_Spring", "M_XSWL_Beam_Arc"]
summary = {"engine": unreal.SystemLibrary.get_engine_version(), "materials": {}, "errors": []}
unreal.log("XSWL_VERIFY BEGIN")
for name in names:
    mat = EAL.load_asset(BASE + "/" + name)
    if mat is None:
        summary["errors"].append("missing " + name)
        continue
    info = {}
    try:
        info["blend_mode"] = str(mat.get_editor_property("blend_mode"))
        info["shading_model"] = str(mat.get_editor_property("shading_model"))
        info["two_sided"] = bool(mat.get_editor_property("two_sided"))
    except Exception as e:
        summary["errors"].append("props " + name + ": " + str(e))
    try:
        info["scalar_params"] = [str(x) for x in MEL.get_scalar_parameter_names(mat)]
        info["vector_params"] = [str(x) for x in MEL.get_vector_parameter_names(mat)]
    except Exception as e:
        summary["errors"].append("params " + name + ": " + str(e))
    try:
        node = MEL.get_material_property_input_node(mat, unreal.MaterialProperty.MP_EMISSIVE_COLOR)
        if node is None:
            summary["errors"].append("no emissive node " + name)
        else:
            info["emissive_node_class"] = node.get_class().get_name()
            if node.get_class().get_name() == "MaterialExpressionCustom":
                info["emissive_node"] = {
                    "description": str(node.get_editor_property("description")),
                    "inputs": [str(node.get_editor_property("inputs")[i].get_editor_property("input_name"))
                               for i in range(len(node.get_editor_property("inputs")))],
                    "code": str(node.get_editor_property("code")),
                }
            sources = MEL.get_inputs_for_material_expression(mat, node)
            src = []
            for e in sources:
                cls = e.get_class().get_name()
                rec = {"class": cls}
                for p in ("parameter_name", "default_value", "exponent", "base_reflect_fraction", "coordinate_index"):
                    try:
                        rec[p] = str(e.get_editor_property(p))
                    except Exception:
                        pass
                src.append(rec)
            info["emissive_sources"] = src
    except Exception as e:
        summary["errors"].append("emissive " + name + ": " + str(e))
    try:
        st = MEL.get_statistics(mat)
        info["stats"] = {
            "vertex_instructions": int(st.get_editor_property("num_vertex_shader_instructions")),
            "pixel_instructions": int(st.get_editor_property("num_pixel_shader_instructions")),
        }
    except Exception as e:
        info["stats_error"] = str(e)
    summary["materials"][name] = info

mesh = EAL.load_asset(BASE + "/SM_XSWL_ElectricBeam")
if mesh:
    slots = []
    mats = mesh.get_editor_property("static_materials")
    for i in range(len(mats)):
        sm = mats[i]
        slots.append({
            "imported_material_slot_name": str(sm.get_editor_property("imported_material_slot_name")),
            "material_interface": str(sm.get_editor_property("material_interface")),
        })
    summary["mesh_slots"] = slots
    b = mesh.get_bounds()
    summary["mesh_bounds"] = {"origin": [float(b.origin.x), float(b.origin.y), float(b.origin.z)],
                               "extent": [float(b.box_extent.x), float(b.box_extent.y), float(b.box_extent.z)]}
else:
    summary["errors"].append("mesh missing")

for n, info in summary["materials"].items():
    if "BLEND_ADDITIVE" not in info.get("blend_mode", ""):
        summary["errors"].append(n + " not additive")
    if "MSM_UNLIT" not in info.get("shading_model", ""):
        summary["errors"].append(n + " not unlit")
    if "Fade" not in info.get("scalar_params", []):
        summary["errors"].append(n + " missing Fade")
    if info.get("emissive_node", {}).get("description", "") == "":
        summary["errors"].append(n + " emissive node not custom")
summary["ok"] = len(summary["errors"]) == 0
with open(OUT, "w", encoding="utf-8") as fh:
    json.dump(summary, fh, indent=2, ensure_ascii=False)
unreal.log("XSWL_VERIFY SUMMARY " + json.dumps(summary, ensure_ascii=True))
unreal.log("XSWL_VERIFY END ok=" + str(summary["ok"]))
