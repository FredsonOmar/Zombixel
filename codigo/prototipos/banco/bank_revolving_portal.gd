extends RefCounted
## Physics-only guided passage. The caller owns input, scene construction and probes.

const WALK_SPEED: float = 1.0
const ALIGN_SPEED: float = 0.8
const TURN_SPEED: float = 0.65
const SUBSTEP: float = 1.0 / 120.0
const SEAT_RADIUS: float = 0.38
const STEP_RADIUS: float = 0.84
const CLEAR_RADIUS: float = 1.10
const RAISED_HEIGHT: float = 0.10
const FLOOR_CLEARANCE: float = 0.003
const POSITION_EPSILON: float = 0.0001
const ANGLE_EPSILON: float = 0.000001
const COLLISION_MARGIN: float = 0.001

var phase: String = "idle"
var paused: bool = false
var enabled: bool = true
var angle: float = 0.0
var progress: float = 0.0
var completed_passages: int = 0
var blocked: bool = false
var notice: String = "Pronto para passagem."
var actor: CharacterBody3D = null
var center: Vector3 = Vector3.ZERO
## Optional: proposed absolute rotor angle -> true when safe to turn.
var obstruction_probe: Callable = Callable()

var _portal_id: String = ""
var _rotor: AnimatableBody3D = null
var _direction: float = 1.0
var _entry_phi: float = 0.0
var _orbit_phi: float = 0.0
var _alignment_target: float = 0.0
var _turned: float = 0.0


func configure(portal_id: String, rotor: AnimatableBody3D, pivot_center: Vector3, direction: float = 1.0) -> void:
	# Reconfiguration cancels any previous ownership; no actor is repositioned.
	_release_actor()
	_portal_id = portal_id
	_rotor = rotor
	center = pivot_center
	_direction = -1.0 if direction < 0.0 else 1.0
	reset()
	if not is_instance_valid(_rotor):
		enabled = false
		notice = "Portal %s sem rotor válido." % _portal_id


func request_passage(candidate: CharacterBody3D) -> bool:
	if phase != "idle" or actor != null:
		return false
	if not enabled or paused:
		notice = "Portal indisponível ou pausado."
		return false
	if not is_instance_valid(_rotor) or not is_instance_valid(candidate):
		notice = "Rotor ou personagem inválido."
		return false
	var offset: Vector3 = candidate.global_position - center
	var horizontal: Vector2 = Vector2(offset.x, offset.z)
	if horizontal.length() > 1.6 or absf(offset.x) > 0.7:
		notice = "Aproxime-se da entrada do portal."
		return false
	actor = candidate
	actor.velocity = Vector3.ZERO
	_entry_phi = -PI / 2.0 if offset.z >= 0.0 else PI / 2.0
	_orbit_phi = _entry_phi
	# Three blades: compartment centres are angle + PI/3 + k*TAU/3.
	var sector: float = TAU / 3.0
	var correction: float = wrapf(_entry_phi - PI / 3.0 - angle, -sector / 2.0, sector / 2.0)
	_alignment_target = angle + correction
	_turned = 0.0
	progress = 0.0
	blocked = false
	phase = "align"
	notice = "Alinhando compartimento; aguarde."
	return true


func tick(delta: float) -> void:
	if phase == "idle":
		return
	if not is_instance_valid(actor):
		_cancel("Passagem cancelada: personagem removido.")
		return
	if not is_instance_valid(_rotor):
		_cancel("Passagem cancelada: rotor removido.")
		return
	actor.velocity = Vector3.ZERO
	if paused or not enabled:
		return
	if not is_finite(delta) or delta <= 0.0:
		return
	# Bound hitch catch-up; never execute a large unswept angular jump.
	var remaining: float = minf(delta, 0.1)
	blocked = false
	while remaining > 0.0 and phase != "idle":
		var step: float = minf(remaining, SUBSTEP)
		remaining -= step
		_step(step)
		if blocked:
			break


func reset() -> void:
	_release_actor()
	phase = "idle"
	paused = false
	enabled = true
	angle = 0.0
	progress = 0.0
	completed_passages = 0
	blocked = false
	_turned = 0.0
	_alignment_target = 0.0
	_entry_phi = 0.0
	_orbit_phi = 0.0
	if is_instance_valid(_rotor):
		_apply_angle()
	notice = "Portal reiniciado; personagem liberado sem reposicionamento."


func set_paused(value: bool) -> void:
	paused = value
	if is_instance_valid(actor):
		actor.velocity = Vector3.ZERO
	if paused:
		notice = "Passagem pausada."
	elif phase != "idle":
		notice = "Passagem retomada."
	else:
		notice = "Pronto para passagem."


