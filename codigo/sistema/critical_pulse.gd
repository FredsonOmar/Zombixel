extends AudioStreamPlayer
## Local presentation only. A new session sets a baseline, never a false hit.
const Profile = preload("res://dados/audio/critical_pulse_profile.gd")
var _session_id := 0
var _health := 0.0

func _ready() -> void:
	# Keep the low beat below crouched footfalls on dirt and asphalt.
	volume_db = -31.0
	stream = Profile.make_stream()

func _physics_process(_delta: float) -> void:
	var game = get_parent()
	if not game.authoritative or game.network.active or game.campaign == null or game.session == null or game.campaign.ended or game.simulation_paused():
		_session_id = 0
		if playing:
			stop()
		return
	var current_id: int = game.session.get_instance_id()
	var health: float = game.session.health
	if current_id != _session_id or health <= 0.0 or health >= Profile.RECOVERED:
		if playing:
			stop()
	elif _health > Profile.THRESHOLD and health <= Profile.THRESHOLD and not playing:
		# Natural healing can cross 35 again before this warning finishes.
		play()
	_session_id = current_id
	_health = health
