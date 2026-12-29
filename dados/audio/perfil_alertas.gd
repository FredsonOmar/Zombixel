extends RefCounted
## Non-musical noise bursts, short attack and smooth release. No imported sample.
const RATE := 22050
const RANGE := 12.0
const GAP := 0.36
const LENGTH := [0.0, 0.29, 0.20, 0.15, 0.11]

static func make(kind: int) -> AudioStreamWAV:
	var rng := RandomNumberGenerator.new()
	rng.seed = 521 + kind
	var n := roundi(RATE * LENGTH[kind])
	var pcm := PackedByteArray()
	pcm.resize(n * 2)
	var low := 0.0
	var slow := 0.0
	for i in n:
		var x := float(i) / n
		var noise := rng.randf_range(-1.0, 1.0)
		low = lerpf(low, noise, [0.0, 0.13, 0.27, 0.55, 0.74][kind])
		slow = lerpf(slow, low, 0.045)
		var env := sin(PI * x) * exp(-x * kind)
		if kind == 2:
			env *= 0.18 + 0.82 * absf(cos(TAU * x))
		elif kind == 4:
			env = sin(PI * x) * (0.3 + 0.7 * absf(cos(TAU * x)))
		elif kind >= 3:
			env = minf(x * 35.0, 1.0) * pow(1.0 - x, 3)
		var wave := low - slow
		pcm.encode_s16(i * 2, roundi(wave * env * 15000.0))
	var sound := AudioStreamWAV.new()
	sound.format = AudioStreamWAV.FORMAT_16_BITS
	sound.mix_rate = RATE
	sound.data = pcm
	return sound
