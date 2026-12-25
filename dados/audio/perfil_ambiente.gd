extends RefCounted
## Local presentation only; values are initial tuning, pending listening tests.
const BUS := &"Ambiente"
const FADE_SECONDS := 2.5
const WATER_RADIUS := 45.0
const WATER_PAN_SECONDS := 0.15
const EAR_HEIGHT := 1.5
const EVENT_MIN_DISTANCE := 8.0
const EVENT_MAX_DISTANCE := 22.0
const EVENT_UNIT_SIZE := 10.0
const EVENT_RADIUS := 45.0
const EVENT_MIN_SECONDS := 12.0
const EVENT_MAX_SECONDS := 30.0
const BED_GAINS := Vector3(0.16, 0.20, 0.23)
const EVENT_GAIN := 0.12
const BEDS := [
	preload("res://assets/audio/ambiente/vento.wav"),
	preload("res://assets/audio/ambiente/folhas.wav"),
	preload("res://assets/audio/ambiente/agua.wav"),
]
const EVENTS := [
	[preload("res://assets/audio/ambiente/day_0.wav"), preload("res://assets/audio/ambiente/day_1.wav"), preload("res://assets/audio/ambiente/day_2.wav")],
	[preload("res://assets/audio/ambiente/night_0.wav"), preload("res://assets/audio/ambiente/night_1.wav"), preload("res://assets/audio/ambiente/night_2.wav")],
	[preload("res://assets/audio/ambiente/urban_0.wav"), preload("res://assets/audio/ambiente/urban_1.wav"), preload("res://assets/audio/ambiente/urban_2.wav")],
]
