extends RefCounted
## Preview-only disk format. Restore before streaming any chunks.
const Stream = preload("res://assets/3d/mapas/colecao_vila_stream_preview.gd")
const VERSION := 14
const MAX_BYTES := 65536
# The V17 manifest changes only the cart mesh hierarchy, not placement or state.
const PRE_FORK_MANIFEST := "b1a1be6ecf19d7c591d0078c24e16048639a6db28a22f182f1c047bf910bd2f9"
const FORK_MANIFEST := "3f1ce29caa0e5f74e935435fd24cd9cbb6bd2cf32c40b732b3ea5b42c52bc1d4"
const DEFAULT_PATH := "user://preview_assets_vila/chunks_state.json"

static func identity(stream: Stream) -> Dictionary:
	return {"seed":str(stream.layout.seed_value),"generation":int(stream.layout.generation_version),
		"manifest":FileAccess.get_sha256(Stream.Preview.MANIFEST)}

static func snapshot(stream: Stream) -> Dictionary:
	var p: Vector3 = stream.cart_state.position
	var offsets := []
	for offset in stream.cargo_offsets:
		offsets.append([offset.x,offset.y])
	var result := {"version":VERSION,"world":identity(stream),"containers":stream.container_state.duplicate(true),
		"cart":{"x":p.x,"z":p.z,"yaw":stream.cart_state.yaw,"distance":stream.cart_state.distance,"wheels":stream.cart_state.wheels.duplicate(),"casters":stream.cart_state.casters.duplicate(),"cargo":stream.cargo.duplicate(),"cargo_offsets":offsets,"fall_angle":stream.fall_angle,"fall_target":stream.fall_target,"spilled_cargo":stream.spilled_cargo.duplicate(true)}}
	if not stream.spill_flights.is_empty():
		var motion := {}
		for id in stream.spill_flights:
			motion[str(id)] = encode_motion(stream.spill_flights[id])
		result.cart.motion = motion
	return result

static func number(value: Variant, low: float, high: float) -> bool:
	return (value is int or value is float) and is_finite(float(value)) and float(value)>=low and float(value)<=high

static func validate(stream: Stream, data: Variant) -> bool:
	if not data is Dictionary or data.size()!=4 or (data.get("version")!=1 and data.get("version")!=2 and data.get("version")!=3 and data.get("version")!=4 and data.get("version")!=5 and data.get("version")!=6 and data.get("version")!=7 and data.get("version")!=8 and data.get("version")!=9 and data.get("version")!=10 and data.get("version")!=11 and data.get("version")!=12 and data.get("version")!=13 and data.get("version")!=VERSION):
		return false
	var world: Variant = data.get("world")
	var expected := identity(stream)
	if not world is Dictionary or world.size()!=3 or world.get("seed")!=expected.seed or world.get("generation")!=expected.generation:
		return false
	var manifest: Variant = world.get("manifest")
	if manifest!=expected.manifest and not (manifest==PRE_FORK_MANIFEST and expected.manifest==FORK_MANIFEST):
		return false
	var states: Variant = data.get("containers")
	if not states is Dictionary or states.size()!=stream.container_state.size():
		return false
	for id in stream.container_state:
		var state: Variant = states.get(id)
		if not state is Dictionary or state.size()!=3 or not number(state.get("fraction"),0,1) or not number(state.get("target"),0,1):
			return false
		if float(state.target) not in [0.0,1.0] or not state.get("claimed") is bool:
			return false
		if state.claimed and not Stream.Interactions.LOOT.has(stream._entry(id).asset_id):
			return false
	if data.version>=5 and (not data.get("cart") is Dictionary or not Stream.cargo_valid(data.cart.get("cargo"))):
		return false
	if data.version>=6:
		var offsets: Variant = data.cart.get("cargo_offsets")
		if not offsets is Array or offsets.size()!=4:
			return false
		for i in range(4):
			var pair: Variant = offsets[i]
			if not pair is Array or pair.size()!=2 or not number(pair[0],-Stream.CARGO_CLEARANCE.x,Stream.CARGO_CLEARANCE.x) or not number(pair[1],-Stream.CARGO_CLEARANCE.y,Stream.CARGO_CLEARANCE.y):
				return false
			if float(data.cart.cargo[i])==0.0 and (float(pair[0])!=0.0 or float(pair[1])!=0.0):
				return false
	if data.version>=7:
		var angle: Variant = data.cart.get("fall_angle")
		if not number(angle,-PI*.5,PI*.5):
			return false
	if data.version==7 and not (is_zero_approx(float(data.cart.fall_angle)) or is_equal_approx(absf(float(data.cart.fall_angle)),PI*.5)):
		return false
	if data.version>=8:
		var target: Variant = data.cart.get("fall_target")
		if not number(target,-PI*.5,PI*.5) or float(target)*float(data.cart.fall_angle)<0.0:
			return false
	if data.version>=9 and not validate_spills(stream,data.cart,int(data.version)):
		return false
	if data.version>=14 and data.cart.has("motion") and not validate_motion(stream,data.cart):
		return false
	return not decode_cart(stream,data).is_empty()

