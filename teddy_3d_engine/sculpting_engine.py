"""Sculpting & Voxel Remesh Engine helpers for Blender."""

SCULPT_HELPERS_PY = '''
def refine_organic_surface(obj, voxel_size=0.0, smooth_iterations=2):
    if obj.type != "MESH":
        return
    if voxel_size > 0:
        remesh = obj.modifiers.new("VoxelRemesh", "REMESH")
        remesh.mode = "VOXEL"
        remesh.voxel_size = voxel_size
    if smooth_iterations > 0:
        sm = obj.modifiers.new("Smooth", "SMOOTH")
        sm.iterations = smooth_iterations
'''
