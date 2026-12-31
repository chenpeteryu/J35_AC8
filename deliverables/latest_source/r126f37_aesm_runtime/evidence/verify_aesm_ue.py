import unreal
import json

NS = "/Game/Mods/AESM/FX"
OUT = r"E:\AceCombat Programs\DeepSeek's Workspace\F36-H1-02_AESM\02_AESM\work\aesm_integration\ue_verify_report.json"


def vec(v):
    return [v.x, v.y, v.z]


def main():
    unreal.log("AESM_UVE_BEGIN")
    mel = unreal.MaterialEditingLibrary
    report = {"materials": {}, "meshes": {}, "blueprints": {}, "errors": []}

    for name in ("M_AESM_Ripple", "M_AESM_Ripple_Runtime", "M_AESM_Field_Shell", "M_AESM_Field_Ring"):
        mat = unreal.EditorAssetLibrary.load_asset(NS + "/" + name)
        if mat is None:
            report["errors"].append("missing material " + name)
            continue
        mel.recompile_material(mat)
        st = mel.get_statistics(mat)
        info = {
            "blend_mode": str(mat.get_editor_property("blend_mode")),
            "shading_model": str(mat.get_editor_property("shading_model")),
            "two_sided": bool(mat.get_editor_property("two_sided")),
            "scalar": [str(x) for x in mel.get_scalar_parameter_names(mat)],
            "vector": [str(x) for x in mel.get_vector_parameter_names(mat)],
            "texture": [str(x) for x in mel.get_texture_parameter_names(mat)],
            "pixel_instructions": int(st.get_editor_property("num_pixel_shader_instructions")),
            "samplers": int(st.get_editor_property("num_samplers")),
        }
        for prop, key in ((unreal.MaterialProperty.MP_EMISSIVE_COLOR, "emissive"),
                          (unreal.MaterialProperty.MP_OPACITY, "opacity")):
            node = mel.get_material_property_input_node(mat, prop)
            if node is None:
                continue
            cinfo = {"class": node.get_class().get_name(), "name": node.get_name()}
            if node.get_class().get_name() == "MaterialExpressionCustom":
                cinfo["inputs"] = [str(node.get_editor_property("inputs")[i].get_editor_property("input_name"))
                                   for i in range(len(node.get_editor_property("inputs")))]
                cinfo["code_len"] = len(node.get_editor_property("code"))
                cinfo["code_prefix"] = node.get_editor_property("code")[:120]
            info[key] = cinfo
        report["materials"][name] = info

    for name in ("SM_AESM_Ripple_Card", "SM_AESM_Field_Sphere", "SM_AESM_Field_Ring"):
        mesh = unreal.EditorAssetLibrary.load_asset(NS + "/Meshes/" + name)
        if mesh is None:
            report["errors"].append("missing mesh " + name)
            continue
        b = mesh.get_bounds()
        slots = mesh.get_editor_property("static_materials")
        report["meshes"][name] = {
            "extent_cm": vec(b.box_extent),
            "origin_cm": vec(b.origin),
            "slot_materials": [str(s.get_editor_property("material_interface")) for s in slots],
        }

    tree = unreal.get_engine_subsystem(unreal.SubobjectDataSubsystem)
    data = unreal.SubobjectDataBlueprintFunctionLibrary
    for name in ("BP_AESM_Field", "BP_AESM_Ripple"):
        bp = unreal.EditorAssetLibrary.load_asset(NS + "/" + name)
        if bp is None:
            report["errors"].append("missing blueprint " + name)
            continue
        info = {"generated_class": bp.generated_class().get_path_name() if bp.generated_class() else None,
                "components": []}
        handles = tree.k2_gather_subobject_data_for_blueprint(bp)
        for handle in handles:
            obj = data.get_object(data.get_data(handle))
            if obj is None:
                continue
            row = {"name": obj.get_name(), "class": obj.get_class().get_name()}
            if isinstance(obj, unreal.StaticMeshComponent):
                try:
                    rot = obj.get_editor_property("relative_rotation")
                    row["relative_rotation"] = [rot.pitch, rot.yaw, rot.roll]
                    row["relative_location"] = vec(obj.get_editor_property("relative_location"))
                    row["relative_scale"] = vec(obj.get_editor_property("relative_scale3d"))
                    row["component_tags"] = [str(x) for x in obj.get_editor_property("component_tags")]
                    row["cast_shadow"] = bool(obj.get_editor_property("cast_shadow"))
                    row["mobility"] = str(obj.get_editor_property("mobility"))
                    sm = obj.get_editor_property("static_mesh")
                    row["static_mesh"] = sm.get_path_name() if sm else None
                    mats = []
                    for idx in range(obj.get_num_materials()):
                        m = obj.get_material(idx)
                        mats.append(m.get_path_name() if m else None)
                    row["materials"] = mats
                except Exception as e:
                    report["errors"].append("component " + name + " " + str(e))
            info["components"].append(row)
        report["blueprints"][name] = info

    report["ok"] = len(report["errors"]) == 0
    with open(OUT, "w", encoding="utf-8") as f:
        json.dump(report, f, indent=2, ensure_ascii=False)
    unreal.log("AESM_UVE_SUMMARY " + json.dumps(report, ensure_ascii=True))
    unreal.log("AESM_UVE_END")


main()
