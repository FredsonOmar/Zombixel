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

## V5 - Fracture network and apparent relief

Replaces the original contour with approximate jittered cell boundaries, warped in world space and gated by local ageing. Variable core width, weathered shoulders and fine secondary fissures are procedural. crack_branches (0..1, default 0.55) controls secondary details. crack_relief (0..0.025, default 0.008) controls a shallow virtual depression via view-space screen derivatives, not real displacement. Crack masks also increase local wet retention; the normal map and existing PBR texture reads remain in place. Additional ALU cost was not benchmarked.

Evidence: Godot 4.7.2 Forward+ Vulkan on RX 6600, 16 captures at 960x540, orthographic sizes 5, 9, 20 and 100, including a low-angle view. Ten comparisons passed: V4 dry identity, V4/V5 aged difference, relief toggle, branch toggle, crack toggle, wet-age response, V4 wet identity, close relief, far crack fade, oblique relief. Dry and unaged wet outputs remain pixel-identical. At size 100 the crack toggle produces identical images. Local fixture and captures: output/task019-ground-v5/.

Limitations: close-up network still has recognizable cellular topology; secondary fissures approximate branches rather than simulating physical propagation. No geometric chips, actual fracture depth, weather linkage or complete campaign validation. Next: break closed cells with independent fracture segments and improve material-specific morphology.

## V6 - Material-specific fracture morphology

crack_pattern = 0 (default) retains a localized, anisotropic fatigue network for asphalt, with irregular interruptions. crack_pattern = 1 uses finite, bent segments with varied orientation and length for concrete, avoiding forced closed cells. Set explicitly per ShaderMaterial; soil should retain crack_strength = 0. crack_spalling (0..1, default 0.45) adds small irregular edge erosion and changes color, roughness and virtual relief. Tested at 0.65. Neither cracks nor spalling create actual geometry, debris or collision.

Evidence: Godot 4.7.2 Forward+ Vulkan on RX 6600, 19 captures at 960x540, four camera configurations. Thirteen comparisons passed, including all ten V5 checks adapted to V6 plus pattern swap, spall toggle and close V5/V6 difference. Dry and unaged wet identity and distant fade each measured zero mean RGB difference. Inspection of close captures confirms finite concrete paths rather than the closed V5 cell network. Local fixture and captures: output/task019-ground-v6/. No additional texture fetches; GPU ALU/frame cost and full campaign regression remain unmeasured. Profiles are optional and not wired into campaign weather or material creation.

## V7 - Environmental surface deposits

Independent optional controls: dust_amount, moss_amount, mineral_amount (all default 0). damp_history (default 0.65) is a caller-supplied long-term dampness proxy, not a weather simulation. Dust, biological deposits and efflorescence use world-space masks with footprint-filtered detail. Dust and mineral visibility decrease under instantaneous wetness; moss coverage depends on damp_history and reduces the smooth wet-film response. No geometry, extra texture samples or gameplay state changes.

Tested artistic profiles (damp_history = 0.8, ageing = 0.7):
| Material | dust_amount | moss_amount | mineral_amount |
| --- | --- | --- | --- |
| Asphalt | 0.65 | 0.35 | 0.00 |
| Concrete | 0.45 | 0.75 | 0.65 |
| Soil / grass path | 0.20 | 0.55 | 0.00 |

Evidence: Godot 4.7.2 Forward+ Vulkan on RX 6600, 18 captures at 960x540, 15/15 image comparisons passed. The aged V6 dry and wet images remain pixel-identical with new effects disabled; reset and zero damp history controls also match. Wet dust and wet mineral visibility are reduced relative to their respective dry comparisons. Close and distant views tested. Local fixture and captures: output/task019-ground-v7/. The masks are artistic approximations of sheltered areas and deposits, not measured humidity, shade, biological growth or salt transport. Mineral rings and moss shading can still appear stylized up close. GPU cost and full campaign regression remain unmeasured; controls are not wired into campaign weather.

## V8 - Microstructure and exposure of surface deposits

deposit_detail (0..1, default 0.8) adds irregular fine edges, granular powder, moss tuft variation and interrupted mineral crusts instead of continuous rings. deposit_relief (0..0.008, default 0.0025) adds a virtual micro-height normal perturbation with pixel-footprint fade; no displacement. deposit_exposure (0..1, default 0.5) is an artistic caller control: sheltered surfaces retain more deposits, exposed ones less. No real shelter detection or accumulated environmental state. At detail = 0 and exposure = 0.5, V7 deposit appearance is preserved. All deposit amounts still default to zero.

Evidence: Godot 4.7.2 Forward+ Vulkan on RX 6600, 24 captures at 960x540, 20/20 comparisons passed. V7 aged dry/wet identities, reset, zero damp history, legacy deposit profile and distant relief toggle all yielded zero mean RGB difference. Close relief and sheltered/exposed profiles changed rendered pixels. Close-up inspection found fewer conspicuous mineral rings; relief remains subtle. Local fixture and captures: output/task019-ground-v8/. No additional texture samples; ALU cost, full campaign regression and runtime weather linkage remain unverified.

## V9 - Work avoidance and GPU timing

The four hashed UV offsets are computed once and reused across the three PBR maps (still 12 texture reads). Fully filtered noise octaves return 0.5 without hashing. Fracture topology evaluation is skipped when its existing visibility fade is zero; height derivatives remain outside the per-fragment conditional. No visual quality parameter was changed.

Evidence: Godot 4.7.2 Forward+ Vulkan / RX 6600, 960x540. RenderingServer viewport GPU time, 40 warm-up frames then 60 positive samples per condition, median in ms. Two passes in opposite order:
| Scenario | V8 forward | V9 forward | V8 reverse | V9 reverse |
| --- | --- | --- | --- | --- |
| Dry | 0.969 | 0.923 | 1.003 | 0.949 |
| Near | 0.775 | 0.739 | 0.775 | 0.743 |
| Medium | 0.940 | 1.028 | 0.986 | 0.933 |
| Far (expanded planes) | 0.939 | 0.942 | 0.996 | 0.928 |
| Oblique | 2.061 | 2.106 | 2.079 | 2.072 |

All ten paired static image comparisons and five additional paired camera-path positions returned zero sampled mean RGB difference. Captures and logs: output/task019-ground-v9/. Timings are whole isolated viewport GPU time, not isolated shader time. Dry and near improved in both passes; other cases varied by order. No claim of universal speedup, continuous-motion temporal stability or campaign FPS. Full regression and runtime integration remain pending.