static func validate_spills(stream: Stream,cart: Dictionary,version: int = VERSION) -> bool:
	var spilled: Variant = cart.get("spilled_cargo")
	if not spilled is Array or spilled.size()>8:
		return false
	var total := 0.0
	var count := 0
	for mass in cart.cargo:
		total += float(mass)
		if float(mass)>0.0:
			count += 1
	var ids := {}
	var positions: Array[Dictionary] = []
	for item in spilled:
		if not item is Dictionary or (item.size()!=5 and not (version>=10 and item.size()==6 and item.has("level"))) or not number(item.get("level",0),0,Stream.SPILL_MAX_LEVEL if version>=11 else 1) or float(item.get("level",0))!=floorf(float(item.get("level",0))) or not number(item.get("slot"),0,7) or float(item.slot)!=floorf(float(item.slot)) or not number(item.get("mass"),0,12) or float(item.mass)<=0.0 or not number(item.get("x"),-4096,4096) or not number(item.get("z"),-4096,4096) or not number(item.get("yaw"),-PI-.000001,PI+.000001):
			return false
		var id := int(item.slot)
		if ids.has(id) or not stream.spill_ground_valid(item):
			return false
		for other in positions:
			if Stream.spill_volume_overlap(item,other):
				return false
		positions.append(item)
		ids[id] = true
		total += float(item.mass)
		count += 1
	for item in positions:
		var chain := Stream.spill_chain(positions,item)
		if chain.is_empty() or not Stream.spill_stack_stability(chain).stable or not stream.spill_stack_ground_aligned(chain):
			return false
		if version<13:
			for member in chain:
				if absf(angle_difference(float(chain[0].yaw),float(member.yaw)))>.0001:
					return false
				if version<12 and Stream.spill_local_offset(chain[0],member).length()>.0001:
					return false
	return total<=Stream.MAX_CARGO and count<=8

static func decode_cart(stream: Stream, data: Dictionary) -> Dictionary:
	if data.version==1:
		var distance: Variant = data.get("cart_distance")
		if not number(distance,-12,12):
			return {}
		var entry := stream._entry("preview_servico_carrinho")
		var position := cart_position(entry,float(distance))
		var p := Vector2(position.x,position.z)
		var site: Rect2 = entry.site
		if not site.grow(-1.0).has_point(p) or stream.layout.chunk_key(p)!=entry.chunk or absf(stream.layout.height_at(p)-position.y)>.001:
			return {}
		return {"position":position,"yaw":entry.rotation_y,"distance":fposmod(float(distance),TAU*Stream.Interactions.WHEEL_RADIUS),"wheels":legacy_wheels(float(distance)),"casters":[0.0,0.0,0.0,0.0]}
	var cart: Variant = data.get("cart")
	if not cart is Dictionary or cart.size()!=mini(int(data.version),9)+2+(1 if data.version>=14 and cart.has("motion") else 0) or not number(cart.get("x"),-4096,4096) or not number(cart.get("z"),-4096,4096) or not number(cart.get("yaw"),-PI-.000001,PI+.000001) or not number(cart.get("distance"),0,TAU*Stream.Interactions.WHEEL_RADIUS):
		return {}
	var point := Vector2(float(cart.x),float(cart.z))
	var position := Vector3(point.x,stream.layout.height_at(point),point.y)
	if not stream.cart_ground_valid(position,float(cart.yaw)):
		return {}
	var wheels := legacy_wheels(float(cart.distance))
	if data.version>=3:
		var values: Variant = cart.get("wheels")
		if not values is Array or values.size()!=4:
			return {}
		for i in range(4):
			if not number(values[i],0,TAU):
				return {}
			wheels[i] = fposmod(float(values[i]),TAU)
	var casters := [0.0,0.0,0.0,0.0]
	if data.version>=4:
		var values: Variant = cart.get("casters")
		if not values is Array or values.size()!=4:
			return {}
		for i in range(4):
			if not number(values[i],-PI-.000001,PI+.000001):
				return {}
			casters[i] = float(values[i])
	return {"position":position,"yaw":float(cart.yaw),"distance":float(cart.distance),"wheels":wheels,"casters":casters}

