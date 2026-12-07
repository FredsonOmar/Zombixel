extends RefCounted
## Local audio presentation. PCM format and packet bounds belong to the voice protocol.

const VOICE_BUS: StringName = &"Voz"
const CAPTURE_BUFFER_SECONDS := 0.12
const PLAYBACK_BUFFER_SECONDS := 0.12
const SPEAKER_IDLE_MSEC := 2000
const PROXIMITY_FALLOFF_METRES := 22.0
# Local presentation only: smooth packet gain transitions without adding latency.
const GAIN_RAMP_SECONDS := 0.008
const GAIN_RESET_GAP_MSEC := 150
