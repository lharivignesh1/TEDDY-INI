"""Shared Blender geometry helpers (bmesh, bevel, subdivision, solidify, cleanup) embedded into generated scripts."""

GEOMETRY_HELPERS_PY = '''
import math
import bmesh
import bpy
from mathutils import Vector

def clean_scene():
    for o in list(bpy.data.objects):
        bpy.data.objects.remove(o, do_unlink=True)
    for m in list(bpy.data.meshes):
        bpy.data.meshes.remove(m, do_unlink=True)
    for mat in list(bpy.data.materials):
        bpy.data.materials.remove(mat, do_unlink=True)

def link_obj(obj, col_name="Model"):
    if col_name not in bpy.data.collections:
        col = bpy.data.collections.new(col_name)
        bpy.context.scene.collection.children.link(col)
    else:
        col = bpy.data.collections[col_name]
    for c in list(obj.users_collection):
        c.objects.unlink(obj)
    col.objects.link(obj)
    bpy.context.view_layer.objects.active = obj
    return obj

def make_box(name, center, size, bevel_width=0.015, segments=2, mat=None, col_name="Model"):
    bm = bmesh.new()
    bmesh.ops.create_cube(bm, size=1.0)
    bmesh.ops.scale(bm, vec=Vector(size), verts=bm.verts)
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    mesh = bpy.data.meshes.new(name)
    bm.to_mesh(mesh)
    bm.free()
    obj = bpy.data.objects.new(name, mesh)
    obj.location = Vector(center)
    link_obj(obj, col_name)
    if bevel_width > 0:
        bev = obj.modifiers.new("Bevel", "BEVEL")
        bev.width = bevel_width
        bev.segments = segments
    if mat:
        obj.data.materials.append(mat)
    return obj

def make_cylinder(name, center, radius, depth, vertices=32, rotation=(0,0,0), bevel_width=0.005, mat=None, col_name="Model"):
    bm = bmesh.new()
    bmesh.ops.create_cone(bm, cap_ends=True, cap_tris=False, segments=vertices, radius1=radius, radius2=radius, depth=depth)
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    mesh = bpy.data.meshes.new(name)
    bm.to_mesh(mesh)
    bm.free()
    obj = bpy.data.objects.new(name, mesh)
    obj.location = Vector(center)
    obj.rotation_euler = rotation
    link_obj(obj, col_name)
    for p in obj.data.polygons:
        p.use_smooth = True
    if bevel_width > 0:
        bev = obj.modifiers.new("Bevel", "BEVEL")
        bev.width = bevel_width
        bev.segments = 2
    if mat:
        obj.data.materials.append(mat)
    return obj

def make_subsurf_sphere(name, center, scale_vec, rotation=(0,0,0), subdiv=2, mat=None, col_name="Model"):
    bm = bmesh.new()
    bmesh.ops.create_uvsphere(bm, u_segments=32, v_segments=20, radius=0.5)
    bmesh.ops.scale(bm, vec=Vector(scale_vec), verts=bm.verts)
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    mesh = bpy.data.meshes.new(name)
    bm.to_mesh(mesh)
    bm.free()
    obj = bpy.data.objects.new(name, mesh)
    obj.location = Vector(center)
    obj.rotation_euler = rotation
    link_obj(obj, col_name)
    for p in obj.data.polygons:
        p.use_smooth = True
    if subdiv > 0:
        sub = obj.modifiers.new("Subsurf", "SUBSURF")
        sub.levels = subdiv
        sub.render_levels = subdiv
    if mat:
        obj.data.materials.append(mat)
    return obj
'''
