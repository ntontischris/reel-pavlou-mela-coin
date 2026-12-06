"""Camera, lights, world and render settings: the premium miniature look on top of the exported motion."""

from __future__ import annotations

import math

import bpy
from mathutils import Quaternion, Vector

from common import C, action_for, fcurve, hex_rgb, point

SENSOR_H = 24.0
SUN_GAIN = 2.6  # three.js intensity → Blender sun strength (tuned on stills)
FILL_GAIN = 0.9
SPOT_GAIN = 900.0
FSTOP_K = 40.0  # web aperture (CoC px) → f-stop; softened after the 10s sample


def camera(cams: list, size: tuple[int, int], view_offset_y: float) -> bpy.types.Object:
    cd = bpy.data.cameras.new("Camera")
    cd.sensor_fit = "VERTICAL"
    cd.sensor_height = SENSOR_H
    cd.shift_y = -view_offset_y / size[1]
    cd.clip_start, cd.clip_end = 0.1, 600
    cd.dof.use_dof = True
    ob = bpy.data.objects.new("Camera", cd)
    ob.rotation_mode = "QUATERNION"
    bpy.context.scene.collection.objects.link(ob)
    bpy.context.scene.camera = ob
    act = action_for(ob, "Camera")
    dact = action_for(cd, "CameraData")
    frames = [f for f, _ in cams]
    up = C.to_quaternion()
    loc, rot, lens, focus, fstop, prev = [], [], [], [], [], None
    for _, c in cams:
        x, y, z, w = c["q"]  # three.js quaternion of the Y-up camera
        qb = up @ Quaternion((w, x, y, z))
        if prev is not None:
            qb.make_compatible(prev)
        prev = qb
        loc.append(point(c["p"]))
        rot.append(qb)
        lens.append(SENSOR_H / 2 / math.tan(math.radians(c["fov"]) / 2))
        focus.append(max(0.5, c["focus"]))
        fstop.append(FSTOP_K / c["ap"] if c["ap"] > 0.5 else 64.0)  # web: DOF only above 0.5
    for i in range(3):
        fcurve(act, "location", i, frames, [v[i] for v in loc])
    for i in range(4):
        fcurve(act, "rotation_quaternion", i, frames, [v[i] for v in rot])
    fcurve(dact, "lens", 0, frames, lens)
    fcurve(dact, "dof.focus_distance", 0, frames, focus)
    fcurve(dact, "dof.aperture_fstop", 0, frames, fstop)
    return ob


def _aim(ob, frames_dirs: list, act) -> None:
    """Key a light so its -Z axis follows the given Blender-space directions."""
    frames, quats, prev = [], [], None
    for f, d in frames_dirs:
        q = Vector(d).normalized().to_track_quat("-Z", "Y")
        if prev is not None:
            q.make_compatible(prev)
        prev = q
        frames.append(f)
        quats.append(q)
    for i in range(4):
        fcurve(act, "rotation_quaternion", i, frames, [q[i] for q in quats])


def lights(light_frames: list) -> None:
    sc = bpy.context.scene.collection
    for key, kind, gain in (
        ("sun", "SUN", SUN_GAIN),
        ("fill", "SUN", FILL_GAIN),
        ("spot", "SPOT", SPOT_GAIN),
    ):
        ld = bpy.data.lights.new(key, kind)
        ob = bpy.data.objects.new(key, ld)
        ob.rotation_mode = "QUATERNION"
        sc.objects.link(ob)
        if kind == "SUN":
            ld.angle = math.radians(2.5 if key == "sun" else 12)
            ld.use_shadow = key == "sun"
        else:
            ld.spot_size = math.radians(2 * 18.3)
            ld.spot_blend = 0.65
            ld.shadow_soft_size = 0.4
        act = action_for(ob, key)
        dact = action_for(ld, key + "_data")
        frames = [f for f, _ in light_frames]
        dirs = []
        for f, L in light_frames:
            l = L[key]
            p, t = Vector(point(l["p"])), Vector(point(l["t"]))
            dirs.append((f, t - p))
        _aim(ob, dirs, act)
        if kind == "SPOT":
            for i in range(3):
                fcurve(
                    act,
                    "location",
                    i,
                    frames,
                    [point(L[key]["p"])[i] for _, L in light_frames],
                )
        cols = [hex_rgb(L[key]["c"]) for _, L in light_frames]
        for i in range(3):
            fcurve(dact, "color", i, frames, [c[i] for c in cols])
        fcurve(dact, "energy", 0, frames, [L[key]["i"] * gain for _, L in light_frames])


