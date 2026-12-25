shader_type spatial;
render_mode diffuse_burley;
uniform sampler2D field : repeat_disable,filter_linear;
uniform sampler2D stone : source_color,repeat_enable,filter_linear_mipmap_anisotropic;
varying vec3 wp;
void vertex(){wp=(MODEL_MATRIX*vec4(VERTEX,1)).xyz;}
void fragment(){
	vec2 uv=(wp.xz/0.5+vec2(12,18))/vec2(24,36);
	vec4 s=texture(field,uv);
	float head=s.b+s.r;
	float wet=s.g*(1.0-smoothstep(head+0.02,head+0.18,wp.y));
	// Sample adjacent fluid cells when the obstacle footprint is dry.
	for(int i=0;i<4;i++){
		vec2 dir=vec2(cos(float(i)*1.5707963),sin(float(i)*1.5707963));
		vec4 n=texture(field,uv+dir*vec2(1.5/24.0,1.5/36.0));
		wet=max(wet,n.g*(1.0-smoothstep(n.b+n.r+0.02,n.b+n.r+0.18,wp.y)));
	}
	vec3 p=wp*1.7;
	vec3 col=(texture(stone,p.xz).rgb+texture(stone,p.xy).rgb+texture(stone,p.yz).rgb)/3.0;
	ALBEDO=col*vec3(0.69,0.70,0.67)*mix(vec3(1),vec3(0.44,0.49,0.48),wet);
	ROUGHNESS=mix(0.92,0.40,wet);
	SPECULAR=mix(0.24,0.42,wet);
}
