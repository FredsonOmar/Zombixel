extends RefCounted
## Visual shelter field, independent of hydraulic exposure and persistence.
## R/G: absolute lower/upper canopy height; B: coverage; A: impermeable roof.
static func build(grid: RefCounted) -> Image:
	var img:=Image.create_empty(grid.size.x,grid.size.y,false,Image.FORMAT_RGBAF)
	var window:=Rect2(grid.origin,Vector2(grid.size)*grid.DX)
	# Same four ellipsoids as streamed_environment._vegetation.
	var first: Vector2i=grid.layout.chunk_key(window.position-Vector2.ONE*2.0)
	var last: Vector2i=grid.layout.chunk_key(window.end+Vector2.ONE*2.0)
	for cz in range(first.y,last.y+1):
		for cx in range(first.x,last.x+1):
			for tree: Vector3 in grid.layout.vegetation_data(Vector2i(cx,cz)):
				if not window.grow(2.0).has_point(Vector2(tree.x,tree.z)): continue
				for cloud: Vector4 in [Vector4(-0.55,3.1,0,1),Vector4(0.45,3.25,0.15,1.05),Vector4(0,4,-0.05,0.9),Vector4(-0.2,2.8,-0.5,0.8)]:
					var p:=tree+Vector3(cloud.x,cloud.y,cloud.z)
					var radii:=Vector3(1.1,0.68,0.9)*cloud.w
					var uv: Vector2=(Vector2(p.x,p.z)-grid.origin)/grid.DX
					var bounds: Vector2=Vector2(radii.x,radii.z)/grid.DX
					for z in range(maxi(0,floori(uv.y-bounds.y)),mini(grid.size.y,ceili(uv.y+bounds.y))):
						for x in range(maxi(0,floori(uv.x-bounds.x)),mini(grid.size.x,ceili(uv.x+bounds.x))):
							var d: Vector2=(Vector2(x+0.5,z+0.5)-uv)/bounds
							var q:=d.length_squared()
							if q>=1.0: continue
							var h:=radii.y*sqrt(1.0-q)
							var coverage:=0.85*smoothstep(0.0,0.35,1.0-q)
							var old:=img.get_pixel(x,z)
							img.set_pixel(x,z,Color(minf(old.r,p.y-h) if old.b>0.0 else p.y-h,maxf(old.g,p.y+h) if old.b>0.0 else p.y+h,1.0-(1.0-old.b)*(1.0-coverage),0.0))
	for building: Dictionary in grid.layout.buildings:
		var center:=Vector2(building.position.x,building.position.z)
		var rect:=Rect2(center-building.size*0.5,building.size).intersection(window)
		if not rect.has_area(): continue
		var lo: Vector2=(rect.position-grid.origin)/grid.DX
		var hi: Vector2=(rect.end-grid.origin)/grid.DX
		var top: float=building.position.y+float(building.floors)*grid.layout.FLOOR_HEIGHT
		for z in range(maxi(0,floori(lo.y)),mini(grid.size.y,ceili(hi.y))):
			for x in range(maxi(0,floori(lo.x)),mini(grid.size.x,ceili(hi.x))):
				img.set_pixel(x,z,Color(top,top,1,1))
	return img