def _sky(nt):
    """Painted sky seen by the camera: peach horizon → blue zenith, soft noise clouds."""
    tc = nt.nodes.new("ShaderNodeTexCoord")
    sep = nt.nodes.new("ShaderNodeSeparateXYZ")
    nt.links.new(tc.outputs["Generated"], sep.inputs[0])
    ramp = nt.nodes.new("ShaderNodeValToRGB")
    els = ramp.color_ramp.elements  # warm hazy horizon → clear blue → deep zenith (refs)
    els[0].position, els[0].color = 0.0, (1.0, 0.86, 0.7, 1)
    els[1].position, els[1].color = 0.28, (0.2, 0.45, 0.88, 1)
    mid = els.new(0.06)
    mid.color = (0.5, 0.72, 0.97, 1)
    nt.links.new(sep.outputs["Z"], ramp.inputs["Fac"])
    sq = nt.nodes.new("ShaderNodeVectorMath")
    sq.operation = "MULTIPLY"
    sq.inputs[1].default_value = (1.0, 1.0, 4.0)  # flatten clouds into bands
    nt.links.new(tc.outputs["Generated"], sq.inputs[0])
    noise = nt.nodes.new("ShaderNodeTexNoise")
    noise.inputs["Scale"].default_value = 2.2
    noise.inputs["Detail"].default_value = 4.0
    noise.inputs["Roughness"].default_value = 0.45
    nt.links.new(sq.outputs[0], noise.inputs["Vector"])
    cr = nt.nodes.new("ShaderNodeValToRGB")
    cr.color_ramp.elements[0].position = 0.5
    cr.color_ramp.elements[1].position = 0.64
    nt.links.new(noise.outputs["Fac"], cr.inputs["Fac"])
    band = nt.nodes.new("ShaderNodeMapRange")  # clouds only above the horizon
    band.inputs["From Min"].default_value = 0.02
    band.inputs["From Max"].default_value = 0.25
    nt.links.new(sep.outputs["Z"], band.inputs["Value"])
    amt = nt.nodes.new("ShaderNodeMath")
    amt.operation = "MULTIPLY"
    nt.links.new(cr.outputs["Color"], amt.inputs[0])
    nt.links.new(band.outputs["Result"], amt.inputs[1])
    mix = nt.nodes.new("ShaderNodeMix")
    mix.data_type = "RGBA"
    nt.links.new(amt.outputs[0], mix.inputs["Factor"])
    nt.links.new(ramp.outputs["Color"], mix.inputs[6])
    mix.inputs[7].default_value = (1.0, 0.97, 0.93, 1)
    return mix.outputs[2]


def world_shader(light_frames: list, mood_frames: list) -> None:
    """Lighting = hemisphere colour (ambient); camera sees a painted sky. Both go dark in the void act."""
    w = bpy.data.worlds.new("World")
    bpy.context.scene.world = w
    w.use_nodes = True
    nt = w.node_tree
    nt.nodes.clear()
    out = nt.nodes.new("ShaderNodeOutputWorld")
    bg = nt.nodes.new("ShaderNodeBackground")
    bg.name = "BG"
    sky = nt.nodes.new("ShaderNodeBackground")
    sky.name = "Sky"
    sky_col = _sky(nt)
    nt.links.new(sky_col, sky.inputs["Color"])
    # ambient = sky gradient tinted by the web hemisphere colour, so metals reflect a real sky
    hemi = nt.nodes.new("ShaderNodeRGB")
    hemi.name = "Hemi"
    amb = nt.nodes.new("ShaderNodeMix")
    amb.data_type = "RGBA"
    amb.blend_type = "MULTIPLY"
    amb.inputs["Factor"].default_value = 1.0
    nt.links.new(sky_col, amb.inputs[6])
    nt.links.new(hemi.outputs[0], amb.inputs[7])
    nt.links.new(amb.outputs[2], bg.inputs["Color"])
    path = nt.nodes.new("ShaderNodeLightPath")
    mix = nt.nodes.new("ShaderNodeMixShader")
    nt.links.new(path.outputs["Is Camera Ray"], mix.inputs["Fac"])
    nt.links.new(bg.outputs[0], mix.inputs[1])
    nt.links.new(sky.outputs[0], mix.inputs[2])
    nt.links.new(mix.outputs[0], out.inputs[0])
    act = action_for(nt, "World")
    frames = [f for f, _ in light_frames]
    void = dict(mood_frames)
    cols = [hex_rgb(L["hemi"]["c"]) for _, L in light_frames]
    for i in range(3):
        fcurve(act, 'nodes["Hemi"].outputs[0].default_value', i, frames, [c[i] for c in cols])
    lit = [1 - void[f]["v"] for f in frames]
    fcurve(act, 'nodes["BG"].inputs[1].default_value', 0, frames, [L["hemi"]["i"] * 0.9 * k for (_, L), k in zip(light_frames, lit)])
    fcurve(act, 'nodes["Sky"].inputs[1].default_value', 0, frames, lit)


def render_settings(
    n_frames: int, size: tuple[int, int], fps: int, quality: str
) -> None:
    sc = bpy.context.scene
    sc.render.engine = "BLENDER_EEVEE_NEXT"
    sc.render.resolution_x, sc.render.resolution_y = size
    sc.render.resolution_percentage = 100 if quality == "final" else 50
    sc.render.fps = fps
    sc.frame_start, sc.frame_end = 1, n_frames
    sc.render.use_motion_blur = True
    sc.render.motion_blur_shutter = 0.5
    ee = sc.eevee
    ee.taa_render_samples = 64 if quality == "final" else 16
    ee.use_raytracing = True
    ee.ray_tracing_options.resolution_scale = "1" if quality == "final" else "2"
    ee.use_shadows = True
    ee.shadow_ray_count = 2
    ee.shadow_step_count = 8
    ee.use_gtao = True
    ee.fast_gi_method = "GLOBAL_ILLUMINATION"
    sc.view_settings.view_transform = "AgX"
    sc.view_settings.look = "AgX - Punchy"
    _grade(sc)
    sc.render.image_settings.file_format = "JPEG"
    sc.render.image_settings.quality = 92


def _grade(sc) -> None:
    """Compositor finish: a touch more saturation and contrast (refs are rich, not hazy)."""
    sc.use_nodes = True
    nt = sc.node_tree
    nt.nodes.clear()
    rl = nt.nodes.new("CompositorNodeRLayers")
    hs = nt.nodes.new("CompositorNodeHueSat")
    hs.inputs["Saturation"].default_value = 1.18
    bc = nt.nodes.new("CompositorNodeBrightContrast")
    bc.inputs["Contrast"].default_value = 8.0
    out = nt.nodes.new("CompositorNodeComposite")
    nt.links.new(rl.outputs["Image"], hs.inputs["Image"])
    nt.links.new(hs.outputs["Image"], bc.inputs["Image"])
    nt.links.new(bc.outputs["Image"], out.inputs["Image"])
