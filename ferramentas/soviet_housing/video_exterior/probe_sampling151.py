"""Read-only projection of actual151 vertices in the original inspection camera."""
from pathlib import Path
import hashlib,json,runpy
import numpy as np
ROOT=Path(__file__).resolve().parents[3];OUT=ROOT/'output/soviet-housing-video-exterior/review-65/environment151/diagnosis/sampling-probe';T=Path(__file__).parent;sha=lambda p:hashlib.sha256(Path(p).read_bytes()).hexdigest()


def main():
    import bpy
    from mathutils import Vector
    from bpy_extras.object_utils import world_to_camera_view
    c=json.loads((OUT/'claim.json').read_text());assert c['owner']=='soviet-housing-conversation-video-exterior'
    for p,v in c['inputs'].items():assert sha(p)==v,p
    assert sha('C:/Projects/regression-automation/state/STOP')==c['STOP_sha256'];assert not (OUT/'native-projection.json').exists();assert not (OUT/'projected-grid.npz').exists()
    bpy.ops.object.select_all(action='SELECT');bpy.ops.object.delete(use_global=False);bpy.ops.import_scene.gltf(filepath=c['model']);obj=next(o for o in bpy.context.scene.objects if o.type=='MESH');actual=np.array([tuple(obj.matrix_world@v.co) for v in obj.data.vertices],dtype='<f4')
    with np.load(c['fields'],allow_pickle=False) as f:grid=f['candidate'].copy()
    native=np.stack((grid[:,:,0],-grid[:,:,2],grid[:,:,1]),axis=2).astype('<f4');sort=lambda a:a[np.lexsort((a[:,2],a[:,1],a[:,0]))];assert np.array_equal(sort(np.unique(actual,axis=0)),sort(np.unique(native.reshape(-1,3),axis=0)));assert len(obj.data.polygons)==204800
    capture=json.loads(Path(c['capture']).read_text());s=capture['scene'];scene=bpy.context.scene;scene.render.resolution_x=s['resolution'][0];scene.render.resolution_y=s['resolution'][1];scene.render.resolution_percentage=100;camdata=bpy.data.cameras.new('sampling151_camera');camera=bpy.data.objects.new('sampling151_camera',camdata);scene.collection.objects.link(camera);camera.location=Vector(s['camera_position']);camera.rotation_euler=Vector(s['camera_rotation']);camdata.lens=s['lens'];scene.camera=camera;bpy.context.view_layer.update();assert list(camera.location)==s['camera_position'];assert list(camera.rotation_euler)==s['camera_rotation'];w,h=s['resolution']
    projection=np.array(camera.calc_matrix_camera(bpy.context.evaluated_depsgraph_get(),x=w,y=h,scale_x=1,scale_y=1),float)@np.array(camera.matrix_world.inverted(),float)
    def project(points):
        v=np.concatenate((points.reshape(-1,3).astype(float),np.ones((points.size//3,1))),axis=1);clip=v@projection.T;ndc=clip[:,:3]/clip[:,3,None];return np.column_stack(((ndc[:,0]+1)*w/2,(1-ndc[:,1])*h/2)).reshape(points.shape[:-1]+(2,))
    pixels=project(native);errors=[]
    for iy,ix in [(0,0),(320,320),(160,160),(100,200),(200,100)]:
        q=world_to_camera_view(scene,camera,Vector(native[iy,ix]));expected=np.array([q.x*w,(1-q.y)*h]);errors.append(float(abs(expected-pixels[iy,ix]).max()))
    assert max(errors)<.002;du=np.linalg.norm(np.diff(pixels,axis=1),axis=2);dv=np.linalg.norm(np.diff(pixels,axis=0),axis=2);rows=json.loads(Path(c['records']).read_text());diameters=[];cells=[];x0,x1=grid[0,0,0],grid[0,-1,0];y0,y1=grid[0,0,1],grid[-1,0,1]
    for row in rows:
        x,y=row['center']
        if not (x0<x<x1 and y0<y<y1):continue
        rx,ry=row['radii'];angle=row['angle'];ix=int(np.clip(round((x-x0)/(x1-x0)*320),0,320));iy=int(np.clip(round((y-y0)/(y1-y0)*320),0,320));z=float(grid[iy,ix,2]);co,si=np.cos(angle),np.sin(angle);points=np.array([[x-rx*co,-z,y-rx*si],[x+rx*co,-z,y+rx*si],[x+ry*si,-z,y-ry*co],[x-ry*si,-z,y+ry*co]],float);screen=project(points);diameters.append([float(np.linalg.norm(screen[1]-screen[0])),float(np.linalg.norm(screen[3]-screen[2]))]);cells.append(2*min(rx,ry)/.000375)
    diameters=np.array(diameters);q=lambda a:np.quantile(a,[0,.1,.5,.9,1]).astype(float).tolist();np.savez_compressed(OUT/'projected-grid.npz',pixels=pixels,nominal_diameters_pixels=diameters,short_diameters_cells=np.array(cells))
    report={'model':c['model'],'model_sha256':sha(c['model']),'adapter_sha256':sha(__file__),'camera_capture':c['capture'],'camera_capture_sha256':sha(c['capture']),'native_unique_positions_exact':True,'actual_imported_triangles':len(obj.data.polygons),'grid_dimensions':list(grid.shape[:2]),'grid_step_artistic':.000375,'projection_witness_max_pixel_error':max(errors),'resolution':[w,h],'cell_horizontal_pixel_lengths_quantiles':q(du),'cell_vertical_pixel_lengths_quantiles':q(dv),'nominal_grain_records_with_center_in_tile':len(diameters),'nominal_short_diameter_pixels_quantiles':q(diameters.min(axis=1)),'nominal_short_diameter_cells_quantiles':q(np.array(cells)),'nominal_short_diameter_under_two_cells_fraction':float((np.array(cells)<2).mean()),'quantile_order':[0,.1,.5,.9,1],'projected_grid_sha256':sha(OUT/'projected-grid.npz'),'model_material_camera_light_modified_on_disk':False,'new_render_generated':False,'limitation':'Nominal endpoints projected at nearest grid depth, not visible grain silhouettes, occlusion coverage, physical scale or proof that resolution alone causes appearance mismatch.'}
    with (OUT/'native-projection.json').open('x',encoding='utf-8') as f:json.dump(report,f,indent=2)
    for p,v in c['inputs'].items():assert sha(p)==v,p
    print('SAMPLING151_NATIVE_PROJECTION_VERIFIED',json.dumps(report),flush=True)


if __name__=='__main__':main()
