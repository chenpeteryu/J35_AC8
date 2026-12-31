"""Import the native PL-10 mesh and Endfield texture into UE 5.4 and build the PL10 material."""
import json
import os
from pathlib import Path

import unreal

ROOT = Path(r"E:\AceCombat Programs\J35_AC8\cache\r126f6")
ART = ROOT / "art"
MOD = "/Game/Mods/PL10"
MESHES = MOD + "/Meshes"
MATERIALS = MOD + "/Materials"
TEXTURES = MOD + "/Textures"

ASSETS = unreal.EditorAssetLibrary
TOOLS = unreal.AssetToolsHelpers.get_asset_tools()
report = {}


def import_texture():
    task = unreal.AssetImportTask()
    task.set_editor_property("filename", str(ART / "T_PL10_D.png"))
    task.set_editor_property("destination_path", TEXTURES)
    task.set_editor_property("destination_name", "T_PL10_D")
    task.set_editor_property("automated", True)
    task.set_editor_property("replace_existing", True)
    task.set_editor_property("replace_existing_settings", True)
    task.set_editor_property("save", False)
    TOOLS.import_asset_tasks([task])
    textures = [o for o in task.get_objects() if isinstance(o, unreal.Texture2D)]
    if len(textures) != 1:
        raise RuntimeError("Expected one texture: %s" % [o.get_name() for o in task.get_objects()])
    texture = textures[0]
    texture.set_editor_property("compression_settings", unreal.TextureCompressionSettings.TC_DEFAULT)
    texture.set_editor_property("srgb", True)
    if not ASSETS.save_loaded_asset(texture, only_if_is_dirty=False):
        raise RuntimeError("Cannot save texture")
    report["texture"] = {
        "path": texture.get_path_name(),
        "size": [texture.blueprint_get_size_x(), texture.blueprint_get_size_y()],
    }
    return texture


def build_material(texture):
    path = MATERIALS + "/M_PL10"
    if ASSETS.does_asset_exist(path):
        if not ASSETS.delete_asset(path):
            raise RuntimeError("Cannot replace existing M_PL10")
    material = TOOLS.create_asset("M_PL10", MATERIALS, unreal.Material, unreal.MaterialFactoryNew())
    if not isinstance(material, unreal.Material):
        raise RuntimeError("Cannot create M_PL10")
    lib = unreal.MaterialEditingLibrary
    sample = lib.create_material_expression(material, unreal.MaterialExpressionTextureSample, -420, -120)
    sample.set_editor_property("texture", texture)
    mask = lib.create_material_expression(material, unreal.MaterialExpressionVertexColor, -420, 80)
    blend = lib.create_material_expression(material, unreal.MaterialExpressionLinearInterpolate, -100, -80)
    blend.set_editor_property("const_b", 0.004)
    lib.connect_material_expressions(sample, "RGB", blend, "A")
    lib.connect_material_expressions(mask, "R", blend, "Alpha")
    lib.connect_material_property(blend, "", unreal.MaterialProperty.MP_BASE_COLOR)
    roughness = lib.create_material_expression(material, unreal.MaterialExpressionConstant, -320, 120)
    roughness.set_editor_property("r", 0.62)
    lib.connect_material_property(roughness, "", unreal.MaterialProperty.MP_ROUGHNESS)
    metallic = lib.create_material_expression(material, unreal.MaterialExpressionConstant, -320, 210)
    metallic.set_editor_property("r", 0.15)
    lib.connect_material_property(metallic, "", unreal.MaterialProperty.MP_METALLIC)
    lib.recompile_material(material)
    if not ASSETS.save_loaded_asset(material, only_if_is_dirty=False):
        raise RuntimeError("Cannot save material")
    report["material"] = material.get_path_name()
    return material


def add_simple_collision(mesh):
    """The stock missile mesh carries a small simple-collision primitive; the game's
    hit detection does not use the triangle mesh. Try the editor scripting helpers,
    then fall back to writing a box element directly into the body setup."""
    attempts = []
    try:
        lib = unreal.EditorStaticMeshLibrary
        lib.add_simple_collisions(mesh, unreal.ScriptingCollisionShapeType.NDX_CONVEX)
        attempts.append("EditorStaticMeshLibrary.NDX_CONVEX")
    except Exception as error:
        attempts.append("EditorStaticMeshLibrary failed: " + repr(error))
    if not collision_counts(mesh)["total"]:
        try:
            subsystem = unreal.get_editor_subsystem(unreal.StaticMeshEditorSubsystem)
            subsystem.add_simple_collisions(mesh, unreal.ScriptingCollisionShapeType.NDX_CONVEX)
            attempts.append("StaticMeshEditorSubsystem.NDX_CONVEX")
        except Exception as error:
            attempts.append("StaticMeshEditorSubsystem failed: " + repr(error))
    if not collision_counts(mesh)["total"]:
        try:
            body = mesh.get_editor_property("body_setup")
            agg = body.get_editor_property("agg_geom")
            box = unreal.KBoxElem()
            bounds = mesh.get_bounds()
            extent = bounds.box_extent
            box.set_editor_property("x", extent.x)
            box.set_editor_property("y", extent.y)
            box.set_editor_property("z", extent.z)
            box.set_editor_property("collision_type", unreal.CollisionTraceFlag.CTF_USE_SIMPLE_AS_COMPLEX)
            agg.set_editor_property("box_elems", [box])
            body.set_editor_property("agg_geom", agg)
            attempts.append("direct KBoxElem")
        except Exception as error:
            attempts.append("direct KBoxElem failed: " + repr(error))
    return attempts


