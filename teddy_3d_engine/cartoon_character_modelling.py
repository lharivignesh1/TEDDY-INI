"""Adaptive Two-Stage Cartoon Character Modelling Engine driven by ModellingPlanSpec."""

from __future__ import annotations

import json
from typing import Any

from teddy_3d_engine.modelling_planner import ModellingPlanSpec
from teddy_3d_engine.reference_analyser import CharacterSpecification


def build_adaptive_character_py(plan: ModellingPlanSpec) -> str:
    plan_json = json.dumps(json.dumps(plan.model_dump()))
    return f'''
MPLAN = json.loads({plan_json})

def _curve_tube(name, points, bevel_depth=0.015, mat=None, bevel_res=5, radii=None):
    cdata = bpy.data.curves.new(name + "_Curve", type="CURVE")
    cdata.dimensions = "3D"
    cdata.bevel_depth = bevel_depth
    cdata.bevel_resolution = bevel_res
    cdata.use_fill_caps = True
    spline = cdata.splines.new("BEZIER")
    spline.bezier_points.add(len(points) - 1)
    for i, pt in enumerate(points):
        bp = spline.bezier_points[i]
        bp.co = pt
        bp.handle_left_type = "AUTO"
        bp.handle_right_type = "AUTO"
        if radii and i < len(radii):
            bp.radius = radii[i]
    obj = bpy.data.objects.new(name, cdata)
    link_obj(obj)
    if mat:
        obj.data.materials.append(mat)
    return obj

def build_adaptive_character(stage_a_only=False, scale_override=None):
    rc = MPLAN.get("region_colors", {{}})
    traits = MPLAN.get("style_traits", {{}})
    ratio = float(MPLAN.get("head_to_body_ratio", 0.42))
    is_chibi = ratio >= 0.39 or traits.get("cheek_fullness") == "chubby"

    skin_col = rc.get("skin", "#E8BDA2")
    hair_col = rc.get("hair", "#151515")
    upper_col = rc.get("upper", "#C82824")
    lower_col = rc.get("lower", "#F2C40F")
    shoe_col = rc.get("shoe", "#F09A1A")

    skin_mat = make_pbr_material("Skin", skin_col, roughness=0.52, sheen=0.08, bump_scale=40.0, bump_strength=0.015)
    hair_mat = make_pbr_material("Hair", hair_col, roughness=0.68, sheen=0.12)
    black_eye_mat = make_pbr_material("EyeBlack", "#080808", roughness=0.06)
    white_mat = make_pbr_material("PureWhite", "#F8F8F8", roughness=0.10)
    mouth_mat = make_pbr_material("MouthInterior", "#6B1B1B", roughness=0.55)
    tongue_mat = make_pbr_material("MouthTongue", "#DF6B6B", roughness=0.40)
    upper_mat = make_pbr_material("UpperClothing", upper_col, roughness=0.78, sheen=0.15, bump_scale=50.0, bump_strength=0.05)
    lower_mat = make_pbr_material("LowerClothing", lower_col, roughness=0.76, sheen=0.12, bump_scale=55.0, bump_strength=0.04)
    shoe_mat = make_pbr_material("Footwear", shoe_col, roughness=0.36, bump_scale=30.0, bump_strength=0.03)
    shoe_sole_mat = make_pbr_material("FootwearSole", "#D67A10", roughness=0.55)
    sock_mat = make_pbr_material("Socks", "#F5F5F5", roughness=0.80, bump_scale=60.0, bump_strength=0.04)

    # STAGE A: SHAPE ACCURACY (Head-to-body ratio, chubby cheeks, torso, limbs)
    if is_chibi:
        head_z, head_scale = 1.04, (0.50, 0.44, 0.44)
        torso_z, torso_scale = 0.62, (0.35, 0.24, 0.39)
        arm_z, arm_len = 0.65, 0.13
        leg_z, leg_len = 0.22, 0.24
    else:
        head_z, head_scale = 1.48, (0.34, 0.32, 0.36)
        torso_z, torso_scale = 0.98, (0.30, 0.21, 0.43)
        arm_z, arm_len = 0.98, 0.16
        leg_z, leg_len = 0.43, 0.56

    sx_mul = float(scale_override[0]) if scale_override else 1.0
    sz_mul = float(scale_override[1]) if scale_override else 1.0

    head_obj = make_subsurf_sphere("Head", (0.0, 0.0, head_z * sz_mul), (head_scale[0] * sx_mul, head_scale[1], head_scale[2] * sz_mul), subdiv=2, mat=skin_mat)
    cheek_obj = None
    if traits.get("cheek_fullness") == "chubby":
        cheek_obj = make_subsurf_sphere("Cheek_Fullness", (-0.030, -0.085, (head_z - 0.055) * sz_mul), (0.39 * sx_mul, 0.29, 0.23), subdiv=2, mat=skin_mat)

    make_cylinder("Neck", (0.0, 0.005, (head_z - 0.205) * sz_mul), 0.055 * sx_mul, 0.13, bevel_width=0.01, mat=skin_mat)
    make_subsurf_sphere("Torso_Upper", (0.0, 0.01, torso_z * sz_mul), (torso_scale[0] * sx_mul, torso_scale[1], torso_scale[2]), subdiv=2, mat=upper_mat)
    # Shirt crew-neck collar ring
    bpy.ops.mesh.primitive_torus_add(major_radius=0.072 * sx_mul, minor_radius=0.018, location=(0.0, 0.005, (torso_z + 0.175) * sz_mul))
    collar = bpy.context.active_object
    collar.name = "Shirt_Collar"
    collar.data.materials.append(upper_mat)

    if stage_a_only:
        return

    # STAGE B: DETAIL ACCURACY
    # Ears
    ear_x = head_scale[0] * 0.48 * sx_mul
    for side, ex in [("L", -ear_x), ("R", ear_x)]:
        make_subsurf_sphere(f"Ear_{{side}}", (ex, 0.01, head_z - 0.02), (0.09, 0.055, 0.11), subdiv=2, mat=skin_mat)

    # Hair Style
    hair_style = traits.get("hair_style", "close_cropped")
    if hair_style == "close_cropped":
        make_subsurf_sphere("Hair_Cap", (0.0, 0.03, head_z + 0.055), (head_scale[0] * 0.98 * sx_mul, head_scale[1] * 0.96, head_scale[2] * 0.88), subdiv=2, mat=hair_mat)
        make_subsurf_sphere("Hair_Back", (0.0, 0.075, head_z - 0.01), (head_scale[0] * 0.94 * sx_mul, head_scale[1] * 0.82, head_scale[2] * 0.84), subdiv=2, mat=hair_mat)
    else:
        make_subsurf_sphere("Hair_Crown", (0.0, 0.025, head_z + 0.09), (0.37, 0.35, 0.30), subdiv=2, mat=hair_mat)
        for i, pts in enumerate([
            [(-0.08, -0.02, head_z + 0.24), (-0.02, -0.14, head_z + 0.21), (0.06, -0.17, head_z + 0.14)],
            [(-0.14, -0.01, head_z + 0.21), (-0.11, -0.12, head_z + 0.17), (-0.05, -0.165, head_z + 0.11)],
            [(0.06, 0.01, head_z + 0.24), (0.12, -0.10, head_z + 0.18), (0.16, -0.13, head_z + 0.09)],
        ]):
            _curve_tube(f"Hair_Strand_{{i+1}}", pts, bevel_depth=0.035, mat=hair_mat, radii=[0.25, 1.15, 0.25])

    # Face: Eyes, Eyebrows, Mouth
    face_y = -head_scale[1] * 0.45
    eye_style = traits.get("eye_style", "black_with_white_highlight")
    eye_dx = 0.082 if is_chibi else 0.068
    eye_z = head_z + 0.015
    for side, sign, ex in [("L", -1.0, -eye_dx), ("R", 1.0, eye_dx)]:
        if eye_style == "black_with_white_highlight":
            make_subsurf_sphere(f"Eye_Black_{{side}}", (ex, face_y - 0.018, eye_z), (0.095, 0.042, 0.112), subdiv=2, mat=black_eye_mat)
            make_subsurf_sphere(f"Eye_WhitePupil_{{side}}", (ex - sign * 0.006, face_y - 0.038, eye_z + 0.008), (0.028, 0.016, 0.032), subdiv=1, mat=white_mat)
            _curve_tube(f"Eyelid_Line_{{side}}", [(ex - 0.050, face_y - 0.012, eye_z + 0.042), (ex, face_y - 0.026, eye_z + 0.066), (ex + 0.050, face_y - 0.012, eye_z + 0.042)], bevel_depth=0.004, mat=black_eye_mat)
            _curve_tube(f"Eyebrow_{{side}}", [(ex - 0.052, face_y - 0.014, eye_z + 0.068), (ex, face_y - 0.030, eye_z + 0.104), (ex + 0.052, face_y - 0.014, eye_z + 0.072)], bevel_depth=0.020, mat=hair_mat, radii=[0.85, 1.15, 0.85])
        else:
            make_subsurf_sphere(f"Eye_Sclera_{{side}}", (ex, face_y, eye_z), (0.072, 0.045, 0.076), subdiv=2, mat=white_mat)
            make_subsurf_sphere(f"Eye_Pupil_{{side}}", (ex, face_y - 0.022, eye_z), (0.034, 0.020, 0.038), subdiv=1, mat=black_eye_mat)
            _curve_tube(f"Eyebrow_{{side}}", [(ex - 0.035, face_y - 0.01, eye_z + 0.055), (ex, face_y - 0.018, eye_z + 0.072), (ex + 0.035, face_y - 0.01, eye_z + 0.058)], bevel_depth=0.012, mat=hair_mat)

    mouth_style = traits.get("mouth_style", "open_oval")
    mouth_y = -0.228 if traits.get("cheek_fullness") == "chubby" else (face_y - 0.038)
    if mouth_style == "open_oval":
        # Carve an actual recessed mouth opening into the cheek using Boolean DIFFERENCE
        cutter = make_subsurf_sphere("Mouth_Cutter", (-0.012, mouth_y - 0.015, head_z - 0.095), (0.068, 0.065, 0.088), subdiv=2, mat=mouth_mat)
        for target_obj in [o for o in (cheek_obj, head_obj) if o is not None]:
            bpy.context.view_layer.objects.active = target_obj
            for mod in list(target_obj.modifiers):
                if mod.type == "SUBSURF":
                    bpy.ops.object.modifier_apply(modifier=mod.name)
            bmod = target_obj.modifiers.new(name="MouthCarve", type="BOOLEAN")
            bmod.operation = "DIFFERENCE"
            bmod.object = cutter
            bpy.ops.object.modifier_apply(modifier=bmod.name)
        bpy.data.objects.remove(cutter, do_unlink=True)
        # Inner dark mouth backing & pink tongue inside the carved cavity
        make_subsurf_sphere("Mouth_Back", (-0.012, mouth_y + 0.012, head_z - 0.095), (0.058, 0.025, 0.075), subdiv=1, mat=mouth_mat)
        make_subsurf_sphere("Mouth_Tongue", (-0.012, mouth_y + 0.002, head_z - 0.112), (0.038, 0.020, 0.032), subdiv=1, mat=tongue_mat)
    else:
        _curve_tube("Smile_Lips", [(-0.055, mouth_y, head_z - 0.09), (0.0, mouth_y - 0.015, head_z - 0.115), (0.055, mouth_y, head_z - 0.09)], bevel_depth=0.008, mat=mouth_mat)

    # Arms, Short Sleeves, Seamless Bent Arms & Clenched Hands
    arm_x = torso_scale[0] * 0.56 * sx_mul
    for side, sign in [("L", -1.0), ("R", 1.0)]:
        sx_pos = sign * arm_x * 0.88
        make_subsurf_sphere(f"Shoulder_{{side}}", (sx_pos, -0.005, torso_z + 0.095), (0.112, 0.112, 0.112), subdiv=2, mat=upper_mat)
        make_cylinder(f"Sleeve_{{side}}", (sx_pos + sign * 0.035, -0.01, torso_z + 0.045), 0.050, arm_len, rotation=(0.10, -sign * 0.42, 0), bevel_width=0.012, mat=upper_mat)
        ex, ey, ez = sx_pos + sign * 0.068, -0.012, torso_z - 0.010
        hx, hy, hz = ex - sign * 0.015, ey - 0.068, ez - 0.145
        _curve_tube(
            f"Arm_{{side}}",
            [(sx_pos + sign * 0.035, -0.01, torso_z + 0.045), (ex, ey, ez), (hx, hy, hz)],
            bevel_depth=0.034,
            mat=skin_mat,
            radii=[0.95, 1.0, 0.90],
        )
        make_subsurf_sphere(f"Hand_Fist_{{side}}", (hx, hy, hz), (0.082, 0.078, 0.082), subdiv=2, mat=skin_mat)
        make_cylinder(f"Hand_Thumb_{{side}}", (hx - sign * 0.025, hy - 0.022, hz + 0.012), 0.013, 0.035, rotation=(0.4, -sign * 0.3, 0), mat=skin_mat)

    # Lower Clothing (Shorts vs Trousers) + Legs + Socks + Rounded Shoes
    lower_garment = traits.get("lower_garment", "shorts")
    leg_x = 0.092 * sx_mul
    if lower_garment == "shorts":
        make_subsurf_sphere("Shorts_Pelvis", (0.0, 0.01, torso_z - 0.19), (torso_scale[0] * 0.90 * sx_mul, torso_scale[1] * 0.92, 0.22), subdiv=2, mat=lower_mat)
        for side, lx in [("L", -leg_x), ("R", leg_x)]:
            make_cylinder(f"Shorts_Leg_{{side}}", (lx, 0.0, torso_z - 0.26), 0.082, 0.14, bevel_width=0.018, mat=lower_mat)
            make_cylinder(f"BareLeg_{{side}}", (lx, 0.0, leg_z), 0.042, leg_len, bevel_width=0.005, mat=skin_mat)
    else:
        make_box("Trousers_Pelvis", (0.0, 0.01, torso_z - 0.22), (0.29, 0.20, 0.14), bevel_width=0.03, segments=3, mat=lower_mat)
        for side, lx in [("L", -leg_x), ("R", leg_x)]:
            make_cylinder(f"Trouser_Leg_{{side}}", (lx, 0.0, leg_z), 0.072, leg_len, bevel_width=0.012, mat=lower_mat)

    for side, lx in [("L", -leg_x), ("R", leg_x)]:
        if traits.get("has_socks", True):
            make_cylinder(f"Sock_{{side}}", (lx, 0.0, 0.125), 0.047, 0.105, bevel_width=0.008, mat=sock_mat)
        make_subsurf_sphere(f"Shoe_Upper_{{side}}", (lx, -0.042, 0.052), (0.105, 0.185, 0.088), subdiv=2, mat=shoe_mat)
        make_subsurf_sphere(f"Shoe_Sole_{{side}}", (lx, -0.042, 0.018), (0.112, 0.195, 0.034), subdiv=2, mat=shoe_sole_mat)
'''


def build_cartoon_character_py(char_spec: CharacterSpecification) -> str:
    """Backward-compatible wrapper for CharacterSpecification."""
    plan = ModellingPlanSpec(
        object_name=char_spec.character_name,
        strategy="character",
        head_to_body_ratio=char_spec.head_to_body_ratio,
        region_colors={
            "skin": char_spec.face.skin_tone,
            "hair": char_spec.hair.color,
            "upper": char_spec.clothing.inner_top_color,
            "lower": char_spec.clothing.trousers_color,
            "shoe": char_spec.clothing.footwear_primary_color,
        },
        style_traits={
            "hair_style": "voluminous_swept" if char_spec.hair.volume == "high" else "close_cropped",
            "eye_style": "iris_pupil",
            "mouth_style": "smiling",
            "cheek_fullness": "normal",
            "lower_garment": "trousers",
            "has_socks": False,
        },
        hierarchy={
            "name": char_spec.character_name,
            "technique": "character",
            "material": "Multi",
            "colour": char_spec.clothing.inner_top_color,
            "children": [],
        },  # type: ignore[arg-type]
    )
    return build_adaptive_character_py(plan)
