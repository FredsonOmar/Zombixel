extends "res://cenas/prototipos/agua/campaign_flood_renderer.gd"
## Experimental adapter: water only, existing streamed ground and collision are retained.
const WET := preload("res://cenas/prototipos/agua/campaign_flood_wet_overlay_v53.gdshader")
const OPTICS := preload("res://cenas/prototipos/agua/campaign_flood_surface_v100.gdshader")
var overlays: Dictionary = {}
var profile_water:=false
var profile_sync:=false
var sync_calls:=0
var sync_resident_us:=0
var sync_contact_us:=0
var sync_overlay_us:=0
var sync_field_us:=0
var sync_total_us:=0
var bulk_fields:=true
var fast_flow_pack:=true
var fast_static_pack:=true
var fast_fused_pack:=true
var fused_pack_calls:=0
var static_pack_bed:=PackedByteArray()
var static_pack_solid:=PackedByteArray()
var static_pack_template:=PackedFloat32Array()
var fast_empty_aux_fields:=true
var fast_deposit_pack:=false
var profile_tracer_pack:=false
var profile_refresh_phases:=false
var skip_equal_field_uploads:=false
var fast_dry_field_reuse:=true
var fast_dry_deposit_reuse:=true
var fast_residual_soil_reuse:=false
var fast_sparse_soil_pack:=true
var fast_surface_free_pack:=true
var fast_sparse_wetness_pack:=false
var sparse_wetness_packs:=0
var surface_free_packs:=0
var static_pack_highest:=0.0
var sparse_soil_packs:=0
var residual_soil_water_key:=PackedByteArray()
var residual_soil_capacity_key:=PackedByteArray()
var residual_soil_skips:=0
var residual_soil_builds:=0
var dry_deposit_key:=PackedByteArray()
var dry_deposit_skips:=0
var dry_deposit_builds:=0
var dry_state_valid:=false
var dry_flow_valid:=false
var dry_state_highest:=0.0
var dry_state_skips:=0
var dry_flow_skips:=0
var zero_wet_source:=PackedByteArray()
var refresh_pack_us:=0
var refresh_rain_us:=0
var refresh_rain_sync_us:=0
var refresh_rain_detail_us:=0
var fast_detail_selection:=true
var refresh_canopy_us:=0
var refresh_tail_us:=0
var packed_upload_us:=0
var packed_upload_calls:=0
var packed_upload_skips:=0
var packed_upload_bytes:=0
var tracer_pack_us:=0
var deposit_pack_calls:=0
var zero_aux_source:=PackedByteArray()
var tracer_is_zero:=false
var soil_is_zero:=false
var tracer_uploads:=0
var soil_uploads:=0
var field_us:=0
var field_calls:=0
var contact_us:=0
var contact_calls:=0
var wet_mat: ShaderMaterial
var exposure_texture: ImageTexture
const RAIN := preload("res://cenas/prototipos/agua/campaign_rain_visual.gd")
var rain_material: ShaderMaterial
const DRIPS:=preload("res://cenas/prototipos/agua/campaign_canopy_drips.gd")
var drip_material: ShaderMaterial
var drip_image: Image
var drip_texture: ImageTexture
var drip_routes: Dictionary={}
var drip_selected: Array[int]=[]
var residual_drips_enabled:=true
var cache_residual_field:=true
var drip_cache_valid:=false
var drip_cached_water:=PackedFloat64Array()
var drip_cached_active: Dictionary={}
var drip_field_builds:=0
var drip_field_uploads:=0
var canopy_wetness=preload("res://cenas/prototipos/agua/campaign_canopy_wetness.gd").new()
var rain_shelter_image: Image
var rain_shelter_texture: ImageTexture
const RAIN_SHELTER:=preload("res://cenas/prototipos/agua/campaign_rain_shelter.gd")
var rain_visual_enabled := true
var rain_cells: Dictionary = {}
var soil_image: Image
var soil_texture: ImageTexture
var flow_image: Image
var flow_texture: ImageTexture
var tracer_image: Image
var tracer_texture: ImageTexture
const CONTACT := preload("res://cenas/prototipos/agua/campaign_flood_contact.gd")
var contact_fx: Node3D
const CONTACT_MESH:=preload("res://cenas/prototipos/agua/campaign_flood_contact_mesh.gd")
var contact_detail_enabled:=true
var contact_detail_region:=Rect2i()
var contact_detail_locked:=false
var rain_detail_enabled:=true
var rain_detail_active:=false
var rain_detail_region:=Rect2i()
var detail_builds:=0
var detail_cache_hits:=0
var canonical_detail_cache:=true
var fast_dense_detail_points:=true
# Only immutable render resources, not nodes or hydraulic state.
const DORMANT_LIMIT:=2
const DORMANT_BYTES:=6*1024*1024
var dormant_enabled:=true
var dormant: Dictionary={}
var dormant_bytes:=0
var base_builds:=0
var base_reuses:=0
var rain_builds:=0
var fast_rain_build:=true
var fast_cold_rain:=true
var fast_direct_rain_pack:=true
var share_rain_quad:=true
var shared_rain_quad: ArrayMesh
var rain_quad_builds:=0
var rain_reuses:=0
var detail_mesh_us:=0
var rain_detail_retry:=0
# Separate from planar budget: rain geometry may be active without reflection passes.
var rain_geometry_budget=preload("res://cenas/prototipos/agua/campaign_flood_render_budget.gd").new()
var rain_detail_suppressed:=false

func observe_rain_geometry_budget(dt: float) -> void:
	rain_geometry_budget.observe(dt,rain_detail_active and not chunks.is_empty())
	var suppress: bool=rain_geometry_budget.enabled and rain_geometry_budget.tier==2
	if suppress==rain_detail_suppressed: return
	rain_detail_suppressed=suppress
	if rain_detail_active and not contact_detail_locked:
		set_contact_detail(rain_detail_region if not suppress else Rect2i())

