extends RefCounted
## Presentation-only sound parameters, in world metres.
const BUS := &"Passos"
const WALK_STRIDE := 0.85
const RUN_STRIDE := 1.15
const CROUCH_STRIDE := 0.65
const MAX_JUMP := 1.8
# Require sustained descent well beyond the actor's 0.28 m stair step.
const LAND_AIR_SECONDS := 0.24
const LAND_DOWN_SPEED := 4.5
const LAND_DB := -17.0
const LAND_CROUCH_DB := -23.0
const RANGE := 24.0
const POOL_SIZE := 12
const SAMPLES := {
	"terra": [preload("res://assets/audio/passos/terra_0.wav"), preload("res://assets/audio/passos/terra_1.wav"), preload("res://assets/audio/passos/terra_2.wav")],
	"grama": [preload("res://assets/audio/passos/grama_0.wav"), preload("res://assets/audio/passos/grama_1.wav"), preload("res://assets/audio/passos/grama_2.wav")],
	"asfalto": [preload("res://assets/audio/passos/asfalto_0.wav"), preload("res://assets/audio/passos/asfalto_1.wav"), preload("res://assets/audio/passos/asfalto_2.wav")],
	"concreto": [preload("res://assets/audio/passos/concreto_0.wav"), preload("res://assets/audio/passos/concreto_1.wav"), preload("res://assets/audio/passos/concreto_2.wav")],
	"madeira": [preload("res://assets/audio/passos/madeira_0.wav"), preload("res://assets/audio/passos/madeira_1.wav"), preload("res://assets/audio/passos/madeira_2.wav")],
	"agua": [preload("res://assets/audio/passos/agua_0.wav"), preload("res://assets/audio/passos/agua_1.wav"), preload("res://assets/audio/passos/agua_2.wav")],
	"metal": [preload("res://assets/audio/passos/metal_0.wav"), preload("res://assets/audio/passos/metal_1.wav"), preload("res://assets/audio/passos/metal_2.wav")],
}
