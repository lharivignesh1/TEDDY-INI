"""Specialised Character & Plush Teddy Bear Modelling Builder for Blender."""

CHARACTER_TEDDY_PY = '''
def apply_plush_fur(obj, length=0.032, count=900):
    ps_mod = obj.modifiers.new(name="PlushFur", type="PARTICLE_SYSTEM")
    ps = ps_mod.particle_system
    ps.settings.type = "HAIR"
    ps.settings.hair_length = length
    ps.settings.count = count
    ps.settings.child_type = "INTERPOLATED"
    ps.settings.rendered_child_count = 10
    ps.settings.roughness_1 = 0.16
    ps.settings.material = 1
    bpy.context.scene.render.hair_type = "STRIP"

def build_plush_teddy_bear():
    caramel = make_pbr_material("CaramelPlush", "#B56527", roughness=0.84, sheen=0.75, bump_scale=28.0, bump_strength=0.14)
    cream = make_pbr_material("CreamPlush", "#F2DEC0", roughness=0.78, sheen=0.65, bump_scale=24.0, bump_strength=0.08)
    dark_brown = make_pbr_material("DarkBrown", "#4A2511", roughness=0.45)
    gloss_black = make_pbr_material("GlossyBlackEye", "#0B0B0B", roughness=0.06)
    satin_bow = make_pbr_material("SatinBrownBow", "#7A3E1D", roughness=0.26, sheen=0.4)

    # Seated Torso & Head
    torso = make_subsurf_sphere("Torso", (0.0, 0.05, 0.72), (0.95, 0.85, 1.05), mat=caramel)
    head = make_subsurf_sphere("Head", (0.0, 0.02, 1.48), (0.92, 0.86, 0.86), mat=caramel)

    # Ears + Cream Inner Ears
    ear_l = make_subsurf_sphere("LeftEar", (-0.36, 0.02, 1.84), (0.32, 0.15, 0.32), mat=caramel)
    ear_r = make_subsurf_sphere("RightEar", (0.36, 0.02, 1.84), (0.32, 0.15, 0.32), mat=caramel)
    make_subsurf_sphere("LeftInnerEar", (-0.36, -0.05, 1.84), (0.18, 0.07, 0.18), mat=cream)
    make_subsurf_sphere("RightInnerEar", (0.36, -0.05, 1.84), (0.18, 0.07, 0.18), mat=cream)

    # Cream Muzzle, Dark Nose, Glossy Eyes, Smile Curve
    make_subsurf_sphere("Muzzle", (0.0, -0.39, 1.40), (0.40, 0.24, 0.28), mat=cream)
    make_subsurf_sphere("Nose", (0.0, -0.51, 1.46), (0.12, 0.09, 0.08), mat=dark_brown)
    make_subsurf_sphere("LeftEye", (-0.16, -0.36, 1.56), (0.09, 0.09, 0.09), mat=gloss_black)
    make_subsurf_sphere("RightEye", (0.16, -0.36, 1.56), (0.09, 0.09, 0.09), mat=gloss_black)

    # Smile curve using Bezier
    cdata = bpy.data.curves.new("SmileCurve", type="CURVE")
    cdata.dimensions = "3D"
    cdata.bevel_depth = 0.010
    spline = cdata.splines.new("BEZIER")
    spline.bezier_points.add(2)
    for i, pt in enumerate([(-0.09, -0.49, 1.38), (0.0, -0.51, 1.34), (0.09, -0.49, 1.38)]):
        bp = spline.bezier_points[i]
        bp.co = pt
        bp.handle_left_type = "AUTO"
        bp.handle_right_type = "AUTO"
    smile = bpy.data.objects.new("Smile", cdata)
    link_obj(smile)
    smile.data.materials.append(dark_brown)

    # Seated Arms & Legs + Cream Paw Pads
    arm_l = make_subsurf_sphere("LeftArm", (-0.48, -0.06, 0.88), (0.28, 0.28, 0.65), rotation=(0.25, 0.42, 0.0), mat=caramel)
    arm_r = make_subsurf_sphere("RightArm", (0.48, -0.06, 0.88), (0.28, 0.28, 0.65), rotation=(0.25, -0.42, 0.0), mat=caramel)
    leg_l = make_subsurf_sphere("LeftLeg", (-0.30, -0.32, 0.34), (0.36, 0.36, 0.68), rotation=(1.25, 0.0, 0.24), mat=caramel)
    leg_r = make_subsurf_sphere("RightLeg", (0.30, -0.32, 0.34), (0.36, 0.36, 0.68), rotation=(1.25, 0.0, -0.24), mat=caramel)

    make_subsurf_sphere("LeftPawPad", (-0.37, -0.63, 0.32), (0.23, 0.06, 0.26), rotation=(1.25, 0.0, 0.24), mat=cream)
    make_subsurf_sphere("RightPawPad", (0.37, -0.63, 0.32), (0.23, 0.06, 0.26), rotation=(1.25, 0.0, -0.24), mat=cream)

    # Satin Bow
    make_subsurf_sphere("Bow_Knot", (0.0, -0.39, 1.12), (0.10, 0.08, 0.09), mat=satin_bow)
    make_subsurf_sphere("Bow_LoopL", (-0.12, -0.39, 1.13), (0.16, 0.07, 0.12), rotation=(0, 0.2, 0), mat=satin_bow)
    make_subsurf_sphere("Bow_LoopR", (0.12, -0.39, 1.13), (0.16, 0.07, 0.12), rotation=(0, -0.2, 0), mat=satin_bow)

    # Apply fur to body parts only (facial protection: eyes/nose/muzzle/bow uncovered)
    for fur_obj in (torso, head, ear_l, ear_r, arm_l, arm_r, leg_l, leg_r):
        apply_plush_fur(fur_obj, length=0.032, count=900)
'''