# Select a single bounded wet/exposed region. Stable for the storm, rather
# than following every drop or moving the tessellation every frame.
func choose_rain_detail() -> Rect2i:
	var best_score:=0
	var best:=Rect2i()
	var span:=Vector2i(mini(16,grid.size.x),mini(16,grid.size.y))
	var end:=Vector2i(grid.size)-span
	var xs: Array[int]=[]
	var zs: Array[int]=[]
	for x in range(0,end.x+1,8): xs.append(x)
	for z in range(0,end.y+1,8): zs.append(z)
	if xs.back()!=end.x: xs.append(end.x)
	if zs.back()!=end.y: zs.append(end.y)
	# Summed-area table: each hydraulic cell is examined exactly once.
	var stride: int=grid.size.x+1
	var prefix:=PackedInt32Array()
	prefix.resize(stride*(grid.size.y+1))
	if fast_detail_selection:
		var solid: PackedByteArray=grid.solid
		var exposed: PackedByteArray=grid.rain_exposed
		var water: PackedFloat64Array=grid.water
		var width: int=grid.size.x
		var height: int=grid.size.y
		var threshold: float=0.035*grid.AREA
		for z in height:
			var row_sum:=0
			var row:=z*width
			var prev:=z*stride+1
			var next:=prev+stride
			for x in width:
				var i:=row+x
				if solid[i]==0 and exposed[i]!=0 and water[i]>threshold: row_sum+=1
				prefix[next+x]=prefix[prev+x]+row_sum
		if prefix[-1]==0: return best
	else:
		for z in grid.size.y:
			var row_sum:=0
			for x in grid.size.x:
				var i: int=z*grid.size.x+x
				if grid.solid[i]==0 and grid.rain_exposed[i]!=0 and grid.water[i]>0.035*grid.AREA: row_sum+=1
				prefix[(z+1)*stride+x+1]=prefix[z*stride+x+1]+row_sum
	for z in zs:
		for x in xs:
			var score: int=prefix[(z+span.y)*stride+x+span.x]-prefix[z*stride+x+span.x]-prefix[(z+span.y)*stride+x]+prefix[z*stride+x]
			if score>best_score:
				best_score=score
				best=Rect2i(Vector2i(x,z)*2,span*2)
	return best

func update_rain_detail() -> void:
	var rate: float=grid.rain_rate if grid.weather_surface else 0.0
	if not rain_detail_enabled or rate<15.0:
		rain_detail_retry=0
		if rain_detail_active:
			rain_detail_active=false
			rain_geometry_budget.reset()
			rain_detail_suppressed=false
			rain_detail_region=Rect2i()
			if not contact_detail_locked: set_contact_detail(Rect2i())
		return
	if chunks.is_empty(): return
	if not rain_detail_active and rate>=35.0:
		if rain_detail_retry>0:
			rain_detail_retry-=1
			return
		rain_detail_retry=5
		rain_detail_region=choose_rain_detail()
		rain_detail_active=rain_detail_region.has_area()
	if rain_detail_active and not contact_detail_locked:
		set_contact_detail(rain_detail_region if not rain_detail_suppressed else Rect2i())

func detail_mesh(water: MeshInstance3D,patch: Rect2,region: Rect2i) -> ArrayMesh:
	var base: ArrayMesh=water.get_meta("base_mesh")
	if not region.has_area(): return base
	# Only the region within one coarse cell of this patch can change its mesh.
	var cache_key:=region
	if canonical_detail_cache:
		var offset:=Vector2i(((patch.position-grid.origin)/CONTACT_MESH.STEP).round())
		var dims:=Vector2i((patch.size/CONTACT_MESH.STEP).round())
		cache_key=region.intersection(Rect2i(offset,dims).grow(1))
		if not cache_key.has_area(): return base
	var cache: Dictionary=water.get_meta("detail_cache",{})
	if cache.has(cache_key):
		detail_cache_hits+=1
		return cache[cache_key]
	var start:=Time.get_ticks_usec() if profile_water else 0
	var mesh:=CONTACT_MESH.build(base,patch,grid.origin,Vector2(grid.size)*grid.DX,region,true,fast_dense_detail_points)
	if profile_water: detail_mesh_us+=Time.get_ticks_usec()-start
	if mesh!=base:
		detail_builds+=1
		# Two variants per resident patch; base is retained separately.
		if cache.size()>=2: cache.erase(cache.keys()[0])
		cache[cache_key]=mesh
		water.set_meta("detail_cache",cache)
	return mesh

func patch_rect(key: Vector2i) -> Rect2:
	return Rect2(grid.origin,Vector2(grid.size)*grid.DX).intersection(Rect2(Vector2(key)*grid.layout.CHUNK,Vector2.ONE*grid.layout.CHUNK))

func set_contact_detail(region: Rect2i) -> void:
	if region==contact_detail_region: return
	contact_detail_region=region
	for key in chunks:
		var water: MeshInstance3D=chunks[key].get_node("FloodSurface")
		var patch:=patch_rect(key)
		var next:=detail_mesh(water,patch,region)
		if water.mesh!=next: water.mesh=next

func update_contact_detail() -> void:
	if not contact_detail_enabled:
		contact_detail_locked=false
		set_contact_detail(rain_detail_region if rain_detail_active and not rain_detail_suppressed else Rect2i())
		return
	var count: int=water_mat.get_shader_parameter("contact_count")
	if count==0:
		contact_detail_locked=false
		if rain_detail_active: set_contact_detail(rain_detail_region if not rain_detail_suppressed else Rect2i())
		return
	if contact_detail_locked: return
	var event:=Vector4.ZERO
	var found:=false
	for i in count:
		if contact_fx.wave_motion[i].w<=0.035: continue
		event=contact_fx.wave_events[i]
		found=true
		break
	if not found: return
	var local:=Vector2(event.x,event.y)
	var cell:=Vector2i((local/CONTACT_MESH.STEP).floor())
	# Keep the previous area if it still covers the travelling pulse.
	if contact_detail_region.size.x<=16 or contact_detail_region.size.y<=16 or not contact_detail_region.grow(-8).has_point(cell):
		set_contact_detail(CONTACT_MESH.region_for(local,Vector2(grid.size)*grid.DX))
	contact_detail_locked=true
const PLANAR := preload("res://cenas/prototipos/agua/campaign_flood_planar.gd")
var planar: Node3D
var secondary_planar: Node3D
const AUTO_PLANAR := preload("res://cenas/prototipos/agua/campaign_flood_auto_planar.gd")
const RENDER_BUDGET:=preload("res://cenas/prototipos/agua/campaign_flood_render_budget.gd")
var render_budget=RENDER_BUDGET.new()
var automatic_planar:=false
var automatic_roots: Array=[]
var actor_roots: Array[WeakRef]=[]

func set_reflection_actors(actors: Array) -> void:
	actor_roots.clear()
	for actor in actors:
		if is_instance_valid(actor) and actor is Node3D:
			actor_roots.append(weakref(actor))
			if actor_roots.size()>=32: break
