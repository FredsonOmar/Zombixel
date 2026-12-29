extends RefCounted
## Short, decelerating double beats. No audio import or looping.
const THRESHOLD := 35.0
const RECOVERED := 40.0
const RATE := 22050
const BEATS := [0.0, 0.48, 1.06, 1.76]
const DURATION := 2.20

static func make_stream() -> AudioStreamWAV:
	var pcm := PackedByteArray()
	pcm.resize(roundi(RATE * DURATION) * 2)
	for beat in BEATS.size():
		var strength := 0.76 * pow(0.73, beat)
		_thump(pcm, BEATS[beat], 92.0, strength)
		_thump(pcm, BEATS[beat] + 0.16, 116.0, strength * 0.58)
	var sound := AudioStreamWAV.new()
	sound.format = AudioStreamWAV.FORMAT_16_BITS
	sound.mix_rate = RATE
	sound.data = pcm
	return sound

static func _thump(pcm: PackedByteArray, start: float, frequency: float, strength: float) -> void:
	var offset := roundi(start * RATE)
	var count := roundi(0.14 * RATE)
	for i in count:
		var t := float(i) / RATE
		var phase := TAU * frequency * (t - 1.3 * t * t)
		var envelope := sin(PI * i / count) * exp(-19.0 * t)
		var sample := strength * envelope * (sin(phase) + 0.28 * sin(2.0 * phase))
		pcm.encode_s16((offset + i) * 2, roundi(sample * 32767.0))
