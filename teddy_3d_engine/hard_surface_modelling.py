"""Specialised Architectural & Hard-Surface Modelling Builders for Blender."""

ARCHITECTURAL_HOUSE_PY = '''
def build_modern_two_storey_house():
    plaster = make_pbr_material("CreamPlaster", "#F2E6D2", roughness=0.78, bump_scale=35.0, bump_strength=0.06)
    brown_cladding = make_pbr_material("BrownCladding", "#7A4B3A", roughness=0.68, bump_scale=20.0, bump_strength=0.05)
    wood = make_pbr_material("DarkWood", "#5A3318", roughness=0.42)
    add_wood_grain_to_material(wood, "#6E3F20", "#4A2711")
    glass = make_pbr_material("WindowGlass", "#7FA3B8", roughness=0.06, metallic=0.1, transmission=0.75, ior=1.52)
    metal = make_pbr_material("DarkMetal", "#3B4248", roughness=0.35, metallic=0.85)
    concrete = make_pbr_material("ConcreteGray", "#8E9296", roughness=0.85, bump_scale=30.0, bump_strength=0.08)
    warm_light = make_pbr_material("CeilingWarmGlow", "#FFE8B8", roughness=0.2, emission=4.5)

    # 1. Foundation Plinth & Front Steps
    make_box("FoundationPlinth", (0.0, 0.0, 0.12), (8.8, 6.4, 0.24), bevel_width=0.015, mat=concrete)
    for idx in range(3):
        make_box(f"FrontStep_{idx+1}", (0.3, -3.35 - idx * 0.28, 0.06 + (2 - idx) * 0.08), (2.2, 0.30, 0.08), bevel_width=0.01, mat=concrete)

    # 2. Ground Floor Main Volume & Recessed Porch
    make_box("GroundFloor_Body", (-1.1, 0.25, 1.64), (5.8, 5.2, 2.8), bevel_width=0.015, mat=plaster)
    make_box("GroundPorch_Floor", (-1.1, -2.7, 0.30), (5.8, 0.9, 0.12), bevel_width=0.01, mat=concrete)

    # 3. Upper Floor Volume (with recessed balcony on front -Y)
    make_box("UpperFloor_BackVolume", (-1.1, 0.95, 4.44), (5.8, 3.8, 2.8), bevel_width=0.015, mat=plaster)
    make_box("Balcony_FloorSlab", (-1.1, -1.65, 3.04), (5.8, 1.5, 0.24), bevel_width=0.015, mat=plaster)

    # 4. Brown Architectural Frame Around Upper Balcony & Roof Parapet
    make_box("Balcony_FrameTop", (-1.1, -2.35, 5.72), (5.9, 0.45, 0.36), bevel_width=0.02, mat=brown_cladding)
    make_box("Balcony_FrameBottom", (-1.1, -2.35, 3.04), (5.9, 0.45, 0.32), bevel_width=0.02, mat=brown_cladding)
    make_box("Balcony_FrameLeft", (-3.92, -2.35, 4.38), (0.32, 0.45, 2.95), bevel_width=0.02, mat=brown_cladding)
    make_box("Balcony_RoofOverhang", (-1.1, -1.65, 5.72), (5.8, 1.5, 0.26), bevel_width=0.015, mat=brown_cladding)
    make_box("Roof_ParapetBack", (-1.1, 2.75, 6.08), (5.8, 0.22, 0.55), bevel_width=0.01, mat=plaster)
    make_box("Roof_ParapetLeft", (-3.90, 0.50, 6.08), (0.22, 4.6, 0.55), bevel_width=0.01, mat=plaster)

    # 5. Right Brown Cladding Tower + Horizontal Grooves + Tall Window
    make_box("RightTower_Volume", (2.85, 0.15, 3.30), (2.2, 5.4, 6.12), bevel_width=0.02, mat=brown_cladding)
    for z in [0.9, 1.5, 2.1, 2.7, 3.3, 3.9, 4.5, 5.1, 5.7]:
        make_box(f"TowerGroove_{z:.1f}", (2.85, -2.56, z), (2.18, 0.04, 0.03), bevel_width=0.0, mat=plaster)
    make_box("TowerWindow_Frame", (2.85, -2.56, 3.65), (1.15, 0.18, 2.45), bevel_width=0.015, mat=plaster)
    make_box("TowerWindow_Wood", (2.85, -2.54, 3.65), (0.95, 0.14, 2.25), bevel_width=0.01, mat=wood)
    make_box("TowerWindow_Glass", (2.85, -2.53, 3.65), (0.82, 0.04, 2.10), bevel_width=0.0, mat=glass)

    # 6. Ground Floor Window & Main Door + Porch Light
    make_box("GroundWindow_Frame", (-2.25, -2.36, 1.55), (1.95, 0.14, 1.45), bevel_width=0.01, mat=wood)
    make_box("GroundWindow_Glass", (-2.25, -2.34, 1.55), (1.80, 0.04, 1.30), bevel_width=0.0, mat=glass)
    for mx in (-2.55, -1.95):
        make_box(f"GroundWindow_Mullion_{mx}", (mx, -2.38, 1.55), (0.05, 0.08, 1.32), bevel_width=0.005, mat=wood)
    make_box("GroundDoor_Frame", (0.25, -2.36, 1.38), (1.15, 0.14, 2.22), bevel_width=0.01, mat=wood)
    make_box("GroundDoor_Panel", (0.25, -2.34, 1.38), (1.00, 0.08, 2.10), bevel_width=0.01, mat=wood)
    make_cylinder("Porch_CeilingLight", (0.25, -2.65, 2.86), 0.14, 0.06, mat=warm_light)

    # 7. Upper Balcony Window, Door, & Metal Railings (Balcony + Roof)
    make_box("UpperWindow_Frame", (-2.10, -0.96, 4.30), (1.95, 0.14, 1.55), bevel_width=0.01, mat=wood)
    make_box("UpperWindow_Glass", (-2.10, -0.94, 4.30), (1.80, 0.04, 1.40), bevel_width=0.0, mat=glass)
    make_box("UpperDoor_Frame", (0.25, -0.96, 4.22), (1.05, 0.14, 2.15), bevel_width=0.01, mat=wood)
    make_cylinder("Balcony_CeilingLight", (-1.1, -1.65, 5.56), 0.14, 0.06, mat=warm_light)

    # Balcony Metal Railing
    for rz in (3.35, 3.58, 3.81, 4.02):
        make_cylinder(f"BalconyRail_Bar_{rz:.2f}", (-1.1, -2.36, rz), 0.022, 5.4, rotation=(0, math.radians(90), 0), mat=metal)
    for rx in (-3.75, -2.4, -1.1, 0.2, 1.55):
        make_cylinder(f"BalconyRail_Post_{rx:.2f}", (rx, -2.36, 3.60), 0.028, 0.90, mat=metal)

    # Roof Metal Railing
    for rz in (6.05, 6.26, 6.47):
        make_cylinder(f"RoofRail_Bar_{rz:.2f}", (-1.1, -2.15, rz), 0.022, 5.4, rotation=(0, math.radians(90), 0), mat=metal)
    for rx in (-3.75, -2.4, -1.1, 0.2, 1.55):
        make_cylinder(f"RoofRail_Post_{rx:.2f}", (rx, -2.15, 6.20), 0.028, 0.65, mat=metal)

    # Side Windows + Overhangs (Left -X wall)
    for z in (1.55, 4.35):
        for y in (-0.9, 1.1):
            make_box(f"SideWin_{z}_{y}", (-4.01, y, z), (0.10, 0.85, 1.15), bevel_width=0.01, mat=wood)
            make_box(f"SideOverhang_{z}_{y}", (-4.18, y, z + 0.65), (0.38, 1.05, 0.10), bevel_width=0.01, mat=brown_cladding)
'''

