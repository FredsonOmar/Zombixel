shader_type fog;

// World-anchored stratified aerosol layer, without screen-space noise or time animation.
uniform float layer_density : hint_range(0.0, 0.05) = 0.003;
uniform float scale_height : hint_range(0.5, 20.0) = 4.0;
uniform vec4 scatter_color : source_color = vec4(0.98, 0.96, 0.91, 1.0);

// The building envelope shelters the occupied interior from exterior ground haze.
uniform vec3 sheltered_min = vec3(0.0);
uniform vec3 sheltered_max = vec3(0.0);
uniform float sheltered_reduction : hint_range(0.0, 1.0) = 0.0;

void fog() {
	float altitude = max(WORLD_POSITION.y, 0.0);
	float vertical = exp(-altitude / max(scale_height, 0.5));
	vec3 edge = min(WORLD_POSITION-sheltered_min,sheltered_max-WORLD_POSITION);
	float inside = smoothstep(0.0,0.65,min(edge.x,edge.z)) * smoothstep(0.0,0.4,edge.y);
	DENSITY = layer_density * vertical * (1.0-sheltered_reduction*inside);
	ALBEDO = scatter_color.rgb;
}
