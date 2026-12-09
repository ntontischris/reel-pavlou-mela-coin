"""Camera, lights, world and render settings: the premium miniature look on top of the exported motion."""

from __future__ import annotations

import math

import bpy
from mathutils import Quaternion, Vector

import grade
import materials
from sky import build as painted_sky
from common import C, action_for, fcurve, hex_rgb, point

SENSOR_H = 24.0
SUN_GAIN = 3.0  # three.js intensity → Blender sun strength (tuned on stills)
FILL_GAIN = 0.75
SPOT_GAIN = 900.0
RIM_GAIN = 1.1  # camera-relative back light, follows the key's strength (off in the void act)
RIM_COLOR = (1.0, 0.8, 0.58)
AMBIENT_GAIN = 0.8
NIGHT_AMBIENT = 1.5  # blue hour: extra sky ambient, so the town reads in cool blue instead of black
NIGHT_GLOW = 5.0  # blue hour: window / lantern emission boost
KEY_CREAM = (1.0, 0.9, 0.78)  # the web's orange key pulled towards cream: golden, not sodium
FILL_SKY = (0.55, 0.7, 1.0)  # cool sky-blue fill: warm/cool contrast between light and shade
FSTOP_K = 40.0  # web aperture (CoC px) → f-stop; softened after the 10s sample
TILT_K = 0.8  # aerial tilt-shift: f-stop = TILT_K / focus distance; tiny because the city is at real-world scale
TILT_FROM, TILT_TO = 15.0, 40.0  # camera height band over which the miniature look fades in
SUN_ELEV = 21.0  # golden hour: key light elevation in degrees (long shadows); the web keeps ~36°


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
        fstop.append(_fstop(c))
    for i in range(3):
        fcurve(act, "location", i, frames, [v[i] for v in loc])
    for i in range(4):
        fcurve(act, "rotation_quaternion", i, frames, [v[i] for v in rot])
    fcurve(dact, "lens", 0, frames, lens)
    fcurve(dact, "dof.focus_distance", 0, frames, focus)
    fcurve(dact, "dof.aperture_fstop", 0, frames, fstop)
    return ob


def _smooth(a: float, b: float, x: float) -> float:
    t = min(1.0, max(0.0, (x - a) / (b - a)))
    return t * t * (3 - 2 * t)


def _fstop(c: dict) -> float:
    """Web DOF where the web has it; from high up, a tilt-shift miniature (shallow focus on the target)."""
    web = FSTOP_K / c["ap"] if c["ap"] > 0.5 else 64.0
    w = _smooth(TILT_FROM, TILT_TO, c["p"][1])
    if w <= 0:
        return web
    tilt = TILT_K / max(1.0, c["focus"])
    return math.exp((1 - w) * math.log(web) + w * math.log(min(web, tilt)))


def golden(d: Vector) -> Vector:
    """Same azimuth, lower sun: a light direction (source → target) re-pitched to SUN_ELEV."""
    h = Vector((d.x, d.y, 0.0))
    if h.length < 1e-6:
        return d
    h.normalize()
    e = math.radians(SUN_ELEV)
    return (h * math.cos(e) - Vector((0, 0, math.sin(e)))) * d.length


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


def _colour(key: str, c: tuple) -> tuple:
    if key == "sun":
        return tuple(0.7 * a + 0.3 * b for a, b in zip(c, KEY_CREAM))
    if key == "fill":
        return tuple(0.4 * a + 0.6 * b for a, b in zip(c, FILL_SKY))
    return c


def _rim(light_frames: list) -> None:
    """Back light from behind the subject towards the camera: warm edges that lift objects off the ground."""
    cam = bpy.context.scene.camera
    ld = bpy.data.lights.new("rim", "SUN")
    ld.angle, ld.use_shadow, ld.color = math.radians(8), False, RIM_COLOR
    ld.specular_factor = 0.6
    ob = bpy.data.objects.new("rim", ld)
    ob.rotation_mode = "QUATERNION"
    bpy.context.scene.collection.objects.link(ob)
    rot = cam.animation_data.action.fcurves
    dirs = []
    for f, _ in light_frames:
        q = Quaternion([rot.find("rotation_quaternion", index=i).evaluate(f) for i in range(4)])
        fwd = q @ Vector((0, 0, -1))
        back = Vector((-fwd.x, -fwd.y, 0.0))
        back = back.normalized() if back.length > 0.2 else Vector((0, 1, 0))
        dirs.append((f, back + Vector((0, 0, -0.7))))
    _aim(ob, dirs, action_for(ob, "rim"))
    frames = [f for f, _ in light_frames]
    fcurve(action_for(ld, "rim_data"), "energy", 0, frames, [L["sun"]["i"] * RIM_GAIN for _, L in light_frames])


