using UAssetAPI;
using UAssetAPI.UnrealTypes;
using UAssetAPI.Unversioned;
using UAssetAPI.ExportTypes;
using UAssetAPI.PropertyTypes.Objects;
using UAssetAPI.PropertyTypes.Structs;
var map=new Usmap("E:/AceCombat Programs/DeepSeek's Workspace/ac8_dt_tools/AC8.usmap");
UAsset Read(string f)=>new UAsset(f,EngineVersion.VER_UE5_4,map);
var a=Read("registration_staging/Live/Content/Mods/AC8J35/Meshes/SK_J35_Gear.uasset");
var pw=Read("parallel_development/F36-H1/04_Mounts/SP/ref/Live/Content/Mods/PWMkI/V16/Meshes/SK_PWMkI_Gear.uasset");
var su=Read("ac8_reference/Live/Content/Vehicles/Aircraft/PP/PP0021_su57/Skeleton/S_PP0021_su57_GearOn.uasset");
string path="cache/F2native/stage/Live/Content/Mods/AC8J35/Meshes/SK_J35_Gear.uasset";
Directory.CreateDirectory(Path.GetDirectoryName(path)!);
var dst=(NormalExport)a.Exports[0];
if(a.Imports.Count!=7||a.Exports.Count!=1)throw new Exception();
foreach(int i in new[]{1,11}){
 var im=pw.Imports[i];a.Imports.Add(new Import(im.ClassPackage.Value.Value,im.ClassName.Value.Value,new FPackageIndex(-5),im.ObjectName.Value.Value,false,a));
}
var sockets=(ArrayPropertyData)((NormalExport)pw.Exports[0])["Sockets"];
sockets.Name=new FName(a,"Sockets");
dst.Data.Add(sockets);
var points=new Dictionary<string,FVector>{
 ["SOC_Tire_F"]=new FVector(.00003948,45.6963483,-68.7893267),
 ["SOC_Tire_L"]=new FVector(22.59848143,134.33044813,44.05444725),
 ["SOC_Tire_R"]=new FVector(-22.60877664,-134.32126099,-44.05565908),
 ["SOC_Tire_Center_Dual_F"]=new FVector(.00003421,53.4985299,-87.3861141)};
foreach(var pair in points){
 var e=(NormalExport)pw.Exports[a.Exports.Count];
 var d=su.Exports.OfType<NormalExport>().Single(t=>t["SocketName"] is NamePropertyData np && np.Value.ToString()==pair.Key);
 e.Asset=a;e.ObjectName=new FName(a,"SkeletalMeshSocket",a.Exports.Count);
 e.ClassIndex=new FPackageIndex(-8);e.TemplateIndex=new FPackageIndex(-9);
 e.SerializationBeforeCreateDependencies=new(){e.ClassIndex,e.TemplateIndex};
 e.Data=d.Data;
 foreach(var q in e.Data){
 q.Name=new FName(a,q.Name.Value.Value,q.Name.Number);
 if(q is NamePropertyData n)n.Value=new FName(a,n.Value.Value.Value,n.Value.Number);
 }
 ((VectorPropertyData)((StructPropertyData)e["RelativeLocation"]).Value[0]).Value=pair.Value;
 a.Exports.Add(e);a.DependsMap?.Add(Array.Empty<int>());
 dst.CreateBeforeSerializationDependencies.Insert(0,new FPackageIndex(a.Exports.Count));
}
FPropertyTypeName Tag(params string[] names) => new FPropertyTypeName(names.Select((n,i)=>new FPropertyTypeNameNode{Name=new FName(a,n),InnerCount=i+1<names.Length?1:0}).ToList(),true);
sockets.PropertyTypeName=Tag("ArrayProperty","ObjectProperty");
sockets.ArrayType=new FName(a,"ObjectProperty");
foreach(NormalExport e in a.Exports.Skip(1)){
 foreach(var q in e.Data){
 if(q is NamePropertyData)q.PropertyTypeName=Tag("NameProperty");
 if(q is StructPropertyData st){
  st.StructType=new FName(a,st.StructType.Value.Value);
  q.PropertyTypeName=Tag("StructProperty",st.StructType.ToString(),"/Script/CoreUObject");
  q.PropertyTagFlags=(EPropertyTagFlags)8;
 }
 }
}
a.Write(path);
var check=Read(path);
foreach(NormalExport e in check.Exports)Console.WriteLine($"{e.ObjectName} {e["SocketName"]} {e["BoneName"]}");
if(check.Exports.Count!=5||!check.Exports[0].Extras.SequenceEqual(dst.Extras))throw new Exception("mesh mismatch");

