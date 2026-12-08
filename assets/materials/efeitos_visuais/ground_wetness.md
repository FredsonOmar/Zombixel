# Ground wetness V3 (TASK-019)

Shader: res://assets/shaders/residential_ground.gdshader

Optional wet response, disabled by default (wetness = 0). The following are tested artistic starting points, not measured material constants:

| Surface | wet_porosity | wet_darkening | wet_roughness |
| --- | --- | --- | --- |
| Asphalt | 0.18 | 0.38 | 0.08 |
| Concrete | 0.48 | 0.42 | 0.18 |
| Soil / grass path | 0.90 | 0.50 | 0.36 |

Set these on each ShaderMaterial instance (duplicate if shared between surface types). wetness ranges from 0 to 1; wet_film_strength defaults to 0.85. The shader keeps the material opaque and dielectric. Roughness-derived retention is a visual proxy, not a measured heightmap. The wet response uses the existing normal and roughness maps, without additional texture fetches. Reflections depend on the environment; this is not a planar reflection or a hydrology simulation.

Validation: Godot 4.7.2, Forward+ Vulkan on RX 6600. Isolated fixture, 960x540, real asphalt_03, dirty_concrete and grass_path_2 textures. Six comparisons passed: dry V2/V3, damp response, wet response, reset, swapped porosity profiles and V2/V3 wet difference. Dry and reset difference was zero. Local captures and script: output/task019-ground-v3/. Full campaign regression and weather linkage are not validated by this fixture.
