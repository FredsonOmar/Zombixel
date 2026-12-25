extends RefCounted
## Read-only proposal for campaign layout v6. Does not register landmarks.
const Layout = preload("res://codigo/mundo/world_layout.gd")
const MANIFEST := "res://assets/3d/mapas/colecao_vila_preview.json"
const GROUPS := [
	{"district":"residential","name":"praca","ids":["Banco","Lixeira"],"offsets":[Vector2(-1.6,0),Vector2(1.0,0)]},
	{"district":"commercial","name":"servico","ids":["Contentor","Carrinho"],"offsets":[Vector2(-1.6,0),Vector2(1.2,0)]},
	{"district":"hospital","name":"apoio","ids":["Armario","Caixa","Barricada"],"offsets":[Vector2(-2.4,-1.2),Vector2(0,-1.2),Vector2(1,1.5)]}
]
const SITE_SIZE := Vector2(10,8)

static func site_clear(layout: Layout, rect: Rect2, district: String) -> bool:
	if not layout.city.encloses(rect.grow(4.0)) or not layout._parcel_clear(rect,""):
		return false
	for mark in layout.landmarks:
		var center := Vector2(mark.position.x,mark.position.z)
		var footprint: Vector2 = mark.get("footprint",Vector2(6,6))
		if Rect2(center-footprint*.5,footprint).grow(4).intersects(rect):
			return false
	for crossing in layout.crossings:
		if crossing.rect.grow(4).intersects(rect):
			return false
	for point in layout.returns:
		if rect.grow(8).has_point(Vector2(point.x,point.z)):
			return false
	var center := rect.get_center()
	var height := layout.height_at(center)
	for p in [center,rect.position,rect.end,Vector2(rect.position.x,rect.end.y),Vector2(rect.end.x,rect.position.y)]:
		if layout.region_at(p).id != district or not layout._surface_passable(p) or absf(layout.height_at(p)-height)>.04:
			return false
	var start := layout.chunk_key(rect.position)-Vector2i.ONE
	var end := layout.chunk_key(rect.end)+Vector2i.ONE
	for x in range(start.x,end.x+1):
		for z in range(start.y,end.y+1):
			for tree in layout.vegetation_data(Vector2i(x,z)):
				if rect.grow(2).has_point(Vector2(tree.x,tree.z)):
					return false
	return true

static func propose(layout: Layout) -> Array[Dictionary]:
	var result: Array[Dictionary] = []
	var parsed: Variant = JSON.parse_string(FileAccess.get_file_as_string(MANIFEST))
	if not parsed is Dictionary or parsed.get("status")!="preview_only_pending_user_approval":
		return result
	var assets := {}
	for item: Dictionary in parsed["entries"]:
		assets[item["id"]] = item
	for group in GROUPS:
		var anchor := Vector2(INF,INF)
		for region in layout.regions:
			if region.id == group.district:
				anchor = region.position
				break
		if anchor.x==INF:
			return []
		# Search outward in 8 m rings, ordered deterministically.
		var chosen := Vector2(INF,INF)
		for ring in range(1,33):
			for x in range(-ring,ring+1):
				for z in range(-ring,ring+1):
					if maxi(absi(x),absi(z))!=ring:
						continue
					var candidate := anchor+Vector2(x,z)*8.0
					var rect := Rect2(candidate-SITE_SIZE*.5,SITE_SIZE)
					if not site_clear(layout,rect,group.district):
						continue
					var conflict := false
					for prior in result:
						if prior.site.grow(4).intersects(rect):
							conflict = true
							break
					if not conflict:
						chosen = candidate
						break
				if chosen.x!=INF:
					break
			if chosen.x!=INF:
				break
		if chosen.x==INF:
			return []
		for i in range(group.ids.size()):
			var asset: Dictionary = assets[group.ids[i]]
			var p: Vector2 = chosen+group.offsets[i]
			var pos := Vector3(p.x,layout.height_at(p),p.y)
			result.append({"id":"preview_%s_%s" % [group.name,asset.id.to_lower()],"asset_id":asset.id,
				"model":asset.optimized_model,"sha256":asset.optimized_sha256,"district":group.district,
				"position":pos,"rotation_y":deg_to_rad(float(asset.yaw)),
				"chunk":layout.chunk_key(p),"site":Rect2(chosen-SITE_SIZE*.5,SITE_SIZE),
				"status":"pending_user_approval"})
	return result