const SKY_REFLECTION:=preload("res://cenas/prototipos/agua/campaign_flood_sky_reflection.gd")
var sky_reflection=SKY_REFLECTION.new()
var sky_sun: DirectionalLight3D
var sky_moon: DirectionalLight3D
var automatic_sun: DirectionalLight3D

func sync_sky_reflection(camera: Camera3D) -> void:
	var env: Environment=null
	if is_instance_valid(camera):
		env=camera.environment
		if env==null: env=camera.get_world_3d().environment
	sky_reflection.sync(water_mat,env,sky_sun if is_instance_valid(sky_sun) else automatic_sun,sky_moon)
	if rain_material!=null:
		var light: DirectionalLight3D=sky_sun if is_instance_valid(sky_sun) else automatic_sun
		if is_instance_valid(sky_moon) and sky_moon.visible and (not is_instance_valid(light) or not light.visible or sky_moon.light_energy>light.light_energy):
			light=sky_moon
		var direct:=Vector3.ZERO
		var direction:=Vector3.UP
		if is_instance_valid(light) and light.visible:
			direction=light.global_transform.basis.z.normalized()
			direct=Vector3(light.light_color.r,light.light_color.g,light.light_color.b)*light.light_energy
		var ambient:=Vector3(0.45,0.45,0.45)
		if env!=null:
			var color:=env.ambient_light_color
			if env.ambient_light_source==Environment.AMBIENT_SOURCE_SKY and env.sky!=null and env.sky.sky_material is ProceduralSkyMaterial:
				var sky: ProceduralSkyMaterial=env.sky.sky_material
				color=sky.sky_top_color.lerp(sky.sky_horizon_color,0.65)
			ambient=Vector3(color.r,color.g,color.b)*env.ambient_light_energy
		rain_material.set_shader_parameter("splash_light_dir",direction)
		rain_material.set_shader_parameter("splash_light_color",direct)
		rain_material.set_shader_parameter("splash_ambient",ambient)
		if drip_material!=null:
			drip_material.set_shader_parameter("splash_light_color",direct)
			drip_material.set_shader_parameter("splash_ambient",ambient)
var automatic_timer:=0.0
var filtered_wave_wind:=Vector2.ZERO

func advance_wave_wind(dt: float) -> void:
	if not is_finite(dt) or dt<=0.0: return
	# Analytic first-order response; independent of frame subdivision.
	filtered_wave_wind=filtered_wave_wind.lerp(grid.wind,1.0-exp(-dt/1.2))
	if filtered_wave_wind.distance_to(grid.wind)<0.0001: filtered_wave_wind=grid.wind
	water_mat.set_shader_parameter("wave_wind_filtered",filtered_wave_wind)

func set_automatic_planar(active: bool,sun: DirectionalLight3D=null) -> void:
	automatic_planar=active
	render_budget.reset()
	automatic_sun=sun
	automatic_timer=0.0
	disable_planar_reflection()

func refresh_automatic_planar() -> void:
	if not automatic_planar: return
	var choices: Array[Dictionary]=AUTO_PLANAR.choose_planes(grid,planar.plane_y if is_instance_valid(planar) else NAN,secondary_planar.plane_y if is_instance_valid(secondary_planar) else NAN)
	if choices.is_empty():
		disable_planar_reflection()
		return
	planar=sync_plane(planar,choices[0],0,32 if choices.size()==2 else 64)
	if choices.size()==2:
		secondary_planar=sync_plane(secondary_planar,choices[1],1,32)
	else:
		disable_secondary_planar()

func sync_plane(current: Node3D,choice: Dictionary,slot: int,budget: int) -> Node3D:
	if not is_instance_valid(current) or absf(current.plane_y-choice.level)>0.001:
		if is_instance_valid(current): current.free()
		current=PLANAR.new()
		current.slot=slot
		add_child(current)
		current.setup(water_mat,choice.level)
	current.scale_factor=0.35 if budget==32 else 0.5
	current.batch_budget=768 if budget==32 else 1536
	current.source_sun=automatic_sun
	var roots:=automatic_roots.duplicate()
	for ref in actor_roots:
		var actor: Node=ref.get_ref()
		if is_instance_valid(actor): roots.append(actor)
	var candidates: Array[Dictionary]=AUTO_PLANAR.candidates(roots,choice.center,choice.level)
	var wanted: Dictionary={}
	var batch_count:=0
	for candidate in candidates:
		var node: Node3D=candidate.node
		if wanted.has(node.get_instance_id()): continue
		if node is MultiMeshInstance3D:
			if batch_count+node.multimesh.instance_count>current.batch_budget: continue
			batch_count+=node.multimesh.instance_count
		wanted[node.get_instance_id()]=node
		if wanted.size()>=budget: break
	for id in current.sources.keys():
		if not wanted.has(id): current.remove_source(id)
	for id in wanted:
		if not current.sources.has(id):
			if wanted[id] is AnimatedSprite3D: current.register_sprite(wanted[id])
			elif wanted[id] is MultiMeshInstance3D: current.register_batch(wanted[id])
			else: current.register_mesh(wanted[id])
	return current

func disable_secondary_planar() -> void:
	if is_instance_valid(secondary_planar): secondary_planar.free()
	secondary_planar=null
	water_mat.set_shader_parameter("planar_enabled_secondary",false)


# Explicit experimental registration, not automatic for arbitrary flooded terrain.
func enable_planar_reflection(level: float) -> bool:
	if not is_finite(level): return false
	disable_secondary_planar()
	if is_instance_valid(planar): planar.free()
	planar=PLANAR.new()
	add_child(planar)
	planar.setup(water_mat,level)
	return true

func register_planar_mesh(mesh: MeshInstance3D) -> bool:
	return is_instance_valid(planar) and planar.register_mesh(mesh)

func disable_planar_reflection() -> void:
	disable_secondary_planar()
	if is_instance_valid(planar): planar.free()
	planar=null
	water_mat.set_shader_parameter("planar_enabled",false)