static func legacy_wheels(distance: float) -> Array:
	var angle := fposmod(distance/Stream.Interactions.WHEEL_RADIUS,TAU)
	return [angle,angle,angle,angle]

static func cart_position(entry: Dictionary, distance: float) -> Vector3:
	return entry.position+Vector3.FORWARD.rotated(Vector3.UP,entry.rotation_y)*(-distance)

static func restore(stream: Stream, data: Variant) -> Error:
	if not stream.chunks.is_empty():
		return ERR_BUSY
	if not stream.prepare() or not validate(stream,data):
		return ERR_INVALID_DATA
	var next_inventory := {}
	for id in data.containers:
		if data.containers[id].claimed:
			var loot: Dictionary = Stream.Interactions.LOOT[stream._entry(id).asset_id]
			for item in loot:
				next_inventory[item] = int(next_inventory.get(item,0))+int(loot[item])
	var next_states := {}
	for id in data.containers:
		var state: Dictionary = data.containers[id]
		next_states[id] = {"fraction":float(state.fraction),"target":float(state.target),"claimed":state.claimed}
	stream.container_state = next_states
	stream.inventory = next_inventory
	stream.cart_state = decode_cart(stream,data)
	stream.cargo = data.cart.cargo.duplicate() if data.version>=5 else [0.0,0.0,0.0,0.0,0.0,0.0,0.0,0.0]
	stream.clear_spill_visuals()
	stream.clear_spill_fx()
	stream.spilled_cargo.clear()
	stream.spill_instances.clear()
	stream.spill_flights.clear()
	stream.spill_redirects = 0
	stream.spill_transfers = 0
	stream.spill_moving_contacts = 0
	stream.spill_spin_transfers = 0
	stream.spill_time_debt = 0.0
	stream.spill_lod_coarse = false
	stream.spill_lod_pending.clear()
	stream.spill_lod_members.clear()
	stream.spill_auto_window = {}
	stream.reset_spill_metrics()
	if data.version>=9:
		for item in data.cart.spilled_cargo:
			var restored := {"slot":int(item.slot),"mass":float(item.mass),"x":float(item.x),"z":float(item.z),"yaw":float(item.yaw)}
			if item.has("level"):
				restored.level = int(item.level)
			stream.spilled_cargo.append(restored)
	if data.version>=14:
		for id in data.cart.get("motion",{}):
			stream.spill_flights[int(id)] = decode_motion(data.cart.motion[id])
	stream.reset_cargo_positions()
	if data.version>=6:
		for i in range(4):
			stream.cargo_offsets[i] = Vector2(float(data.cart.cargo_offsets[i][0]),float(data.cart.cargo_offsets[i][1]))
	stream.fall_angle = float(data.cart.fall_angle) if data.version>=7 else 0.0
	stream.fall_target = float(data.cart.fall_target) if data.version>=8 else stream.fall_angle
	stream.cart_speed = 0.0
	stream.cart_blocked = false
	stream.reset_cart_load()
	return OK

