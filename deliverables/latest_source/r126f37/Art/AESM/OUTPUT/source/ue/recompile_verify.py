import unreal


def main():
    unreal.log("AESM_RECOMPILE_BEGIN")
    mel = unreal.MaterialEditingLibrary
    for path in ("/Game/F36H1_Candidate/M_AESM_Ripple",
                 "/Game/F36H1_Candidate/M_AESM_Field_Shell",
                 "/Game/F36H1_Candidate/M_AESM_Field_Ring"):
        mat = unreal.EditorAssetLibrary.load_asset(path)
        unreal.log("LOAD " + str(mat))
        try:
            node = mel.get_material_property_input_node(mat, unreal.MaterialProperty.MP_OPACITY)
            unreal.log("OPNODE " + str(node))
        except Exception as e:
            unreal.log("OPNODE_ERR %s" % e)
        try:
            ok = mel.recompile_material(mat)
            unreal.log("RECOMPILE_RET %s" % str(ok))
        except Exception as e:
            unreal.log("RECOMPILE_ERR %s" % e)
        try:
            log = mel.get_statistics(mat)
            unreal.log("STATS " + str(log))
        except Exception as e:
            unreal.log("STATS_ERR %s" % e)
        try:
            unreal.EditorAssetLibrary.save_loaded_asset(mat, False)
        except Exception as e:
            unreal.log("SAVE_ERR %s" % e)
    unreal.log("AESM_RECOMPILE_END")


main()