def lights(light_frames: list) -> None:
    _rim(light_frames)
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
            ld.angle = math.radians(4.0 if key == "sun" else 12)
            ld.use_shadow = key == "sun"
            ld.shadow_filter_radius = 2.0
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
            dirs.append((f, golden(t - p) if key == "sun" else t - p))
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
        cols = [_colour(key, hex_rgb(L[key]["c"])) for _, L in light_frames]
        for i in range(3):
            fcurve(dact, "color", i, frames, [c[i] for c in cols])
        fcurve(dact, "energy", 0, frames, [L[key]["i"] * gain for _, L in light_frames])


def _sun_dir(light_frames: list) -> Vector:
    """Direction towards the key at its brightest (the warm, coloured acts)."""
    _, L = max(light_frames, key=lambda fl: fl[1]["sun"]["i"])
    return -golden(Vector(point(L["sun"]["t"])) - Vector(point(L["sun"]["p"]))).normalized()


def world_shader(light_frames: list, mood_frames: list) -> None:
    """Lighting = hemisphere colour (ambient); camera sees a painted sky, which turns blue-hour in the void acts."""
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
    sky_col = painted_sky(nt, _sun_dir(light_frames))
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
    night = [void[f]["v"] for f in frames]
    amb = [L["hemi"]["i"] * AMBIENT_GAIN * (1 + NIGHT_AMBIENT * v) for (_, L), v in zip(light_frames, night)]
    fcurve(act, 'nodes["BG"].inputs[1].default_value', 0, frames, amb)
    fcurve(act, 'nodes["Sky"].inputs[1].default_value', 0, frames, [1.0] * len(frames))  # grade.py: haze stays on
    fcurve(act, 'nodes["Night"].outputs[0].default_value', 0, frames, night)
    _night_windows(frames, night)


def _night_windows(frames: list, night: list) -> None:
    """Blue hour: every lit window and lamp lantern (toon glass emission = object "lit") glows brighter."""
    mat = bpy.data.materials.get("toon_glass")
    if mat is None:
        return
    nt = mat.node_tree
    bsdf = nt.nodes["BSDF"]
    link = next(l for l in nt.links if l.to_socket == bsdf.inputs["Emission Strength"])
    gain = nt.nodes.new("ShaderNodeValue")
    gain.name = "NightGlow"
    mul = nt.nodes.new("ShaderNodeMath")
    mul.operation = "MULTIPLY"
    nt.links.new(link.from_socket, mul.inputs[0])
    nt.links.new(gain.outputs[0], mul.inputs[1])
    nt.links.new(mul.outputs[0], bsdf.inputs["Emission Strength"])
    fcurve(action_for(nt, "NightGlow"), 'nodes["NightGlow"].outputs[0].default_value', 0, frames, [1 + NIGHT_GLOW * v for v in night])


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
    ee.gtao_distance = 1.2
    ee.fast_gi_method = "GLOBAL_ILLUMINATION"
    ee.fast_gi_resolution = "2" if quality == "final" else "4"
    ee.fast_gi_distance = 12.0
    ee.fast_gi_ray_count = 2
    ee.ray_tracing_method = "SCREEN"
    ee.ray_tracing_options.trace_max_roughness = 0.4
    ee.shadow_resolution_scale = 1.0
    sc.view_settings.view_transform = "AgX"
    sc.view_settings.look = "AgX - Punchy"
    sc.view_settings.exposure = -0.3
    grade.build(sc)
    materials.unglow_polished()
    sc.render.image_settings.file_format = "JPEG"
    sc.render.image_settings.quality = 92