func setup(model: RefCounted) -> void:
	# Sample camera after ordinary frame updates to avoid a stale mirror transform.
	process_priority=100
	dormant.clear()
	dormant_bytes=0
	static_pack_bed.clear()
	static_pack_solid.clear()
	static_pack_template.clear()
	tracer_is_zero=false
	soil_is_zero=false
	residual_soil_water_key.clear()
	residual_soil_capacity_key.clear()
	zero_aux_source.resize(model.water.size()*8)
	zero_aux_source.fill(0)
	zero_wet_source.resize(model.water.size()*4)
	zero_wet_source.fill(0)
	dry_state_valid=false
	dry_flow_valid=false
	dry_deposit_key.clear()
	super.setup(model)
	position = Vector3(grid.origin.x, 0.0, grid.origin.y)
	water_mat.shader = OPTICS
	filtered_wave_wind=grid.wind
	water_mat.set_shader_parameter("wave_wind_filtered",filtered_wave_wind)
	water_mat.set_shader_parameter("state_field", texture)
	water_mat.set_shader_parameter("grid_size", Vector2(grid.size))
	water_mat.set_shader_parameter("world_origin",grid.origin)
	flow_image=Image.create_empty(grid.size.x,grid.size.y,false,Image.FORMAT_RGF)
	flow_texture=ImageTexture.create_from_image(flow_image)
	dry_flow_valid=false
	water_mat.set_shader_parameter("flow_field",flow_texture)
	tracer_image=Image.create_empty(grid.size.x,grid.size.y,false,Image.FORMAT_RGBAF)
	tracer_texture=ImageTexture.create_from_image(tracer_image)
	dry_deposit_key.clear()
	water_mat.set_shader_parameter("tracer_field",tracer_texture)
	contact_fx=CONTACT.new()
	contact_fx.grid=grid
	add_child(contact_fx)
	var exposure := Image.create_empty(grid.size.x,grid.size.y,false,Image.FORMAT_RG8)
	for i in grid.water.size():
		exposure.set_pixel(i%grid.size.x,i/grid.size.x,Color(float(grid.rain_exposed[i]),float(grid.paved[i]),0.0))
	exposure_texture=ImageTexture.create_from_image(exposure)
	water_mat.set_shader_parameter("exposure_field",exposure_texture)
	water_mat.render_priority = 1
	wet_mat = ShaderMaterial.new()
	wet_mat.shader = WET
	wet_mat.set_shader_parameter("state_field", texture)
	wet_mat.set_shader_parameter("field_origin", grid.origin)
	wet_mat.set_shader_parameter("field_extent", Vector2(grid.size) * grid.DX)
	wet_mat.set_shader_parameter("exposure_field",exposure_texture)
	soil_image=Image.create_empty(grid.size.x,grid.size.y,false,Image.FORMAT_RF)
	soil_texture=ImageTexture.create_from_image(soil_image)
	residual_soil_water_key.clear()
	residual_soil_capacity_key.clear()
	wet_mat.set_shader_parameter("soil_field",soil_texture)
	wet_mat.set_shader_parameter("tracer_field",tracer_texture)
	water_mat.set_shader_parameter("soil_field",soil_texture)
	rain_material=ShaderMaterial.new()
	rain_material.shader=RAIN.SHADER
	rain_shelter_image=grid.canopy_shelter
	rain_shelter_texture=ImageTexture.create_from_image(rain_shelter_image)
	rain_material.set_shader_parameter("shelter_field",rain_shelter_texture)
	rain_material.set_shader_parameter("state_field",texture)
	rain_material.set_shader_parameter("field_origin",grid.origin)
	rain_material.set_shader_parameter("field_extent",Vector2(grid.size)*grid.DX)
	rain_material.render_priority=2
	drip_routes=DRIPS.targets(grid)
	drip_selected=DRIPS.select(drip_routes)
	drip_image=Image.create_empty(grid.size.x,grid.size.y,false,Image.FORMAT_RGBAF)
	drip_texture=ImageTexture.create_from_image(drip_image)
	drip_cache_valid=false
	drip_cached_water=PackedFloat64Array()
	drip_cached_active={}
	drip_material=ShaderMaterial.new()
	drip_material.shader=DRIPS.SHADER
	drip_material.set_shader_parameter("state_field",texture)
	drip_material.set_shader_parameter("drip_field",drip_texture)
	drip_material.set_shader_parameter("field_origin",grid.origin)
	drip_material.set_shader_parameter("field_extent",Vector2(grid.size)*grid.DX)
	drip_material.render_priority=2

func sync(stream_chunks: Dictionary) -> void:
	var started:=Time.get_ticks_usec() if profile_sync else 0
	var phase:=started
	automatic_roots=stream_chunks.values()
	automatic_timer=0.0
	var wanted: Array = []
	for key in grid.chunk_cells.keys():
		if stream_chunks.has(key):
			wanted.append(key)
	for key in overlays.keys():
		var previous: Dictionary = overlays[key]
		if not wanted.has(key) or not is_instance_valid(previous.chunk) or previous.chunk != stream_chunks[key]:
			_restore_overlay(key)
	set_resident(wanted)
	if profile_sync:
		sync_resident_us=Time.get_ticks_usec()-phase
		phase=Time.get_ticks_usec()
	if contact_fx!=null:
		contact_fx.prune()
		contact_fx.sync_waves(water_mat)
		update_contact_detail()
	if profile_sync:
		sync_contact_us=Time.get_ticks_usec()-phase
		phase=Time.get_ticks_usec()
	for key in wanted:
		if overlays.has(key):
			continue
		var chunk: Node3D = stream_chunks[key]
		var surfaces: Array = []
		for node in chunk.get_children():
			if node is MeshInstance3D and (node.name == "Terrain" or node.has_meta("flood_road_surface")) and node.material_overlay == null:
				# Only terrain and non-colliding road meshes directly under the chunk.
				surfaces.append(node)
				node.material_overlay = wet_mat
		overlays[key] = {"chunk": chunk, "surfaces": surfaces}
		canopy_wetness.bind_chunk(key,chunk,grid)
	if profile_sync:
		sync_overlay_us=Time.get_ticks_usec()-phase
		phase=Time.get_ticks_usec()
	refresh_field()
	if profile_sync:
		sync_field_us=Time.get_ticks_usec()-phase
		sync_total_us=Time.get_ticks_usec()-started
		sync_calls+=1

func _restore_overlay(key: Vector2i) -> void:
	canopy_wetness.release_chunk(key)
	var previous: Dictionary = overlays[key]
	for node in previous.surfaces:
		if is_instance_valid(node) and node.material_overlay == wet_mat:
			node.material_overlay = null
	overlays.erase(key)

