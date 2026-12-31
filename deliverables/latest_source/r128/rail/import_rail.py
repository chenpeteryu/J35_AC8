import unreal as u
from pathlib import Path
D=Path(__file__).resolve().parent
task=u.AssetImportTask()
for k,v in dict(filename=str(D/'SM_J35_SP_Rails.fbx'),destination_path='/Game/Mods/AC8J35/SPRack',automated=True,replace_existing=True,save=True).items():task.set_editor_property(k,v)
opt=u.FbxImportUI()
for k,v in dict(import_materials=False,import_textures=False,import_as_skeletal=False,import_mesh=True).items():opt.set_editor_property(k,v)
data=opt.static_mesh_import_data
for k,v in dict(combine_meshes=True,auto_generate_collision=False,force_front_x_axis=True,convert_scene=True,convert_scene_unit=True).items():data.set_editor_property(k,v)
task.set_editor_property('options',opt)
u.AssetToolsHelpers.get_asset_tools().import_asset_tasks([task])
m=u.load_asset('/Game/Mods/AC8J35/SPRack/SM_J35_SP_Rails')
assert m
extent=m.get_bounds().box_extent
u.log('RAIL_CHECK '+str(extent))
assert 76<extent.x<78 and 5<extent.y<7 and 42<extent.z<44
u.EditorAssetLibrary.save_loaded_asset(m,False)

