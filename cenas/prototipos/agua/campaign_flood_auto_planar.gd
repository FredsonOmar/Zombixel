extends RefCounted
# Bounded, conservative selection; one plane for a predominantly level resident pool.
const SPRITE:=preload("res://cenas/prototipos/agua/campaign_flood_sprite_reflection.gd")
const BATCH:=preload("res://cenas/prototipos/agua/campaign_flood_batch_reflection.gd")
const BIN:=0.02
const MIN_CELLS:=24
const MIN_RATIO:=0.60
const MAX_SCAN:=4096
const RADIUS:=24.0
const CHUNK_SIZE: float=preload("res://dados/mundo/conteudo_mundo.gd").CHUNK

static func root_distance(node: Node3D,center: Vector2) -> float:
	# Streamed chunks are positioned at world origin; their key identifies their bounds.
	var p:=Vector2(node.global_position.x,node.global_position.z)
	if node.has_meta("chunk") and node.get_meta("chunk") is Vector2i:
		var low:=Vector2(node.get_meta("chunk"))*CHUNK_SIZE
		p=Vector2(clampf(center.x,low.x,low.x+CHUNK_SIZE),clampf(center.y,low.y,low.y+CHUNK_SIZE))
	return p.distance_squared_to(center)

static func choose(grid: RefCounted,previous: float=NAN,min_ratio: float=MIN_RATIO,excluded: float=NAN) -> Dictionary:
	var bins: Dictionary={}
	var centers: Dictionary={}
	var wet:=0
	for key in grid.resident:
		for i in grid.chunk_cells[key]:
			if grid.solid[i]!=0 or grid.water[i]/grid.AREA<0.025: continue
			var h: float=grid.surface_bed(i)+grid.water[i]/grid.AREA
			var bin:=roundi(h/BIN)
			wet+=1
			if is_finite(excluded) and absi(bin-roundi(excluded/BIN))<=2: continue
			bins[bin]=int(bins.get(bin,0))+1
			centers[bin]=Vector2(centers.get(bin,Vector2.ZERO))+grid.center_at(i)
	if wet<MIN_CELLS: return {}
	var best:=0
	var count:=0
	var keys:=bins.keys()
	keys.sort()
	for k in keys:
		if is_finite(excluded) and absi(k-roundi(excluded/BIN))<4: continue
		var n: int=int(bins[k])+int(bins.get(k-1,0))+int(bins.get(k+1,0))
		if n>count or (n==count and int(bins[k])>int(bins.get(best,0))):
			count=n
			best=k
	if is_finite(previous):
		var old:=roundi(previous/BIN)
		var n: int=int(bins.get(old,0))+int(bins.get(old-1,0))+int(bins.get(old+1,0))
		if n>=MIN_CELLS and n>=float(wet)*min_ratio and n>=count*0.90 and (not is_finite(excluded) or absi(old-roundi(excluded/BIN))>=4):
			best=old
			count=n
	if count<MIN_CELLS or float(count)/wet<min_ratio: return {}
	var center_sum: Vector2=Vector2.ZERO
	for k in range(best-1,best+2):
		center_sum+=Vector2(centers.get(k,Vector2.ZERO))
	return {"level":best*BIN,"cells":count,"wet":wet,"center":center_sum/float(count)}

static func choose_planes(grid: RefCounted,previous: float=NAN,previous_secondary: float=NAN) -> Array[Dictionary]:
	var first:=choose(grid,previous,0.25)
	if first.is_empty(): return []
	var second:=choose(grid,previous_secondary,0.25,first.level)
	if not second.is_empty() and float(first.cells+second.cells)/first.wet>=0.75:
		return [first,second]
	if float(first.cells)/first.wet>=MIN_RATIO: return [first]
	return []

static func candidates(roots: Array,center: Vector2,level: float) -> Array[Dictionary]:
	var stack: Array[Node]=[]
	var ranked: Array[Dictionary]=[]
	for node in roots:
		if is_instance_valid(node) and node is Node3D:
			ranked.append({"node":node,"distance":root_distance(node,center)})
	ranked.sort_custom(func(a: Dictionary,b: Dictionary)->bool: return a.distance>b.distance)
	for entry in ranked: stack.append(entry.node)
	var result: Array[Dictionary]=[]
	var visited:=0
	while not stack.is_empty() and visited<MAX_SCAN:
		var node: Node=stack.pop_back()
		visited+=1
		for child in node.get_children():
			stack.append(child)
		if SPRITE.supported(node) and node.is_visible_in_tree():
			var p:=Vector2(node.global_position.x,node.global_position.z)
			var d:=p.distance_squared_to(center)
			if d<=RADIUS*RADIUS: result.append({"node":node,"distance":d})
			continue
		if node is MultiMeshInstance3D:
			if BATCH.supported(node,level) and node.is_visible_in_tree():
				var box: AABB=BATCH.bounds_for(node)
				var p:=Vector2(clampf(center.x,box.position.x,box.end.x),clampf(center.y,box.position.z,box.end.z))
				var d:=p.distance_squared_to(center)
				if d<=RADIUS*RADIUS and BATCH.is_grass(node):
					# Native grass stores immutable CPU root poses. A chunk-wide AABB
					# can overlap the pool even if every tuft is distant.
					var poses: Variant=node.get("poses")
					if poses is Array and poses.size()==node.multimesh.instance_count:
						d=INF
						for pose in poses:
							var world_pose: Transform3D=node.global_transform*pose
							var root:=Vector2(world_pose.origin.x,world_pose.origin.z)
							var reach:=2.0*maxf(world_pose.basis.x.length(),world_pose.basis.z.length())
							d=minf(d,pow(maxf(0.0,root.distance_to(center)-reach),2.0))
				if d<=RADIUS*RADIUS: result.append({"node":node,"distance":d})
			continue
		if not node is MeshInstance3D or node.mesh==null or node.skin!=null or not node.is_visible_in_tree() or node.name=="Terrain" or node.has_meta("flood_road_surface"): continue
		var bounds: AABB=node.global_transform*node.get_aabb()
		if bounds.end.y<level+0.005: continue
		# Use closest point of bounds: long buildings can intersect the radius
		# even when their center is far from the pool.
		var p:=Vector2(clampf(center.x,bounds.position.x,bounds.end.x),clampf(center.y,bounds.position.z,bounds.end.z))
		var d:=p.distance_squared_to(center)
		if d>RADIUS*RADIUS: continue
		var valid:=true
		for i in node.mesh.get_surface_count():
			var mat: Material=node.get_active_material(i)
			if not mat is StandardMaterial3D or mat.transparency!=BaseMaterial3D.TRANSPARENCY_DISABLED:
				valid=false
				break
		if valid: result.append({"node":node,"distance":d})
	result.sort_custom(func(a: Dictionary,b: Dictionary)->bool: return a.distance<b.distance)
	return result
