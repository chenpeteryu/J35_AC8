import unreal
import json
import os

BASE = "/Game/F36H1_Candidate"
OUT_JSON = os.path.join(os.path.dirname(os.path.abspath(__file__)), "ue_verify_summary.json")


def main():
    unreal.log("AESM_VERIFY_BEGIN")
    mel = unreal.MaterialEditingLibrary
    summary = {
        "ue_version": unreal.SystemLibrary.get_engine_version(),
        "assets": {},
        "errors": [],
    }
    for name in ("M_AESM_Ripple", "M_AESM_Field_Shell", "M_AESM_Field_Ring"):
        path = BASE + "/" + name
        mat = unreal.EditorAssetLibrary.load_asset(path)
        if mat is None:
            summary["errors"].append("missing " + path)
            continue
        info = {}
        try:
            mel.recompile_material(mat)
            st = mel.get_statistics(mat)
            info["stats"] = {
                "num_vertex_shader_instructions": int(st.get_editor_property("num_vertex_shader_instructions")),
                "num_pixel_shader_instructions": int(st.get_editor_property("num_pixel_shader_instructions")),
                "num_samplers": int(st.get_editor_property("num_samplers")),
                "num_pixel_texture_samples": int(st.get_editor_property("num_pixel_texture_samples")),
                "num_vertex_texture_samples": int(st.get_editor_property("num_vertex_texture_samples")),
            }
        except Exception as e:
            summary["errors"].append("stats " + name + " " + str(e))
        try:
            info["blend_mode"] = str(mat.get_editor_property("blend_mode"))
            info["shading_model"] = str(mat.get_editor_property("shading_model"))
            info["two_sided"] = bool(mat.get_editor_property("two_sided"))
        except Exception as e:
            summary["errors"].append("props " + name + " " + str(e))
        try:
            info["scalar_params"] = [str(x) for x in mel.get_scalar_parameter_names(mat)]
            info["vector_params"] = [str(x) for x in mel.get_vector_parameter_names(mat)]
            info["texture_params"] = [str(x) for x in mel.get_texture_parameter_names(mat)]
        except Exception as e:
            summary["errors"].append("paramnames " + name + " " + str(e))

        # Inspect the actual source expressions feeding the material outputs.
        # (get_material_default_* is stale in this commandlet; expression
        # properties are the authoritative values written to the asset.)
        for prop, key in ((unreal.MaterialProperty.MP_EMISSIVE_COLOR, "emissive"),
                          (unreal.MaterialProperty.MP_OPACITY, "opacity")):
            try:
                node = mel.get_material_property_input_node(mat, prop)
                if node is None:
                    continue
                if node.get_class().get_name() == "MaterialExpressionCustom":
                    node_info = {
                        "node": node.get_name(),
                        "inputs": [str(node.get_editor_property("inputs")[i].get_editor_property("input_name"))
                                   for i in range(len(node.get_editor_property("inputs")))],
                        "code_len": len(node.get_editor_property("code")),
                    }
                    info[key + "_node"] = node_info
                    srcs = mel.get_inputs_for_material_expression(mat, node)
                    for e in srcs:
                        cls = e.get_class().get_name()
                        rec = {"class": cls}
                        for p in ("parameter_name", "default_value", "texture", "sampler_type"):
                            try:
                                val = e.get_editor_property(p)
                                if p in ("texture", "default_value"):
                                    val = str(val)
                                rec[p] = str(val)
                            except Exception:
                                pass
                        info.setdefault(key + "_sources", []).append(rec)
            except Exception as e:
                summary["errors"].append("node " + name + "/" + key + " " + str(e))
        summary["assets"][name] = info

    for mi_name in ("MI_AESM_Field_RingA", "MI_AESM_Field_RingB"):
        path = BASE + "/" + mi_name
        mi = unreal.EditorAssetLibrary.load_asset(path)
        if mi is None:
            summary["errors"].append("missing " + path)
            continue
        pinfo = {}
        try:
            parent = mi.get_editor_property("parent")
            pinfo["parent"] = parent.get_path_name() if parent else None
            pinfo["RingOpacity"] = float(mel.get_material_instance_scalar_parameter_value(mi, "RingOpacity"))
            c = mel.get_material_instance_vector_parameter_value(mi, "RingTint")
            pinfo["RingTint"] = [float(c.r), float(c.g), float(c.b), float(c.a)]
        except Exception as e:
            summary["errors"].append("mi " + mi_name + " " + str(e))
        summary["assets"][mi_name] = pinfo

    # expected checks
    ripple = summary["assets"].get("M_AESM_Ripple", {})
    for p in ("Tint", "TintInner", "InkTint"):
        if p not in ripple.get("vector_params", []):
            summary["errors"].append("ripple missing vector param " + p)
    for p in ("Pulse", "RippleSize", "Opacity", "RippleMagnitude", "UvRadialSpan"):
        if p not in ripple.get("scalar_params", []):
            summary["errors"].append("ripple missing scalar param " + p)
    if "RippleTex" not in ripple.get("texture_params", []):
        summary["errors"].append("ripple missing texture param RippleTex")
    shell = summary["assets"].get("M_AESM_Field_Shell", {})
    for p in ("ShellOpacity", "PulseAmplitude", "PulsePeriod", "PulsePhase", "FieldOpacityScale"):
        if p not in shell.get("scalar_params", []):
            summary["errors"].append("shell missing scalar param " + p)
    if "ShellTint" not in shell.get("vector_params", []):
        summary["errors"].append("shell missing vector param ShellTint")
    ring = summary["assets"].get("M_AESM_Field_Ring", {})
    for p in ("RingOpacity", "PulseAmplitude", "PulsePeriod", "PulsePhase", "FieldOpacityScale"):
        if p not in ring.get("scalar_params", []):
            summary["errors"].append("ring missing scalar param " + p)
    if "RingTint" not in ring.get("vector_params", []):
        summary["errors"].append("ring missing vector param RingTint")

    # explicit texture path check from expression sources
    s = json.dumps(ripple)
    if "T_AESM_Ripple_Radial" not in s:
        summary["errors"].append("ripple does not reference T_AESM_Ripple_Radial")
    if "SAMPLERTYPE_MASKS" not in s:
        summary["errors"].append("ripple texture sampler is not MASKS")
    if ripple.get("emissive_node", {}).get("inputs") and "InkTint" not in ripple["emissive_node"]["inputs"]:
        summary["errors"].append("ripple emissive missing InkTint input")
    if ripple.get("opacity_node", {}).get("inputs") and "UvRadialSpan" not in ripple["opacity_node"]["inputs"]:
        summary["errors"].append("ripple opacity missing UvRadialSpan input")

    summary["ok"] = len(summary["errors"]) == 0
    with open(OUT_JSON, "w", encoding="utf-8") as f:
        json.dump(summary, f, indent=2, ensure_ascii=False)
    unreal.log("AESM_VERIFY_SUMMARY " + json.dumps(summary, ensure_ascii=True))
    unreal.log("AESM_VERIFY_END")


main()