WOODEN_CHAIR_PY = '''
def build_wooden_chair():
    wood = make_pbr_material("OakWood", "#8B5A2B", roughness=0.48)
    add_wood_grain_to_material(wood, "#9C6635", "#6B421E")

    # Contoured Seat
    make_box("Chair_Seat", (0.0, 0.0, 0.46), (0.48, 0.46, 0.045), bevel_width=0.015, segments=3, mat=wood)

    # 4 Tapered Legs
    for name, lx, ly in [("Leg_FL", -0.19, -0.18), ("Leg_FR", 0.19, -0.18), ("Leg_BL", -0.19, 0.18), ("Leg_BR", 0.19, 0.18)]:
        make_cylinder(name, (lx, ly, 0.22), 0.024, 0.44, bevel_width=0.004, mat=wood)

    # Side & Cross Stretchers
    make_cylinder("Stretcher_Left", (-0.19, 0.0, 0.16), 0.014, 0.36, rotation=(math.radians(90), 0, 0), mat=wood)
    make_cylinder("Stretcher_Right", (0.19, 0.0, 0.16), 0.014, 0.36, rotation=(math.radians(90), 0, 0), mat=wood)
    make_cylinder("Stretcher_Cross", (0.0, 0.0, 0.16), 0.014, 0.38, rotation=(0, math.radians(90), 0), mat=wood)

    # Backrest Posts & Slats
    make_cylinder("BackPost_Left", (-0.19, 0.19, 0.72), 0.022, 0.50, rotation=(math.radians(-6), 0, 0), mat=wood)
    make_cylinder("BackPost_Right", (0.19, 0.19, 0.72), 0.022, 0.50, rotation=(math.radians(-6), 0, 0), mat=wood)
    make_box("Backrest_TopRail", (0.0, 0.215, 0.94), (0.42, 0.032, 0.09), bevel_width=0.012, segments=3, mat=wood)
    for sx in (-0.09, 0.0, 0.09):
        make_box(f"Backrest_Slat_{sx:.2f}", (sx, 0.20, 0.70), (0.045, 0.018, 0.40), bevel_width=0.006, mat=wood)
'''

