# Ground ageing V4 (TASK-019)

Shader: res://assets/shaders/residential_ground.gdshader

Ageing is independent of wetness and defaults to zero. Use ageing in [0, 1] to blend in weathering; grime_strength and grime_tint control irregular staining, crack_strength controls the visible fissure overlay, and crack_scale controls its world-space frequency. The fissure mask is a warped, gated noise contour with footprint-based smoothing and distance fade. It is a surface color/roughness effect, not geometry or a measured fracture simulation. Soil can use crack_strength = 0. No new texture samples are required.

Tested artistic starting points (ageing = 1, crack_scale = 0.8):
| Material | grime_strength | crack_strength |
| --- | --- | --- |
| Asphalt | 0.75 | 0.90 |
| Concrete | 0.80 | 0.85 |
| Soil / grass path | 0.35 | 0.00 |

Weathering is applied before wetness so moisture responds to the aged roughness. At ageing = 0 the V3 dry and wet outputs remain unchanged.

Evidence: Godot 4.7.2 Forward+ / Vulkan, RX 6600, isolated 960x540 fixture with three real scan textures. Seven comparisons passed: V3 dry identity, half-age change, full-age change, crack toggle, combined wet-age response, wet reset and dry reset. Nine captures and fixture are local in output/task019-ground-v4/. Full campaign regression and gameplay integration remain unverified. Recommended next step: improve fissure topology and test oblique/distant views.
