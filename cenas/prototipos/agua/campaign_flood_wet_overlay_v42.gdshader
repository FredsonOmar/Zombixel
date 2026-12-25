shader_type spatial;
render_mode unshaded, blend_mix, depth_draw_never, shadows_disabled;
uniform sampler2D state_field : filter_linear, repeat_disable;
uniform vec2 field_origin;
uniform vec2 field_extent;
uniform sampler2D exposure_field : filter_nearest, repeat_disable;
uniform bool natural_weather=false;
uniform bool shore_detail=true;
uniform sampler2D tracer_field : filter_linear, repeat_disable;
uniform bool tracer_enabled=false;
uniform int shore_debug=0;
uniform bool soil_enabled=false;
uniform sampler2D soil_field : filter_linear, repeat_disable;
varying vec2 field_uv;
varying float up_facing;
void vertex() {
	vec3 world = (MODEL_MATRIX * vec4(VERTEX, 1.0)).xyz;
	field_uv = (world.xz - field_origin) / field_extent;
	up_facing = normalize(MODEL_NORMAL_MATRIX * NORMAL).y;
	VERTEX += NORMAL * 0.001;
}
float hash21(vec2 p){vec3 q=fract(vec3(p.xyx)*0.1031);q+=dot(q,q.yzx+33.33);return fract((q.x+q.y)*q.z);}
float noise2(vec2 p){vec2 i=floor(p),f=fract(p);f=f*f*(3.0-2.0*f);return mix(mix(hash21(i),hash21(i+vec2(1,0)),f.x),mix(hash21(i+vec2(0,1)),hash21(i+vec2(1,1)),f.x),f.y);}
void fragment() {
	if (up_facing < 0.5 || any(lessThan(field_uv, vec2(0.0))) || any(greaterThan(field_uv, vec2(1.0)))) { discard; }
	vec4 state = texture(state_field, field_uv);
	float wet = state.g * (1.0 - smoothstep(0.25, 0.75, state.a));
	if(shore_detail){
		vec2 p=field_origin+field_uv*field_extent;
		float pattern=noise2(p*4.0)*0.65+noise2(p*16.0)*0.35;
		// Feather wet fringe into adjacent soil, without creating new hydraulic water.
		vec2 e=vec2(0.5)/field_extent;
		float fringe=max(max(texture(state_field,field_uv+vec2(e.x,0)).g,texture(state_field,field_uv-vec2(e.x,0)).g),max(texture(state_field,field_uv+vec2(0,e.y)).g,texture(state_field,field_uv-vec2(0,e.y)).g));
		wet=max(wet,fringe*0.24*pattern)*(1.0-smoothstep(0.15,0.65,state.a));
		wet*=mix(0.60,1.0,smoothstep(0.12,0.78,pattern+wet*0.4));
	}
	if (wet < 0.015 && (!tracer_enabled || texture(tracer_field,field_uv).b<0.002)) { discard; }
	ALBEDO = vec3(0.035, 0.029, 0.021);
	// Visual fade only: the hydraulic boundary remains closed and conservative.
	vec2 margin = min(field_uv, vec2(1.0)-field_uv)*field_extent;
	float edge = smoothstep(0.0,2.0,min(margin.x,margin.y));
	// Pavement darkens more than soil under rain; the actual water film carries specular.
	float pavement=texture(exposure_field,field_uv).g;
	float darkening=natural_weather?mix(0.30,0.42,pavement):0.30;
	float saturation=soil_enabled?texture(soil_field,field_uv).r*(1.0-pavement):0.0;
	float mud=smoothstep(0.25,0.9,saturation);
	ALBEDO=mix(ALBEDO,vec3(0.075,0.043,0.025),mud);
	float deposit=tracer_enabled?texture(tracer_field,field_uv).b:0.0;
	// Residual sediment tint on exposed ground, not a second opaque water sheet.
	float residue=shore_detail?smoothstep(0.002,0.12,deposit)*(1.0-smoothstep(0.005,0.035,state.r))*(1.0-smoothstep(0.15,0.65,state.a)):0.0;
	ALBEDO=mix(ALBEDO,vec3(0.12,0.077,0.039),residue*0.65);
	ALPHA=max(max(darkening*wet,0.52*mud),residue*0.26)*edge;
	if(shore_debug==1){
		if(residue*edge<0.05){discard;}
		ALBEDO=vec3(1.0,0.0,1.0);
		ALPHA=1.0;
	}
}