CERAMIC_MUG_PY = '''
def build_ceramic_mug():
    ceramic = make_pbr_material("CeramicGlaze", "#E8DFD5", roughness=0.14, sheen=0.1)
    coffee = make_pbr_material("DarkCoffee", "#2B1810", roughness=0.05)

    # Revolved hollow cup using bmesh + Solidify + Subdivision
    bm = bmesh.new()
    bmesh.ops.create_cone(bm, cap_ends=True, cap_tris=False, segments=48, radius1=0.042, radius2=0.045, depth=0.105)
    # Delete top cap face to hollow the mug
    top_faces = [f for f in bm.faces if f.normal.z > 0.9]
    bmesh.ops.delete(bm, geom=top_faces, context='FACES')
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    mesh = bpy.data.meshes.new("Mug_Body")
    bm.to_mesh(mesh)
    bm.free()
    mug = bpy.data.objects.new("Mug_Body", mesh)
    mug.location = (0.0, 0.0, 0.055)
    link_obj(mug)
    for p in mug.data.polygons:
        p.use_smooth = True
    sol = mug.modifiers.new("Solidify", "SOLIDIFY")
    sol.thickness = 0.0045
    sol.offset = -1.0
    sub = mug.modifiers.new("Subsurf", "SUBSURF")
    sub.levels = 2
    sub.render_levels = 2
    mug.data.materials.append(ceramic)

    # Curved Handle using Bezier Curve with bevel depth
    cdata = bpy.data.curves.new("Mug_Handle_Curve", type="CURVE")
    cdata.dimensions = "3D"
    cdata.bevel_depth = 0.0065
    cdata.bevel_resolution = 6
    spline = cdata.splines.new("BEZIER")
    spline.bezier_points.add(2)
    pts = [(0.043, 0.0, 0.088), (0.078, 0.0, 0.055), (0.041, 0.0, 0.024)]
    for i, pt in enumerate(pts):
        bp = spline.bezier_points[i]
        bp.co = pt
        bp.handle_left_type = "AUTO"
        bp.handle_right_type = "AUTO"
    handle = bpy.data.objects.new("Mug_Handle", cdata)
    link_obj(handle)
    handle.data.materials.append(ceramic)

    # Coffee Liquid Surface
    make_cylinder("Coffee_Surface", (0.0, 0.0, 0.088), 0.039, 0.004, vertices=48, bevel_width=0.0, mat=coffee)
'''
