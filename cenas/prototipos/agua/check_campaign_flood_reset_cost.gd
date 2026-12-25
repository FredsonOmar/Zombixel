extends SceneTree
func _initialize() -> void: call_deferred("run")
func median(samples: Array) -> float:
	samples.sort()
	return (float(samples[samples.size()/2-1])+float(samples[samples.size()/2]))*0.5
func run() -> void:
	var checks:=0
	var failures:=0
	for n in [32,4608,16384]:
		var delta:=PackedFloat64Array()
		var sediment:=PackedFloat64Array()
		var foam:=PackedFloat64Array()
		var flow:=PackedVector2Array()
		var power:=PackedFloat64Array()
		delta.resize(n)
		sediment.resize(n)
		foam.resize(n)
		flow.resize(n)
		power.resize(n)
		power.fill(-1.0)
		delta.fill(0.0)
		sediment.fill(0.0)
		foam.fill(0.0)
		flow.fill(Vector2.ZERO)
		for dirty in [false,true]:
			var samples: Array=[[],[]]
			var exact:=true
			for j in 256:
				for mode in ([0,1] if j%2==0 else [1,0]):
					if dirty:
						delta[0]=-0.0
						sediment[0]=0.25
						foam[0]=0.1
						flow[0]=Vector2(0.1,-0.2)
						power[0]=0.5
					var start:=Time.get_ticks_usec()
					if mode==0:
						delta.fill(0.0)
						sediment.fill(0.0)
						foam.fill(0.0)
						flow.fill(Vector2.ZERO)
						power.fill(-1.0)
					else:
						if delta.to_byte_array().count(0)!=n*8: delta.fill(0.0)
						if sediment.to_byte_array().count(0)!=n*8: sediment.fill(0.0)
						if foam.to_byte_array().count(0)!=n*8: foam.fill(0.0)
						var bytes:=flow.to_byte_array()
						if bytes.count(0)!=bytes.size(): flow.fill(Vector2.ZERO)
						if power.count(-1.0)!=n: power.fill(-1.0)
					samples[mode].append(float(Time.get_ticks_usec()-start)/1000.0)
					exact=exact and delta.to_byte_array().count(0)==n*8 and sediment.to_byte_array().count(0)==n*8 and foam.to_byte_array().count(0)==n*8 and flow.to_byte_array().count(0)==flow.to_byte_array().size() and power.count(-1.0)==n
			print("RESET COUNTS ",delta.to_byte_array().count(0),"/",n*8," ",sediment.to_byte_array().count(0)," ",foam.to_byte_array().count(0)," ",flow.to_byte_array().count(0),"/",flow.to_byte_array().size()," ",power.count(-1.0),"/",n)
			checks+=1
			if not exact: failures+=1
			print("BENCH ",n," dirty=",dirty," fill=",median(samples[0])," check_then_fill=",median(samples[1])," exact=",exact)
	print("V144 RESET RESULT checks=",checks," failures=",failures)
	quit(0 if failures==0 else 1)