func set_enabled(value: bool) -> void:
	enabled = value
	if is_instance_valid(actor):
		actor.velocity = Vector3.ZERO
	if not enabled:
		notice = "Portal desativado; passagem suspensa."
	elif phase != "idle":
		notice = "Passagem retomada."
	else:
		notice = "Pronto para passagem."


func _step(delta: float) -> void:
	match phase:
		"align":
			var proposed: float = move_toward(angle, _alignment_target, ALIGN_SPEED * delta)
			if absf(proposed - angle) > ANGLE_EPSILON:
				if not _safe_angle(proposed):
					return
				angle = proposed
				_apply_angle()
			if absf(angle - _alignment_target) <= ANGLE_EPSILON:
				phase = "approach"
				notice = "Entre no compartimento alinhado."
		"approach":
			if _walk_to(_radial_point(_entry_phi, CLEAR_RADIUS, FLOOR_CLEARANCE), delta):
				phase = "step_up"
		"step_up":
			# Explicit diagonal up-step over the fixed 70 mm ring; no teleport.
			if _walk_to(_radial_point(_entry_phi, STEP_RADIUS, RAISED_HEIGHT), delta):
				phase = "board"
		"board":
			if _walk_to(_radial_point(_entry_phi, SEAT_RADIUS, RAISED_HEIGHT), delta):
				phase = "rotate"
				notice = "Passagem em andamento."
		"rotate":
			_rotate_step(delta)
		"unboard":
			if _walk_to(_radial_point(_orbit_phi, STEP_RADIUS, RAISED_HEIGHT), delta):
				phase = "exit"
		"exit":
			if _walk_to(_radial_point(_orbit_phi, CLEAR_RADIUS, FLOOR_CLEARANCE), delta):
				completed_passages += 1
				progress = 1.0
				phase = "idle"
				blocked = false
				_release_actor()
				notice = "Passagem concluída."


func _rotate_step(delta: float) -> void:
	var turn: float = minf(TURN_SPEED * delta, PI - _turned)
	var proposed: float = angle + _direction * turn
	if not _safe_angle(proposed):
		return
	var next_phi: float = _entry_phi + _direction * (_turned + turn)
	var target: Vector3 = _radial_point(next_phi, SEAT_RADIUS, RAISED_HEIGHT)
	# Sweep the capsule first. A blocked capsule must never advance the rotor.
	if not _sweep_actor(target - actor.global_position):
		return
	angle = proposed
	_orbit_phi = next_phi
	_turned += turn
	progress = clampf(_turned / PI, 0.0, 1.0)
	_apply_angle()
	notice = "Passagem em andamento."
	if PI - _turned <= ANGLE_EPSILON:
		phase = "unboard"
		notice = "Saindo do compartimento."


func _walk_to(target: Vector3, delta: float) -> bool:
	var displacement: Vector3 = target - actor.global_position
	if displacement.length() <= POSITION_EPSILON:
		return true
	var movement: Vector3 = displacement.limit_length(WALK_SPEED * delta)
	if not _sweep_actor(movement):
		return false
	notice = "Caminhando pelo portal."
	return actor.global_position.distance_to(target) <= POSITION_EPSILON


func _sweep_actor(motion: Vector3) -> bool:
	# Preflight avoids partial advancement and preserves the orbit on obstruction.
	var prediction: KinematicCollision3D = actor.move_and_collide(motion, true, COLLISION_MARGIN)
	if prediction != null:
		_set_blocked("Caminho obstruído; libere a passagem para continuar.")
		return false
	var collision: KinematicCollision3D = actor.move_and_collide(motion, false, COLLISION_MARGIN)
	if collision != null:
		# No rollback teleport: stop here and retry the same target next tick.
		_set_blocked("Movimento interrompido por colisão; aguardando caminho livre.")
		return false
	return true


func _safe_angle(proposed: float) -> bool:
	if obstruction_probe.is_valid() and not bool(obstruction_probe.call(proposed)):
		_set_blocked("Rotor obstruído; afaste o personagem da porta.")
		return false
	return true


func _radial_point(phi: float, radius: float, height: float) -> Vector3:
	return center + Vector3(cos(phi) * radius, height, -sin(phi) * radius)


func _apply_angle() -> void:
	# Pivot/identity parent axes are established by the scene owner.
	var rotation: Vector3 = _rotor.rotation
	rotation.y = angle
	_rotor.rotation = rotation


func _set_blocked(message: String) -> void:
	blocked = true
	notice = message


func _release_actor() -> void:
	if is_instance_valid(actor):
		actor.velocity = Vector3.ZERO
	actor = null


func _cancel(message: String) -> void:
	_release_actor()
	phase = "idle"
	progress = 0.0
	blocked = false
	notice = message