func _exit_tree() -> void:
	for key in overlays.keys():
		_restore_overlay(key)

# The adapter owns a fixed hydraulic window. A chunk's base mesh and rain
# placement are deterministic for that window, even while its water evolves.
func set_resident(keys: Array) -> void:
	if not dormant_enabled:
		dormant.clear()
		dormant_bytes=0
	else:
		for key in chunks.keys():
			if not keys.has(key): remember_patch(key)
	super.set_resident(keys)

func remember_patch(key: Vector2i) -> void:
	var holder: Node3D=chunks[key]
	var water: MeshInstance3D=holder.get_node("FloodSurface")
	var base: ArrayMesh=water.get_meta("base_mesh")
	var rain:=holder.get_node_or_null("RainVisual") as MultiMeshInstance3D
	var entry: Dictionary={"base":base}
	if rain!=null:
		entry.rain=rain.multimesh
		entry.bounds=rain.custom_aabb
	elif holder.has_meta("dormant_rain"):
		var saved: Dictionary=holder.get_meta("dormant_rain")
		entry.rain=saved.rain
		entry.bounds=saved.bounds
	# Conservative estimated payload, not an allocator/VRAM measurement.
	var bytes:=base.surface_get_array_len(0)*64+base.surface_get_array_index_len(0)*4
	if entry.has("rain"): bytes+=entry.rain.instance_count*64+1024
	if bytes>DORMANT_BYTES: return
	entry.bytes=bytes
	if dormant.has(key):
		dormant_bytes-=int(dormant[key].bytes)
		dormant.erase(key)
	while dormant.size()>=DORMANT_LIMIT or dormant_bytes+bytes>DORMANT_BYTES:
		var oldest=dormant.keys()[0]
		dormant_bytes-=int(dormant[oldest].bytes)
		dormant.erase(oldest)
	dormant[key]=entry
	dormant_bytes+=bytes

func _build_chunk(key: Vector2i) -> void:
	var holder := Node3D.new()
	holder.name = "FloodPatch_%d_%d" % [key.x, key.y]
	add_child(holder)
	chunks[key] = holder
	var window := Rect2(grid.origin, Vector2(grid.size) * grid.DX)
	var patch := window.intersection(Rect2(Vector2(key) * grid.layout.CHUNK, Vector2.ONE * grid.layout.CHUNK))
	var water := MeshInstance3D.new()
	water.name = "FloodSurface"
	var base: ArrayMesh
	if dormant_enabled and dormant.has(key):
		var entry: Dictionary=dormant[key]
		dormant_bytes-=int(entry.bytes)
		dormant.erase(key)
		base=entry.base
		base_reuses+=1
		if entry.has("rain"): holder.set_meta("dormant_rain",{"rain":entry.rain,"bounds":entry.bounds})
	else:
		base=_mesh(patch,true)
		base_builds+=1
	water.set_meta("base_mesh",base)
	water.mesh=detail_mesh(water,patch,contact_detail_region)
	water.material_override = water_mat
	water.cast_shadow = GeometryInstance3D.SHADOW_CASTING_SETTING_OFF
	# Vertices are displaced by the GPU; expand the culling bounds vertically.
	var bounds: AABB = water.mesh.get_aabb()
	var minimum := 0.0
	var maximum := 0.0
	for i in grid.bed.size():
		minimum = minf(minimum, grid.bed[i])
		maximum = maxf(maximum, grid.bed[i])
	bounds.position.y = minimum - 0.05
	bounds.size.y = maximum - minimum + 1.0
	water.custom_aabb = bounds
	holder.add_child(water)

func refresh_field() -> void:
	var profile_start:=Time.get_ticks_usec() if profile_water else 0
	if profile_water: field_calls+=1
	var phase_start:=Time.get_ticks_usec() if profile_refresh_phases else 0
	if profile_refresh_phases:
		refresh_rain_sync_us=0
		refresh_rain_detail_us=0
		packed_upload_us=0
		packed_upload_calls=0
		packed_upload_skips=0
		packed_upload_bytes=0
	var highest := 0.0
	if bulk_fields: highest=pack_fields()
	else:
		dry_state_valid=false
		dry_flow_valid=false
		dry_deposit_key.clear()
		tracer_is_zero=false
		soil_is_zero=false
		residual_soil_water_key.clear()
		residual_soil_capacity_key.clear()
		super.refresh_field()
	if profile_refresh_phases:
		refresh_pack_us=Time.get_ticks_usec()-phase_start
	water_mat.set_shader_parameter("rain_mm_h",grid.rain_rate if grid.weather_surface else 0.0)
	water_mat.set_shader_parameter("wave_wind_m_s",grid.wind)
	water_mat.set_shader_parameter("natural_weather",grid.weather_surface and grid.natural_weather)
	if flow_texture!=null:
		water_mat.set_shader_parameter("flow_enabled",grid.contact_enabled or grid.sediment_enabled)
		if not bulk_fields and (grid.contact_enabled or grid.sediment_enabled):
			for i in grid.water.size():
				flow_image.set_pixel(i%grid.size.x,i/grid.size.x,Color(grid.flow[i].x,grid.flow[i].y,0))
			flow_texture.update(flow_image)
	if tracer_texture!=null:
		water_mat.set_shader_parameter("tracer_enabled",grid.sediment_enabled)
		if not bulk_fields and grid.sediment_enabled:
			for i in grid.water.size():
				tracer_image.set_pixel(i%grid.size.x,i/grid.size.x,Color(grid.sediment_concentration(i),grid.foam_fraction(i),grid.settled[i]/grid.AREA,0))
			tracer_texture.update(tracer_image)
	if wet_mat!=null:
		wet_mat.set_shader_parameter("natural_weather",grid.weather_surface and grid.natural_weather)
		wet_mat.set_shader_parameter("soil_enabled",grid.soil_weather)
		wet_mat.set_shader_parameter("tracer_enabled",grid.sediment_enabled)
		water_mat.set_shader_parameter("soil_enabled",grid.soil_weather)
		if not bulk_fields and grid.soil_weather:
			for i in grid.water.size():
				soil_image.set_pixel(i%grid.size.x,i/grid.size.x,Color(grid.saturation(i),0,0))
			soil_texture.update(soil_image)
	if profile_refresh_phases: phase_start=Time.get_ticks_usec()
	if rain_material!=null:
		_sync_rain()
		if profile_refresh_phases: refresh_rain_sync_us=Time.get_ticks_usec()-phase_start
		update_rain_detail()
		if profile_refresh_phases: refresh_rain_detail_us=Time.get_ticks_usec()-phase_start-refresh_rain_sync_us
	if profile_refresh_phases:
		refresh_rain_us=Time.get_ticks_usec()-phase_start
		phase_start=Time.get_ticks_usec()
	canopy_wetness.update(grid)
	if profile_refresh_phases:
		refresh_canopy_us=Time.get_ticks_usec()-phase_start
		phase_start=Time.get_ticks_usec()
	# A deep injected volume must not be clipped by the original dry mesh AABB.
	if chunks.is_empty():
		if profile_refresh_phases: refresh_tail_us=Time.get_ticks_usec()-phase_start
		if profile_water: field_us=Time.get_ticks_usec()-profile_start
		return
	if not bulk_fields:
		for i in grid.water.size():
			highest = maxf(highest, grid.surface_bed(i) + grid.water[i] / grid.AREA)
	for holder in chunks.values():
		var water := holder.get_node("FloodSurface") as MeshInstance3D
		var bounds := water.custom_aabb
		var needed:=maxf(bounds.size.y, highest - bounds.position.y + 0.1)
		if needed>bounds.size.y:
			bounds.size.y=needed
			water.custom_aabb=bounds
	if profile_refresh_phases: refresh_tail_us=Time.get_ticks_usec()-phase_start
	if profile_water: field_us=Time.get_ticks_usec()-profile_start