# Deliberately use a separate file name and directory, never campaign saves.
static func save_file(stream: Stream, path: String = DEFAULT_PATH) -> Error:
	if not stream.prepare():
		return ERR_INVALID_DATA
	var data := snapshot(stream)
	if not validate(stream,data):
		return ERR_INVALID_DATA
	var absolute := ProjectSettings.globalize_path(path)
	var err := DirAccess.make_dir_recursive_absolute(absolute.get_base_dir())
	if err!=OK:
		return err
	var temp := absolute+".tmp"
	var file := FileAccess.open(temp,FileAccess.WRITE)
	if file==null:
		return FileAccess.get_open_error()
	file.store_string(JSON.stringify(data,"  ",true,true))
	file.flush()
	err = file.get_error()
	file.close()
	if err==OK:
		err = DirAccess.rename_absolute(temp,absolute)
	if err!=OK:
		DirAccess.remove_absolute(temp)
	return err

static func load_file(stream: Stream, path: String = DEFAULT_PATH) -> Error:
	if not stream.chunks.is_empty():
		return ERR_BUSY
	var file := FileAccess.open(path,FileAccess.READ)
	if file==null:
		return FileAccess.get_open_error()
	if file.get_length()>MAX_BYTES:
		file.close()
		return ERR_INVALID_DATA
	var parser := JSON.new()
	var err := parser.parse(file.get_as_text())
	file.close()
	if err!=OK:
		return ERR_PARSE_ERROR
	return restore(stream,parser.data)


# Explicit JSON representation; no Variant/object deserialization.
static func encode_motion(value: Variant) -> Variant:
	if value is Vector3:
		return [value.x,value.y,value.z]
	if value is Vector2:
		return [value.x,value.y]
	if value is Basis:
		return [encode_motion(value.x),encode_motion(value.y),encode_motion(value.z)]
	if value is Transform3D:
		return [encode_motion(value.basis),encode_motion(value.origin)]
	if value is Dictionary:
		var result := {}
		for key in value:
			result[key] = encode_motion(value[key])
		return result
	if value is Array:
		return value.duplicate(true)
	return value

static func vector_ok(value: Variant,count: int,limit: float) -> bool:
	return value is Array and value.size()==count and value.all(func(x):return number(x,-limit,limit))

static func vec3(value: Array) -> Vector3:
	return Vector3(float(value[0]),float(value[1]),float(value[2]))

static func basis_from_data(value: Variant) -> Variant:
	if not value is Array or value.size()!=3 or not value.all(func(v):return vector_ok(v,3,1.001)):
		return null
	var basis := Basis(vec3(value[0]),vec3(value[1]),vec3(value[2]))
	if absf(basis.determinant()-1.0)>.002 or not basis.is_equal_approx(basis.orthonormalized()):
		return null
	return basis

