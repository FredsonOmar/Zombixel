extends RefCounted
const BUS := &"Combate"
const POOL_SIZE := 16
const SAMPLES := {
	"disparo": [preload("res://assets/audio/combate/disparo_0.wav"), preload("res://assets/audio/combate/disparo_1.wav"), preload("res://assets/audio/combate/disparo_2.wav")],
	"golpe": [preload("res://assets/audio/combate/golpe_0.wav"), preload("res://assets/audio/combate/golpe_1.wav"), preload("res://assets/audio/combate/golpe_2.wav")],
	"impacto": [preload("res://assets/audio/combate/impacto_0.wav"), preload("res://assets/audio/combate/impacto_1.wav"), preload("res://assets/audio/combate/impacto_2.wav")],
	"recarga": [preload("res://assets/audio/combate/recarga_0.wav"), preload("res://assets/audio/combate/recarga_1.wav"), preload("res://assets/audio/combate/recarga_2.wav")],
	"infectado": [preload("res://assets/audio/combate/infectado_0.wav"), preload("res://assets/audio/combate/infectado_1.wav"), preload("res://assets/audio/combate/infectado_2.wav")],
	"ataque_infectado": [preload("res://assets/audio/combate/ataque_infectado_0.wav"), preload("res://assets/audio/combate/ataque_infectado_1.wav"), preload("res://assets/audio/combate/ataque_infectado_2.wav")],
}
const GAIN := {"disparo": -5.0, "golpe": -15.0, "impacto": -11.0, "recarga": -17.0, "infectado": -18.0, "ataque_infectado": -12.0}
const RANGE := {"disparo": 65.0, "golpe": 14.0, "impacto": 20.0, "recarga": 10.0, "infectado": 22.0, "ataque_infectado": 24.0}