# Pack the identical float32 channels without per-pixel Image calls or
# repeated dynamically typed model property lookups. No change in cadence.
# Compare final float32 payload, not the mutable hydraulic source arrays.
func upload_packed_field(image: Image, target: ImageTexture, dims: Vector2i, format: Image.Format, bytes: PackedByteArray) -> bool:
	var started:=Time.get_ticks_usec() if profile_refresh_phases else 0
	if skip_equal_field_uploads and image.get_data()==bytes:
		if profile_refresh_phases:
			packed_upload_skips+=1
			packed_upload_us+=Time.get_ticks_usec()-started
		return false
	image.set_data(dims.x,dims.y,false,format,bytes)
	target.update(image)
	if profile_refresh_phases:
		packed_upload_calls+=1
		packed_upload_bytes+=bytes.size()
		packed_upload_us+=Time.get_ticks_usec()-started
	return true

func pack_fields() -> float:
	var water: PackedFloat64Array=grid.water
	var wetness: PackedFloat32Array=grid.wetness
	var bed: PackedFloat64Array=(grid.natural_bed if grid.natural_weather else grid.weather_bed) if grid.weather_surface else grid.bed
	var solid: PackedByteArray=grid.solid
	var dims: Vector2i=grid.size
	var area: float=grid.AREA
	var n:=water.size()
	var state:=PackedFloat32Array()
	var surface_free: bool=(fast_dry_field_reuse or fast_surface_free_pack) and fast_static_pack and water.to_byte_array()==zero_aux_source
	var canonical_dry:=fast_dry_field_reuse and surface_free and wetness.to_byte_array()==zero_wet_source
	var reuse_dry:=false
	if fast_static_pack:
		# The byte keys also detect direct edits to terrain/obstacle arrays.
		var bed_key:=bed.to_byte_array()
		var solid_key:=solid.duplicate()
		if static_pack_bed!=bed_key or static_pack_solid!=solid_key or static_pack_template.size()!=n*4:
			dry_state_valid=false
			static_pack_bed=bed_key
			static_pack_solid=solid_key
			static_pack_template.resize(n*4)
			static_pack_highest=0.0
			for i in n:
				static_pack_template[i*4+2]=bed[i]
				static_pack_template[i*4+3]=float(solid[i])
				static_pack_highest=maxf(static_pack_highest,bed[i]+0.0)
		reuse_dry=canonical_dry and dry_state_valid
		if not reuse_dry: state=static_pack_template.duplicate()
	else:
		state.resize(n*4)
	var highest:=0.0
	var fused:=false
	# Keep the empty-field fast paths and independent tracer profiling intact.
	if not reuse_dry and fast_fused_pack and n>=1024 and fast_static_pack and not profile_tracer_pack and tracer_texture!=null and soil_texture!=null and grid.sediment_enabled and grid.soil_weather:
		var suspended: PackedFloat64Array=grid.suspended
		var stored: PackedFloat64Array=grid.soil_water
		if suspended.to_byte_array()!=zero_aux_source and stored.to_byte_array()!=zero_aux_source:
			var foam: PackedFloat64Array=grid.foam_mass
			var settled: PackedFloat64Array=grid.settled
			var capacity: PackedFloat64Array=grid.soil_capacity
			var tracers:=PackedFloat32Array()
			tracers.resize(n*4)
			var soil:=PackedFloat32Array()
			soil.resize(n)
			for i in n:
				var k:=i*4
				var volume:=water[i]
				var depth:=volume/area
				var denom:=maxf(volume,0.000001)
				state[k]=depth
				state[k+1]=wetness[i]
				highest=maxf(highest,bed[i]+depth)
				tracers[k]=suspended[i]/denom
				tracers[k+1]=clampf(foam[i]/denom,0.0,1.0)
				tracers[k+2]=settled[i]/area
				soil[i]=clampf(stored[i]/capacity[i],0.0,1.0) if capacity[i]>0.0 else 0.0
			if upload_packed_field(tracer_image,tracer_texture,dims,Image.FORMAT_RGBAF,tracers.to_byte_array()): tracer_uploads+=1
			if upload_packed_field(soil_image,soil_texture,dims,Image.FORMAT_RF,soil.to_byte_array()): soil_uploads+=1
			dry_deposit_key.clear()
			tracer_is_zero=false
			soil_is_zero=false
			residual_soil_water_key.clear()
			residual_soil_capacity_key.clear()
			fused=true
			fused_pack_calls+=1
	if reuse_dry:
		highest=dry_state_highest
		dry_state_skips+=1
	elif fused:
		pass
	elif fast_surface_free_pack and surface_free:
		# Depth is canonical +0; preserve the float64 terrain maximum.
		if fast_sparse_wetness_pack and n>=1024 and wetness.count(0.0)*4>=n*3:
			var wet_bytes:=wetness.to_byte_array()
			var zero_block:=PackedByteArray()
			zero_block.resize(32*4)
			for first in range(0,n,32):
				var end:=mini(first+32,n)
				if end-first==32 and wet_bytes.slice(first*4,end*4)==zero_block: continue
				for i in range(first,end): state[i*4+1]=wetness[i]
			sparse_wetness_packs+=1
		else:
			for i in n: state[i*4+1]=wetness[i]
		highest=static_pack_highest
		surface_free_packs+=1
	elif fast_static_pack:
		for i in n:
			var k:=i*4
			var depth:=water[i]/area
			state[k]=depth
			state[k+1]=wetness[i]
			highest=maxf(highest,bed[i]+depth)
	else:
		for i in n:
			var k:=i*4
			var depth:=water[i]/area
			state[k]=depth
			state[k+1]=wetness[i]
			state[k+2]=bed[i]
			state[k+3]=float(solid[i])
			highest=maxf(highest,bed[i]+depth)

	if not reuse_dry:
		upload_packed_field(field,texture,dims,Image.FORMAT_RGBAF,state.to_byte_array())
	dry_state_valid=canonical_dry
	if canonical_dry: dry_state_highest=highest
	if flow_texture!=null and (grid.contact_enabled or grid.sediment_enabled):
		var flow: PackedVector2Array=grid.flow
		var bytes:=flow.to_byte_array() if fast_flow_pack else PackedByteArray()
		# Standard builds use two float32 components per Vector2. Fall back
		# to explicit conversion on double-precision engine builds.
		if bytes.size()!=n*8:
			var values:=PackedFloat32Array()
			values.resize(n*2)
			for i in n:
				values[i*2]=flow[i].x
				values[i*2+1]=flow[i].y
			bytes=values.to_byte_array()
		var zero_flow:=fast_dry_field_reuse and bytes==zero_aux_source
		if zero_flow and dry_flow_valid:
			dry_flow_skips+=1
		else:
			upload_packed_field(flow_image,flow_texture,dims,Image.FORMAT_RGF,bytes)
		dry_flow_valid=zero_flow

	if not fused and tracer_texture!=null and grid.sediment_enabled:
		var tracer_start:=Time.get_ticks_usec() if profile_tracer_pack else 0
		var suspended: PackedFloat64Array=grid.suspended
		var foam: PackedFloat64Array=grid.foam_mass
		var settled: PackedFloat64Array=grid.settled
		# Compare raw float64 bytes: negative zero is not canonical positive zero.
		var mobile_empty:=(fast_empty_aux_fields or fast_deposit_pack) and suspended.to_byte_array()==zero_aux_source and foam.to_byte_array()==zero_aux_source
		var cache_deposit:=fast_dry_deposit_reuse and canonical_dry and mobile_empty and not profile_tracer_pack and not fast_deposit_pack
		var deposit_key:=settled.to_byte_array() if mobile_empty and (fast_empty_aux_fields or cache_deposit) else PackedByteArray()
		var empty:=fast_empty_aux_fields and mobile_empty and deposit_key==zero_aux_source
		if empty:
			dry_deposit_key.clear()
			if not tracer_is_zero:
				tracer_image.fill(Color(0,0,0,0))
				tracer_texture.update(tracer_image)
				tracer_uploads+=1
			tracer_is_zero=true
		elif cache_deposit:
			# Dry canonical zero mobile channels are independent of the water denominator.
			if dry_deposit_key==deposit_key:
				dry_deposit_skips+=1
			else:
				var values:=PackedFloat32Array()
				values.resize(n*4)
				for i in n:
					values[i*4+2]=settled[i]/area
				if upload_packed_field(tracer_image,tracer_texture,dims,Image.FORMAT_RGBAF,values.to_byte_array()): tracer_uploads+=1
				dry_deposit_key=deposit_key
				dry_deposit_builds+=1
			tracer_is_zero=false
		else:
			dry_deposit_key.clear()
			var values:=PackedFloat32Array()
			values.resize(n*4)
			if fast_deposit_pack and mobile_empty:
				# Canonical zero mobile channels need neither division nor clamp.
				# The deposited channel retains the original float64 arithmetic.
				for i in n:
					values[i*4+2]=settled[i]/area
				deposit_pack_calls+=1
			else:
				for i in n:
					var k:=i*4
					var denom:=maxf(water[i],0.000001)
					values[k]=suspended[i]/denom
					values[k+1]=clampf(foam[i]/denom,0.0,1.0)
					values[k+2]=settled[i]/area
			if upload_packed_field(tracer_image,tracer_texture,dims,Image.FORMAT_RGBAF,values.to_byte_array()): tracer_uploads+=1
			tracer_is_zero=false
		if profile_tracer_pack: tracer_pack_us=Time.get_ticks_usec()-tracer_start
	if not fused and soil_texture!=null and grid.soil_weather:
		var stored: PackedFloat64Array=grid.soil_water
		var capacity: PackedFloat64Array=grid.soil_capacity
		var stored_key:=stored.to_byte_array() if fast_empty_aux_fields or fast_residual_soil_reuse else PackedByteArray()
		var empty:=fast_empty_aux_fields and stored_key==zero_aux_source
		if empty:
			residual_soil_water_key.clear()
			residual_soil_capacity_key.clear()
			if not soil_is_zero:
				soil_image.fill(Color(0,0,0,0))
				soil_texture.update(soil_image)
				soil_uploads+=1
			soil_is_zero=true
		else:
			# Only cache residual soil when surface water is canonically zero.
			# Wetness can still evolve, and capacity edits invalidate the key.
			var eligible: bool=fast_residual_soil_reuse and grid.rain_rate<=0.0 and water.to_byte_array()==zero_aux_source
			var capacity_key:=capacity.to_byte_array() if eligible else PackedByteArray()
			if eligible and residual_soil_water_key==stored_key and residual_soil_capacity_key==capacity_key:
				residual_soil_skips+=1
			else:
				var values:=PackedFloat32Array()
				values.resize(n)
				# Compare raw blocks: negative zero must take the original formula.
				# Skip only canonical zero blocks, without a persistent sparse index.
				if fast_sparse_soil_pack and n>=1024 and grid.rain_rate<=0.0 and stored.count(0.0)*2>=n:
					if stored_key.is_empty(): stored_key=stored.to_byte_array()
					var zero_block:=PackedByteArray()
					zero_block.resize(16*8)
					for first in range(0,n,16):
						var end:=mini(first+16,n)
						if end-first==16 and stored_key.slice(first*8,end*8)==zero_block: continue
						for i in range(first,end):
							values[i]=clampf(stored[i]/capacity[i],0.0,1.0) if capacity[i]>0.0 else 0.0
					sparse_soil_packs+=1
				else:
					for i in n:
						values[i]=clampf(stored[i]/capacity[i],0.0,1.0) if capacity[i]>0.0 else 0.0
				if upload_packed_field(soil_image,soil_texture,dims,Image.FORMAT_RF,values.to_byte_array()): soil_uploads+=1
				if eligible:
					residual_soil_water_key=stored_key
					residual_soil_capacity_key=capacity_key
					residual_soil_builds+=1
				else:
					residual_soil_water_key.clear()
					residual_soil_capacity_key.clear()
			soil_is_zero=false
	return highest

