extends RefCounted
## Campaign-owned templates reconstructed from the existing Mixed authoring inputs.
## No residential scene, catalog, materials or accepted sources are edited.
const Sprays = preload("res://codigo/mundo/residencial/residential_leaf_bearing_sprays.gd")
const Builder = preload("res://codigo/mundo/residencial/residential_garden_structure.gd")
const Mixed = preload("res://codigo/mundo/residencial/residential_mixed_leaf_profiles.gd")
var templates: Array[Dictionary] = []
var inventory: Dictionary = {}

func prepare() -> void:
    if not templates.is_empty(): return
    var layout: Dictionary = JSON.parse_string(FileAccess.get_file_as_string(Sprays.LAYOUT))
    var mixed: Dictionary = JSON.parse_string(FileAccess.get_file_as_string(Mixed.LAYOUT))
    var pale_profiles: Dictionary = JSON.parse_string(FileAccess.get_file_as_string("res://dados/mundo/layered_planting.json"))
    var green_profiles: Dictionary = JSON.parse_string(FileAccess.get_file_as_string(Mixed.PROFILES))
    assert(layout.colonies.size()==6 and int(layout.roots_per_colony)==3)
    var pale := StandardMaterial3D.new()
    pale.resource_name="Authored_opaque_leaf_PBR"
    pale.albedo_texture=load(Builder.ALPHA)
    pale.cull_mode=BaseMaterial3D.CULL_DISABLED
    pale.normal_enabled=true
    pale.normal_texture=load(Builder.NORMAL)
    pale.roughness_texture=load(Builder.ARM)
    pale.roughness_texture_channel=BaseMaterial3D.TEXTURE_CHANNEL_GREEN
    pale.roughness=1.0
    var green: StandardMaterial3D=pale.duplicate()
    green.albedo_texture=load("res://assets/residential_quality/plants/periwinkle_plant/textures/periwinkle_plant_albedo_alpha_1k.png")
    green.normal_texture=load("res://assets/residential_quality/plants/periwinkle_plant/textures/periwinkle_plant_nor_gl_1k.jpg")
    green.roughness_texture=load("res://assets/residential_quality/plants/periwinkle_plant/textures/periwinkle_plant_arm_1k.jpg")
    assert(pale.albedo_texture!=null and green.albedo_texture!=null)
    var leaf_meshes: Dictionary={}
    for i in 4:
        leaf_meshes["Retained_%d"%i]={"mesh":Builder._leaf_mesh(pale_profiles.leaf_profiles.profiles[i],pale),"material":pale}
        leaf_meshes["Green_%d"%i]={"mesh":Builder._leaf_mesh(green_profiles.profiles[i],green),"material":green}
    var wood:=CylinderMesh.new()
    wood.height=1.0
    wood.bottom_radius=1.0
    wood.top_radius=0.72
    wood.radial_segments=6
    wood.rings=1
    var bark:=StandardMaterial3D.new()
    bark.albedo_color=Color(0.22,0.19,0.12)
    bark.roughness=0.95
    var graph=Sprays.new()
    graph._colonies=layout.colonies
    graph._rng=RandomNumberGenerator.new()
    graph._rng.seed=int(layout.seed)
    for colony in 6:
        for ri in 3: graph.shrub(layout.colonies[colony],colony*3+ri,ri)
    graph.apply_colony_footprints()
    for i in 18: templates.append({"id":i,"root":Vector3.ZERO,"edges":[],"leaves":[],"buckets":{},"radius":0.0})
    var local_indices: Dictionary={}
    for i in graph.branch_ledger.size():
        var edge:Dictionary=graph.branch_ledger[i]
        var template:Dictionary=templates[int(edge.plant)]
        if int(edge.parent)<0:template.root=Vector3(edge.a)
        var local_index:int=template.edges.size()
        local_indices[i]=local_index
        var parent:int=-1 if int(edge.parent)<0 else int(local_indices[int(edge.parent)])
        var pose:Transform3D=graph._branches[i]
        pose.origin-=Vector3(template.root)
        if not template.buckets.has("Branches"):
            template.buckets.Branches={"mesh":wood,"material":bark,"poses":[]}
        var index:int=template.buckets.Branches.poses.size()
        template.buckets.Branches.poses.append(pose)
        template.edges.append({"a":Vector3(edge.a)-Vector3(template.root),"b":Vector3(edge.b)-Vector3(template.root),"parent":parent,"children":[],"bucket":"Branches","index":index,"local_pose":pose})
        if parent>=0:template.edges[parent].children.append(local_index)
    var classifier=Mixed.new()
    for leaf:Dictionary in graph.leaf_ledger:
        var edge:Dictionary=graph.branch_ledger[int(leaf.parent)]
        var template:Dictionary=templates[int(edge.plant)]
        var pose:Transform3D=graph._leaves[int(leaf.group)][int(leaf.index)]
        var cohort:String="Green" if classifier.nearest_colony(pose.origin,mixed.colonies) in [0,3,5] else "Retained"
        var key:String="%s_%d"%[cohort,int(leaf.group)]
        if not template.buckets.has(key):template.buckets[key]={"mesh":leaf_meshes[key].mesh,"material":leaf_meshes[key].material,"poses":[]}
        pose.origin-=Vector3(template.root)
        var index:int=template.buckets[key].poses.size()
        template.buckets[key].poses.append(pose)
        template.leaves.append({"parent":int(local_indices[int(leaf.parent)]),"source_pose":pose,"bucket":key,"index":index})
        template.radius=maxf(float(template.radius),pose.origin.length()+0.25)
    inventory={"templates":templates.size(),"branches":graph.branch_ledger.size(),"leaves":graph.leaf_ledger.size(),"source":"existing authored Mixed graph, source UV silhouettes and PBR map sets"}
    assert(inventory.leaves==47374)

func instantiate(parent:Node3D,template_id:int,pose:Transform3D) -> Node3D:
    prepare()
    var shrub=load("res://codigo/mundo/vegetacao/campaign_shrub_contact.gd").new()
    shrub.name="CampaignShrub_%02d"%template_id
    shrub.transform=pose
    parent.add_child(shrub)
    shrub.configure(templates[template_id])
    return shrub