def collision_counts(mesh):
    counts = {"sphere_elems": 0, "box_elems": 0, "convex_elems": 0, "sphyl_elems": 0}
    try:
        body = mesh.get_editor_property("body_setup")
        if body:
            agg = body.get_editor_property("agg_geom")
            for key in counts:
                counts[key] = len(agg.get_editor_property(key))
    except Exception as error:  # pragma: no cover - diagnostic path
        counts["error"] = repr(error)
    counts["total"] = sum(counts[k] for k in ("sphere_elems", "box_elems", "convex_elems", "sphyl_elems"))
    return counts


def import_mesh(material):
    options = unreal.FbxImportUI()
    options.set_editor_property("automated_import_should_detect_type", False)
    options.set_editor_property("mesh_type_to_import", unreal.FBXImportType.FBXIT_STATIC_MESH)
    options.set_editor_property("import_as_skeletal", False)
    options.set_editor_property("import_mesh", True)
    options.set_editor_property("import_animations", False)
    options.set_editor_property("import_materials", False)
    options.set_editor_property("import_textures", False)
    settings = options.get_editor_property("static_mesh_import_data")
    settings.set_editor_property("convert_scene", True)
    settings.set_editor_property("convert_scene_unit", True)
    settings.set_editor_property("force_front_x_axis", True)
    settings.set_editor_property("combine_meshes", True)
    settings.set_editor_property("auto_generate_collision", True)
    settings.set_editor_property("import_uniform_scale", 1.0)
    settings.set_editor_property("vertex_color_import_option", unreal.VertexColorImportOption.REPLACE)
    settings.set_editor_property("import_rotation", unreal.Rotator(yaw=90.0))

    task = unreal.AssetImportTask()
    task.set_editor_property("filename", str(ART / "SM_PL10.fbx"))
    task.set_editor_property("destination_path", MESHES)
    task.set_editor_property("destination_name", "SM_PL10")
    task.set_editor_property("automated", True)
    task.set_editor_property("replace_existing", True)
    task.set_editor_property("replace_existing_settings", True)
    task.set_editor_property("save", False)
    task.set_editor_property("options", options)
    if ASSETS.does_asset_exist(MESHES + "/SM_PL10"):
        if not ASSETS.delete_asset(MESHES + "/SM_PL10"):
            raise RuntimeError("Cannot replace existing SM_PL10")
    TOOLS.import_asset_tasks([task])
    meshes = [o for o in task.get_objects() if isinstance(o, unreal.StaticMesh)]
    if len(meshes) != 1:
        raise RuntimeError("Expected one static mesh: %s" % [o.get_name() for o in task.get_objects()])
    mesh = meshes[0]
    slots = mesh.get_editor_property("static_materials")
    if not slots:
        raise RuntimeError("No material slots on SM_PL10")
    updated = [slot.copy() for slot in slots]
    for slot in updated:
        slot.set_editor_property("material_interface", material)
    mesh.set_editor_property("static_materials", updated)
    collision_attempts = add_simple_collision(mesh)
    if not ASSETS.save_loaded_asset(mesh, only_if_is_dirty=False):
        raise RuntimeError("Cannot save mesh")
    bounds = mesh.get_bounds()
    extent = bounds.box_extent
    collision = collision_counts(mesh)
    collision["attempts"] = collision_attempts
    if not collision["total"]:
        raise RuntimeError("SM_PL10 has no simple collision: " + repr(collision_attempts))
    report["mesh"] = {
        "path": mesh.get_path_name(),
        "dimensions_cm": [2 * extent.x, 2 * extent.y, 2 * extent.z],
        "origin_cm": [bounds.origin.x, bounds.origin.y, bounds.origin.z],
        "triangles": mesh.get_num_triangles(0),
        "material_slots": len(slots),
        "simple_collision": collision,
    }
    return mesh


texture = import_texture()
material = build_material(texture)
import_mesh(material)
out = ROOT / "cache" / "ue_import_report.json"
out.parent.mkdir(parents=True, exist_ok=True)
out.write_text(json.dumps(report, indent=2), encoding="utf-8")
unreal.log("PL10 import report: " + json.dumps(report))