func _sync_rain() -> void:
	var active: bool=rain_visual_enabled and grid.weather_surface and grid.natural_weather and grid.rain_rate>0.0
	rain_material.set_shader_parameter("rain_mm_h",grid.rain_rate if active else 0.0)
	rain_material.set_shader_parameter("wind_m_s",grid.wind)
	for key in chunks:
		var holder: Node3D=chunks[key]
		var node:=holder.get_node_or_null("RainVisual") as MultiMeshInstance3D
		if active and node==null:
			if rain_cells.is_empty():
				rain_cells=RAIN.select_cells(grid,fast_cold_rain)
			if dormant_enabled and holder.has_meta("dormant_rain"):
				var entry: Dictionary=holder.get_meta("dormant_rain")
				holder.remove_meta("dormant_rain")
				node=MultiMeshInstance3D.new()
				node.name="RainVisual"
				node.multimesh=entry.rain
				node.custom_aabb=entry.bounds
				node.material_override=rain_material
				node.cast_shadow=GeometryInstance3D.SHADOW_CASTING_SETTING_OFF
				rain_reuses+=1
			else:
				if holder.has_meta("dormant_rain"): holder.remove_meta("dormant_rain")
				if share_rain_quad and shared_rain_quad==null:
					shared_rain_quad=RAIN.make_quad()
					rain_quad_builds+=1
				node=RAIN.build(grid,key,rain_material,rain_cells,fast_rain_build,fast_cold_rain,fast_direct_rain_pack,shared_rain_quad if share_rain_quad else null)
				if not share_rain_quad: rain_quad_builds+=1
				rain_builds+=1
			holder.add_child(node)
		if node!=null:
			node.visible=active
	_sync_residual_drips()

