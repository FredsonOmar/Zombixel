shader_type canvas_item;
render_mode unshaded;
uniform samplerCube source_cube : filter_linear_mipmap;
vec3 face_dir(int face,vec2 p){
	if(face==0)return normalize(vec3(1.0,-p.y,-p.x));
	if(face==1)return normalize(vec3(-1.0,-p.y,p.x));
	if(face==2)return normalize(vec3(p.x,1.0,p.y));
	if(face==3)return normalize(vec3(p.x,-1.0,-p.y));
	if(face==4)return normalize(vec3(p.x,-p.y,1.0));
	return normalize(vec3(-p.x,-p.y,-1.0));
}
float radical(uint x){
	x=(x<<16u)|(x>>16u);
	x=((x&0x55555555u)<<1u)|((x&0xAAAAAAAAu)>>1u);
	x=((x&0x33333333u)<<2u)|((x&0xCCCCCCCCu)>>2u);
	x=((x&0x0F0F0F0Fu)<<4u)|((x&0xF0F0F0F0u)>>4u);
	x=((x&0x00FF00FFu)<<8u)|((x&0xFF00FF00u)>>8u);
	return float(x)*2.3283064365386963e-10;
}
void fragment(){
	vec2 pixel=floor(UV*vec2(384.0,127.0));
	int face=int(pixel.x)/64;
	float y=pixel.y;
	float size=64.0;
	int level=1;
	for(int i=1;i<7;i++){
		if(y<size)break;
		y-=size;size*=0.5;level++;
	}
	float x=mod(pixel.x,64.0);
	if(x>=size){COLOR=vec4(0.0);}
	else{
		vec3 n=face_dir(face,2.0*(vec2(x,y)+0.5)/size-1.0);
		vec3 up=abs(n.z)<0.999?vec3(0,0,1):vec3(1,0,0);
		vec3 tangent=normalize(cross(up,n));
		vec3 bitangent=cross(n,tangent);
		float rough=float(level)/7.0;
		float a=rough*rough;
		float a2=a*a;
		vec3 sum=vec3(0);
		float weight=0.0;
		for(uint i=0u;i<64u;i++){
			vec2 xi=vec2((float(i)+0.5)/64.0,radical(i));
			float phi=2.0*PI*xi.x;
			float ct=sqrt((1.0-xi.y)/(1.0+(a2-1.0)*xi.y));
			float st=sqrt(max(0.0,1.0-ct*ct));
			vec3 h=normalize(tangent*cos(phi)*st+bitangent*sin(phi)*st+n*ct);
			vec3 l=reflect(-n,h);
			float nl=max(dot(n,l),0.0);
			if(nl>0.0){
				float nh=max(dot(n,h),0.0);
				float denom=nh*nh*(a2-1.0)+1.0;
				float pdf=max(a2/(PI*denom*denom)*0.25,0.00001);
				float lod=max(0.0,0.5*log2((1.0/(64.0*pdf))/(4.0*PI/(6.0*128.0*128.0))));
				sum+=textureLod(source_cube,l,lod).rgb*nl;
				weight+=nl;
			}
		}
		COLOR=vec4(sum/max(weight,0.00001),1.0);
	}
}