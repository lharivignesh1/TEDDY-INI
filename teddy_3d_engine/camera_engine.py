"""Camera Framing & Three-Quarter Presentation Engine for Blender."""

CAMERA_HELPERS_PY = '''
def setup_framed_camera(location=(3.8, -5.2, 2.4), target=(0.0, 0.0, 1.0), lens=50.0):
    cdata = bpy.data.cameras.new("MainCamera")
    cdata.lens = lens
    cobj = bpy.data.objects.new("MainCamera", cdata)
    cobj.location = Vector(location)
    direction = Vector(target) - cobj.location
    cobj.rotation_euler = direction.to_track_quat("-Z", "Y").to_euler()
    bpy.context.scene.collection.objects.link(cobj)
    bpy.context.scene.camera = cobj
    return cobj
'''