func _sync_residual_drips() -> void:
	var eligible: bool=residual_drips_enabled and rain_visual_enabled and grid.canopy_enabled and grid.weather_surface and grid.rain_rate<=0.0 and not drip_routes.is_empty()
	var active: Dictionary={}
	if not cache_residual_field:
		if eligible:
			active=DRIPS.update_field(grid,drip_routes,drip_image)
			drip_field_builds+=1
		drip_texture.update(drip_image)
		drip_field_uploads+=1
		drip_cache_valid=false
	elif eligible:
		# Geometry, routes, capacity and shelter are fixed for this adapter setup.
		# Only reservoir volumes change; compare the exact packed values.
		var water: PackedFloat64Array=grid.canopy_water
		if drip_cache_valid and water==drip_cached_water:
			active=drip_cached_active
		else:
			active=DRIPS.update_field(grid,drip_routes,drip_image)
			drip_field_builds+=1
			drip_texture.update(drip_image)
			drip_field_uploads+=1
			drip_cached_water=water.duplicate()
			drip_cached_active=active
			drip_cache_valid=true
	else:
		# Hidden nodes cannot sample the unchanged field; do not upload it.
		drip_cache_valid=false
		drip_cached_water=PackedFloat64Array()
		drip_cached_active={}

	for key in chunks:
		var holder: Node3D=chunks[key]
		var node:=holder.get_node_or_null("CanopyDripVisual") as MultiMeshInstance3D
		if active.has(key) and node==null:
			node=DRIPS.build(grid,key,drip_material,drip_selected)
			holder.add_child(node)
		if node!=null: node.visible=active.has(key)

func residual_drip_instance_count() -> int:
	var count:=0
	for holder in chunks.values():
		var node:=holder.get_node_or_null("CanopyDripVisual") as MultiMeshInstance3D
		if node!=null and node.visible: count+=node.multimesh.instance_count
	return count

func _process(dt: float) -> void:
	super._process(dt)
	advance_wave_wind(dt)
	observe_rain_geometry_budget(dt)
	if not chunks.is_empty(): sync_sky_reflection(get_viewport().get_camera_3d())
	if automatic_planar:
		automatic_timer-=dt
		if automatic_timer<=0.0:
			automatic_timer=0.5
			refresh_automatic_planar()
	var has_pass: bool=automatic_planar and not chunks.is_empty() and ((is_instance_valid(planar) and not planar.sources.is_empty()) or (is_instance_valid(secondary_planar) and not secondary_planar.sources.is_empty()))
	render_budget.observe(dt,has_pass)
	if automatic_planar:
		var base:=0.35 if is_instance_valid(secondary_planar) else 0.5
		if is_instance_valid(planar): planar.scale_factor=render_budget.scale(base)
		if is_instance_valid(secondary_planar): secondary_planar.scale_factor=render_budget.scale(base)
	if is_instance_valid(planar):
		planar.update_view(get_viewport().get_camera_3d(),not chunks.is_empty() and (not automatic_planar or not planar.sources.is_empty()))
	if is_instance_valid(secondary_planar):
		secondary_planar.update_view(get_viewport().get_camera_3d(),not chunks.is_empty() and not secondary_planar.sources.is_empty())
	if rain_material!=null:
		rain_material.set_shader_parameter("clock",clock)
		if drip_material!=null: drip_material.set_shader_parameter("clock",clock)

func advance_contacts(dt: float,samples: Array[Dictionary]) -> void:
	var profile_start:=Time.get_ticks_usec() if profile_water else 0
	if profile_water: contact_calls+=1
	if grid.contact_enabled:
		contact_fx.advance(dt,samples)
		contact_fx.sync_waves(water_mat)
		update_contact_detail()
	if profile_water: contact_us=Time.get_ticks_usec()-profile_start

func rain_instance_count() -> int:
	var count:=0
	for holder in chunks.values():
		var node:=holder.get_node_or_null("RainVisual") as MultiMeshInstance3D
		if node!=null and node.visible:
			count+=node.multimesh.instance_count
	return count
