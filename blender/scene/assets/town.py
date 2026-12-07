"""The town around the neighbourhoods. The web's instanced filler (town_house / town_tree / town_roof boxes) is
not copied one to one: its cells become dense city blocks of adjoining polykatoikies, see city.py.
"""

from __future__ import annotations

import city


def build(scene_json: dict, frame0: dict, coll, mats, cams: list) -> dict:
    return city.build(scene_json, frame0, coll, mats, cams)
