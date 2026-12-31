import unreal as u
L=u.MaterialEditingLibrary
sv=u.load_asset('/Game/NukeBaked/NukeGoldenE1')
assert sv.get_num_frames()==289
m=u.AssetToolsHelpers.get_asset_tools().create_asset('M_J35E1','/Game/NukeBaked',u.Material,u.MaterialFactoryNew())
m.set_editor_property('material_domain',u.MaterialDomain.MD_VOLUME)
m.set_editor_property('blend_mode',u.BlendMode.BLEND_ADDITIVE)
def node(name,x,y,**kw):
 a=L.create_material_expression(m,getattr(u,'MaterialExpression'+name),x,y)
 for k,v in kw.items(): a.set_editor_property(k,v)
 return a
s=node('SparseVolumeTextureSampleParameter',-900,0,sparse_volume_texture=sv,parameter_name='E1')
u.log('E1 outputs '+str(L.get_material_expression_output_names(s)) if hasattr(L,'get_material_expression_output_names') else 'E1 sample')
def link(a,b,i,out=''):
 assert L.connect_material_expressions(a,out,b,i),(out,i)
def mask(y,alpha):
 a=node('ComponentMask',-640,y,r=not alpha,g=not alpha,b=not alpha,a=alpha)
 link(s,a,'')
 return a
d=node('Multiply',-420,150,const_b=0.0001)
link(mask(150,True),d,'A')
e=node('Multiply',-180,-100)
link(mask(-100,False),e,'A')
link(d,e,'B')
assert L.connect_material_property(d,'',u.MaterialProperty.MP_SUBSURFACE_COLOR)
assert L.connect_material_property(e,'',u.MaterialProperty.MP_EMISSIVE_COLOR)
L.recompile_material(m)
assert u.EditorAssetLibrary.save_loaded_asset(m)
