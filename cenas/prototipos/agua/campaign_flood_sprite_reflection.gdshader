shader_type spatial;
render_mode unshaded, cull_disabled;
uniform sampler2D atlas : source_color, filter_nearest, repeat_disable;
uniform vec4 atlas_region=vec4(0.0,0.0,1.0,1.0);
uniform vec4 tint : source_color=vec4(1.0);
uniform bool flip_h=false;
uniform bool flip_v=false;
uniform float cutoff=0.5;
uniform float water_level=0.0;
varying float world_y;
void vertex(){
	world_y=(MODEL_MATRIX*vec4(VERTEX,1.0)).y;
}
void fragment(){
	if(world_y<water_level){discard;}
	vec2 uv=vec2(flip_h?1.0-UV.x:UV.x,flip_v?1.0-UV.y:UV.y);
	vec4 color=texture(atlas,atlas_region.xy+uv*atlas_region.zw)*tint;
	if(color.a<cutoff){discard;}
	ALBEDO=color.rgb;
}
