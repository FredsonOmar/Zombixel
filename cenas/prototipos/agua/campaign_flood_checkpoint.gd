extends RefCounted
# JSON-safe, versioned binary payload; object deserialization is never enabled.
const GRID:=preload("res://cenas/prototipos/agua/campaign_flood_grid.gd")
const MAX_BYTES:=1048576
static func valid_window(layout: RefCounted,at: Vector2,dims: Vector2i) -> bool:
	if layout==null or not at.is_finite() or dims.x<=0 or dims.y<=0 or dims.x>16384 or dims.y>16384 or dims.x*dims.y>16384:
		return false
	if not at.is_equal_approx((at/GRID.DX).round()*GRID.DX):
		return false
	var area:=Rect2(at,Vector2(dims)*GRID.DX)
	if not layout.bounds.encloses(area):
		return false
	for body: Dictionary in layout.water:
		if body.rect.intersects(area): return false
	return true

static func encode(grid: RefCounted,weather: bool) -> Dictionary:
	var state: Dictionary=grid.export_state()
	var bytes:=var_to_bytes(state)
	if bytes.is_empty() or bytes.size()>MAX_BYTES:
		return {}
	return {"version":1,"payload":Marshalls.raw_to_base64(bytes),"weather":weather,"contacts":grid.contact_enabled}

static func decode(layout: RefCounted,document: Variant) -> Dictionary:
	if not document is Dictionary or document.size()!=4 or document.get("version")!=1 or not document.get("payload") is String or not document.get("weather") is bool or not document.get("contacts") is bool:
		return {}
	var encoded: String=document.payload
	if encoded.is_empty() or encoded.length()>ceili(MAX_BYTES*4.0/3.0)+4:
		return {}
	if encoded.length()%4!=0:
		return {}
	var alphabet:=RegEx.new()
	alphabet.compile("^[A-Za-z0-9+/]+={0,2}$")
	if alphabet.search(encoded)==null:
		return {}
	var bytes:=Marshalls.base64_to_raw(encoded)
	if bytes.is_empty() or bytes.size()>MAX_BYTES or Marshalls.raw_to_base64(bytes)!=encoded:
		return {}
	var state: Variant=bytes_to_var(bytes)
	if not state is Dictionary or state.get("version") not in [4,5,6] or not state.get("origin") is Vector2 or not state.get("size") is Vector2i:
		return {}
	if not valid_window(layout,state.origin,state.size):
		return {}
	var grid:=GRID.new(layout,state.origin,state.size)
	# Require the complete known schema before the typed hydraulic validator.
	var schema: Dictionary=grid.export_state()
	if state.version<6:
		schema.erase("canopy_enabled")
		schema.erase("canopy_water")
	if state.version==4:
		for key in ["sediment_enabled","suspended","settled","foam_mass","sediment_input","sediment_out"]:
			schema.erase(key)
	if state.size()!=schema.size():
		return {}
	for key in schema:
		if not state.has(key): return {}
	if not grid.restore_state(state):
		return {}
	if grid.storm_enabled and not document.weather:
		return {}
	grid.contact_enabled=document.contacts
	return {"grid":grid,"weather":document.weather}
