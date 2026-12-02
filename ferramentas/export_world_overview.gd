extends SceneTree
## Pure generator diagnostic. Run only in the minimal isolated fixture prepared
## by render_world_overview.py --generate. Never loads scenes or user storage.
const Layout = preload("res://codigo/mundo/world_layout.gd")
const GRID: int = 512

func _initialize() -> void:
	call_deferred("_export")

func _export() -> void:
	var output: String = ""
	var requested_seed: int = 17321
	for argument: String in OS.get_cmdline_user_args():
		if argument.begins_with("--output="):
			output = argument.trim_prefix("--output=")
		elif argument.begins_with("--seed="):
			requested_seed = argument.trim_prefix("--seed=").to_int()
	if not output.is_absolute_path() or output.begins_with("user:") or output.begins_with("res:") or requested_seed == 0:
		push_error("Absolute --output and a nonzero --seed are required")
		quit(1)
		return
	var layout = Layout.new()
	layout.generate(requested_seed, 2)
	var data: Dictionary = {
		"schema": "world-layout-overview-v1",
		"presentation": "Visão geral do layout — esquema, não captura 3D",
		"seed": layout.seed_value, "generation_version": layout.generation_version,
		"engine": Engine.get_version_info().string,
		"generator": {"path": "scripts/world_layout.gd", "sha256": FileAccess.get_sha256("res://codigo/mundo/world_layout.gd")},
		"exporter_sha256": FileAccess.get_sha256("res://ferramentas/export_world_overview.gd"),
		"coordinates": "metres; Vector2=(X,Z); north on page is -Z (diagram convention)",
		"bounds": _rect(layout.bounds), "city": _rect(layout.city), "chunk_m": layout.CHUNK,
		"regions": [], "buildings": [], "roads": [], "paths": [],
		"water": [], "crossings": [], "cliffs": [], "returns": [],
		"hospital_id": str(layout.hospital.id),
		"start_return_index": 0,
		"start_rule": "campaign_state.gd add_player: layout.returns[players.size()]; first player = returns[0]",
		"limits": ["Pure generated layout, not a 3D capture or whole-world streaming proof", "Terrain uses terrain_color sampled at 16 m cell centres, bilinear enlargement; no height shading", "Footprints, water, roads and paths use actual generated geometry; subpixel lines have a minimum 1 px display width", "No vegetation instances, interiors, saves, player map discovery, dynamic actors, collision or gameplay validation"]
	}
	for region: Dictionary in layout.regions:
		data.regions.append({"id": region.id, "type": region.type, "title": region.title,
			"position": _v2(region.position), "radius": region.radius})
	for building: Dictionary in layout.buildings:
		data.buildings.append({"id": building.id, "type": building.type, "title": building.title,
			"position": _v3(building.position), "size": _v2(building.size),
			"floors": building.floors, "district": building.district})
	for road: Dictionary in layout.road_segments:
		data.roads.append(_segment(road))
	for path: Dictionary in layout.paths:
		var segment: Dictionary = _segment(path)
		segment["type"] = path.type
		if path.has("building"):
			segment["building"] = path.building
		data.paths.append(segment)
	for body: Dictionary in layout.water:
		data.water.append({"id": body.id, "type": body.type, "rect": _rect(body.rect)})
	for crossing: Dictionary in layout.crossings:
		data.crossings.append({"id": crossing.id, "type": crossing.type, "rect": _rect(crossing.rect)})
	for cliff: Rect2 in layout.cliffs:
		data.cliffs.append(_rect(cliff))
	for point: Vector3 in layout.returns:
		data.returns.append(_v3(point))
	# This matches a 3x3 chunk window around the previous city inspection focus;
	# it is not a viewport footprint and is not centred on an arbitrary rectangle.
	var focus: Vector2 = layout.city.get_center() + Vector2(-200, 40)
	var key: Vector2i = layout.chunk_key(focus)
	var inspection: Rect2 = Rect2(Vector2(key - Vector2i.ONE) * layout.CHUNK, Vector2.ONE * layout.CHUNK * 3.0)
	data["inspection"] = {"focus": _v2(focus), "chunk_key": [key.x, key.y],
		"rect": _rect(inspection), "basis": "city.center + Vector2(-200,40); chunk_key +/- one chunk; 3x3 resident-chunk extent, not camera frustum"}
	var rows: Array[String] = []
	var step: float = layout.bounds.size.x / GRID
	for z in range(GRID):
		var row: String = ""
		for x in range(GRID):
			var point: Vector2 = layout.bounds.position + Vector2(x + 0.5, z + 0.5) * step
			row += layout.terrain_color(point).to_html(false)
		rows.append(row)
	data["terrain"] = {"width": GRID, "height": GRID, "step_m": step,
		"method": "layout.terrain_color(world X,Z), cell centres", "encoding": "rgb_hex_rows", "rows": rows}
	data["counts"] = {"regions": data.regions.size(), "buildings": data.buildings.size(),
		"road_segments": data.roads.size(), "paths": data.paths.size(), "water_bodies": data.water.size(),
		"crossings": data.crossings.size(), "cliffs": data.cliffs.size(), "returns": data.returns.size(),
		"terrain_samples": GRID * GRID}
	var error: Error = DirAccess.make_dir_recursive_absolute(output.get_base_dir())
	if error != OK:
		push_error("Could not create output directory: %s" % error)
		quit(1)
		return
	var file := FileAccess.open(output, FileAccess.WRITE)
	if file == null:
		push_error("Could not open diagnostic output: %s" % FileAccess.get_open_error())
		quit(1)
		return
	file.store_string(JSON.stringify(data, "\t", true, true))
	file.flush()
	var write_error: Error = file.get_error()
	file.close()
	if write_error != OK:
		push_error("Could not write diagnostic output: %s" % write_error)
		quit(1)
		return
	print("WORLD OVERVIEW EXPORT COMPLETE ", JSON.stringify(data.counts), " path=", output)
	quit(0)

func _v2(v: Vector2) -> Array:
	return [v.x, v.y]

func _v3(v: Vector3) -> Array:
	return [v.x, v.y, v.z]

func _rect(r: Rect2) -> Dictionary:
	return {"position": _v2(r.position), "size": _v2(r.size)}

func _segment(s: Dictionary) -> Dictionary:
	return {"a": _v2(s.a), "b": _v2(s.b), "width": s.width}
