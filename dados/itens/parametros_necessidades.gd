extends RefCounted

## Below this reserve, hunger limits capacity and thirst slows recovery.
const NEEDS_RESERVE_THRESHOLD: float = 60.0
const HUNGER_CAPACITY_PENALTY: float = 0.30
const THIRST_RECOVERY_PENALTY: float = 0.40
