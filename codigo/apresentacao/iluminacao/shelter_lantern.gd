extends RefCounted
## Presentation-only lantern on the active shelter's existing workbench.
## No powered abandoned buildings, no player inventory or network mutations.
var _holder: Node3D
var _light: OmniLight3D
var _diffuser: StandardMaterial3D
var _last_settings: Array = []
const HOUSING_LAYER := 1 << 18
const DISTRIBUTION = preload("res://codigo/apresentacao/iluminacao/lantern_distribution.png")

func sync(owner: Node3D, profile: Resource, minute: float) -> void:
	var shelter: Node3D = null
	if profile.shelter_lantern_enabled and is_instance_valid(owner) and "actors" in owner:
		var actors: Variant = owner.get("actors")
		if is_instance_valid(actors) and actors is Node3D:
			shelter = actors.get_node_or_null("BuiltShelter") as Node3D
	var bench: Node3D = shelter.get_node_or_null("Workbench") as Node3D if is_instance_valid(shelter) else null
	if not is_instance_valid(bench):
		_release()
		return
	if not is_instance_valid(_holder) or _holder.get_parent() != bench:
		_release()
		_build(bench)
	# Lamp is a visible prop throughout the day; emitter fades in after sunset.
	var height := sin((fposmod(minute,1440.0)-360.0)/720.0*PI)
	var weight := 1.0-smoothstep(-0.16,0.12,height)
	var use_projector: bool = profile.shelter_lantern_photometry and RenderingServer.get_current_rendering_method() == "forward_plus"
	var contact:bool=profile.nocturnal_contact_shadows_experimental and RenderingServer.get_current_rendering_method()=="forward_plus"
	var settings: Array = [profile.shelter_lantern_color,profile.shelter_lantern_range,profile.shelter_lantern_scatter,use_projector,profile.shelter_lantern_emitter_size,profile.shelter_lantern_shadow_bias,profile.shelter_lantern_normal_bias,profile.shelter_lantern_shadow_blur,profile.shelter_lantern_dual_paraboloid,contact]
	if settings != _last_settings:
		_light.light_color = profile.shelter_lantern_color
		_light.omni_range = profile.shelter_lantern_range
		_light.light_volumetric_fog_energy = profile.shelter_lantern_scatter
		_light.light_projector = DISTRIBUTION if use_projector else null
		# The analytic projector already accounts for the housing. Exclude only
		# the housing from its own shadow map to avoid double occlusion and acne.
		# Keep its ordinary solar/lunar shadow; leave every other caster intact.
		_light.shadow_caster_mask = 0xffffffff & ~HOUSING_LAYER if use_projector else 0xffffffff
		for label in ["Base","Cap"]:
			var part := _holder.get_node(label) as MeshInstance3D
			part.layers = HOUSING_LAYER if use_projector else 1
		_light.light_size = profile.shelter_lantern_emitter_size
		_light.shadow_bias = profile.shelter_lantern_shadow_bias*(0.72 if contact else 1.0)
		_light.shadow_normal_bias = profile.shelter_lantern_normal_bias*(0.62 if contact else 1.0)
		_light.shadow_blur = profile.shelter_lantern_shadow_blur*(0.85 if contact else 1.0)
		_light.omni_shadow_mode = OmniLight3D.SHADOW_DUAL_PARABOLOID if profile.shelter_lantern_dual_paraboloid else OmniLight3D.SHADOW_CUBE
		_diffuser.emission = profile.shelter_lantern_color
		_last_settings = settings
	var energy: float = profile.shelter_lantern_energy*weight
	if not is_equal_approx(_light.light_energy,energy):
		_light.light_energy = energy
	if _light.visible != (weight > 0.001):
		_light.visible = weight > 0.001
	if not is_equal_approx(_diffuser.emission_energy_multiplier,2.5*weight):
		_diffuser.emission_energy_multiplier = 2.5*weight

func _release() -> void:
	if is_instance_valid(_holder):
		_holder.free()
	_holder = null
	_light = null
	_diffuser = null
	_last_settings.clear()

func _build(bench: Node3D) -> void:
	_holder = Node3D.new()
	_holder.name = "LightingShelterLantern"
	bench.add_child(_holder)
	# Workbench is a 1.2m tall box centered at y=0.6, relative to shelter.
	# Derive top from local mesh bounds, keeping the source on the actual surface.
	var top := 0.6
	if bench is MeshInstance3D and bench.mesh != null:
		top = bench.get_aabb().end.y
	_holder.position = Vector3(0,top+0.015,0)
	var metal := StandardMaterial3D.new()
	metal.albedo_color = Color("48463d")
	metal.metallic = 0.45
	metal.roughness = 0.63
	_diffuser = StandardMaterial3D.new()
	_diffuser.albedo_color = Color("b9ad83")
	_diffuser.roughness = 0.32
	_diffuser.emission_enabled = true
	_cylinder("Base",0.105,0.055,0.0275,metal)
	_cylinder("Diffuser",0.073,0.17,0.14,_diffuser,false)
	_cylinder("Cap",0.095,0.045,0.2475,metal)
	_light = OmniLight3D.new()
	_light.name = "LanternLight"
	_light.omni_attenuation = 2.0
	_light.light_size = 0.075
	_light.light_indirect_energy = 0.5
	_light.shadow_enabled = true
	_light.shadow_bias = 0.04
	_light.shadow_normal_bias = 0.35
	_light.shadow_blur = 1.2
	_light.omni_shadow_mode = OmniLight3D.SHADOW_CUBE
	_holder.add_child(_light)
	_light.position = Vector3(0,0.14,0)

func _cylinder(label: String, radius: float, height: float, y: float, material: Material, shadow: bool = true) -> void:
	var m := MeshInstance3D.new()
	m.name = label
	var mesh := CylinderMesh.new()
	mesh.top_radius = radius
	mesh.bottom_radius = radius
	mesh.height = height
	mesh.radial_segments = 16
	mesh.rings = 1
	m.mesh = mesh
	m.material_override = material
	if not shadow:
		m.cast_shadow = GeometryInstance3D.SHADOW_CASTING_SETTING_OFF
	_holder.add_child(m)
	m.position.y = y