static func decode_motion(value: Variant,depth: int = 0) -> Dictionary:
	if not value is Dictionary or value.size()>32 or depth>1:
		return {}
	var result := {}
	for key in value:
		var v: Variant = value[key]
		match key:
			"origin","landing","rock_axis","cascade_axis":
				if not vector_ok(v,3,4096):
					return {}
				result[key] = vec3(v)
				if key.ends_with("_axis") and (absf(result[key].length()-1.0)>.002 or absf(result[key].y)>.001):
					return {}
			"start_basis":
				var b: Variant = basis_from_data(v)
				if b==null:
					return {}
				result[key] = b
			"tip_start":
				if not v is Array or v.size()!=2 or not vector_ok(v[1],3,4096):
					return {}
				var b: Variant = basis_from_data(v[0])
				if b==null:
					return {}
				result[key] = Transform3D(b,vec3(v[1]))
			"tip_edge":
				if not v is Dictionary or v.size()!=4 or not vector_ok(v.get("pivot"),3,.3) or not vector_ok(v.get("axis"),3,1.001) or not vector_ok(v.get("normal"),2,1.001) or not number(v.get("distance"),0,.3):
					return {}
				var axis := vec3(v.axis)
				if absf(axis.length()-1.0)>.002 or absf(axis.y)>.001:
					return {}
				result[key] = {"pivot":vec3(v.pivot),"axis":axis,"normal":Vector2(float(v.normal[0]),float(v.normal[1])),"distance":float(v.distance)}
			"arc":
				var arc := decode_motion(v,depth+1)
				if arc.is_empty() or arc.has("tip_edge") or arc.get("ground_slide",false) or arc.get("vertical_drop",false):
					return {}
				result[key] = arc
			"hit_ids","cascade_ids":
				if not v is Array or v.size()>8:
					return {}
				var ids: Array[int] = []
				for id in v:
					if not number(id,0,7) or float(id)!=floorf(float(id)) or ids.has(int(id)):
						return {}
					ids.append(int(id))
				result[key] = ids
			"ground_slide","vertical_drop","flat_release","rock","rock_reverse":
				if not v is bool:
					return {}
				result[key] = v
			"duration","elapsed","air","bounce","rebound","launch_y","tip_duration","tip_angle","peak","period":
				if not number(v,0,10):
					return {}
				result[key] = float(v)
			"yaw","spin":
				if not number(v,-TAU,TAU):
					return {}
				result[key] = float(v)
			"rock_impulse","rock_threshold","cascade_impulse":
				if not number(v,0,100000):
					return {}
				result[key] = float(v)
			"rock_pending":
				if not number(v,-100000,100000):
					return {}
				result[key] = float(v)
			"redirect_scale":
				if not number(v,0,1):
					return {}
				result[key] = float(v)
			"redirects":
				if not number(v,0,Stream.SPILL_REDIRECT_LIMIT) or float(v)!=floorf(float(v)):
					return {}
				result[key] = int(v)
			_:
				return {}
	for key in ["duration","elapsed","landing","yaw"]:
		if not result.has(key):
			return {}
	if float(result.duration)<.001 or float(result.elapsed)>float(result.duration)+.000001:
		return {}
	if result.get("rock",false):
		for key in ["tip_start","tip_edge","peak","period","rock_axis","rock_impulse","rock_threshold","rock_pending"]:
			if not result.has(key):
				return {}
		if float(result.period)<.25 or float(result.period)>.65 or float(result.peak)>.35 or not is_equal_approx(float(result.duration),float(result.period)*3.0):
			return {}
	elif result.has("tip_edge"):
		for key in ["tip_start","tip_angle","tip_duration","arc"]:
			if not result.has(key):
				return {}
		if float(result.tip_duration)<.001 or float(result.tip_angle)>.45 or not is_equal_approx(float(result.duration),float(result.tip_duration)+float(result.arc.duration)):
			return {}
	elif result.get("ground_slide",false) or result.get("vertical_drop",false):
		if not result.has("origin"):
			return {}
	else:
		for key in ["origin","air","bounce","rebound","spin"]:
			if not result.has(key):
				return {}
		if float(result.air)<.001 or not is_equal_approx(float(result.duration),float(result.air)+float(result.bounce)+Stream.SPILL_SLIDE_TIME):
			return {}
	if result.has("cascade_ids"):
		if result.cascade_ids.size()<2 or not result.has("cascade_axis") or not result.has("cascade_impulse"):
			return {}
	return result

static func validate_motion(stream: Stream,cart: Dictionary) -> bool:
	var motion: Variant = cart.motion
	if not motion is Dictionary or motion.is_empty() or motion.size()>8:
		return false
	for key in motion:
		if not key is String or not key.is_valid_int() or str(int(key))!=key:
			return false
		var matches: Array = cart.spilled_cargo.filter(func(item):return int(item.slot)==int(key))
		if matches.size()!=1:
			return false
		var item: Dictionary = matches[0]
		var flight := decode_motion(motion[key])
		if flight.is_empty():
			return false
		var landing := stream.spill_position(item)
		if not Vector3(flight.landing).is_equal_approx(landing) or not is_zero_approx(angle_difference(float(flight.yaw),float(item.yaw))):
			return false
		var end := Stream.spill_flight_pose(flight,float(flight.duration))
		if not end.is_equal_approx(Transform3D(Basis(Vector3.UP,float(item.yaw)),landing)):
			return false
		if flight.get("rock",false) and int(item.get("level",0))==0:
			return false
		if flight.has("cascade_ids"):
			for id in flight.cascade_ids:
				if int(id)==int(key) or not cart.spilled_cargo.any(func(other):return int(other.slot)==int(id)):
					return false
		# Bound the saved path to the local area and finite, traversable terrain.
		for i in range(17):
			var pose := Stream.spill_flight_pose(flight,float(flight.duration)*float(i)/16.0)
			if not pose.is_finite() or pose.origin.distance_to(landing)>3.0 or not stream.layout.passable(Vector2(pose.origin.x,pose.origin.z)):
				return false
	return true
