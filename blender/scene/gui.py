"""Startup for the interactive desktop: look through the reel camera with rendered shading, frame 1."""

import bpy


def setup() -> None:
    win = bpy.context.window_manager.windows[0]
    bpy.context.scene.frame_set(1)
    for area in win.screen.areas:
        if area.type != "VIEW_3D":
            continue
        sp = area.spaces.active
        sp.shading.type = "RENDERED"
        sp.overlay.show_overlays = False
        sp.region_3d.view_perspective = "CAMERA"
        sp.lock_camera = False
    return None


bpy.app.timers.register(setup, first_interval=1.0)
