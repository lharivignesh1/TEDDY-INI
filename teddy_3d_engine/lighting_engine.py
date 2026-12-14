"""3-Point Studio Lighting & World Environment Engine for Blender."""

LIGHTING_HELPERS_PY = '''
def setup_studio_lighting(target=(0.0, 0.0, 0.8), scale=1.0):
    lights = [
        ("KeyLight", "AREA", (4.2 * scale, -4.5 * scale, 4.8 * scale), 420.0 * scale, "#FFF6E8"),
        ("FillLight", "AREA", (-4.0 * scale, -3.2 * scale, 2.8 * scale), 180.0 * scale, "#DCEBFF"),
        ("RimLight", "SPOT", (0.5 * scale, 4.5 * scale, 4.2 * scale), 300.0 * scale, "#FFFFFF"),
    ]
    for name, ltype, loc, energy, col in lights:
        ldata = bpy.data.lights.new(name=name, type=ltype)
        ldata.energy = energy
        ldata.color = hex_rgba(col)[:3]
        if ltype == "AREA":
            ldata.size = 2.5 * scale
        lobj = bpy.data.objects.new(name=name, object_data=ldata)
        lobj.location = Vector(loc)
        direction = Vector(target) - lobj.location
        lobj.rotation_euler = direction.to_track_quat("-Z", "Y").to_euler()
        bpy.context.scene.collection.objects.link(lobj)

    if bpy.context.scene.world is None:
        bpy.context.scene.world = bpy.data.worlds.new("TeddyWorld")
    world = bpy.context.scene.world
    world.use_nodes = True
    bg = world.node_tree.nodes.get("Background")
    if bg:
        bg.inputs["Color"].default_value = (0.14, 0.15, 0.17, 1.0)
        bg.inputs["Strength"].default_value = 0.7
'''
