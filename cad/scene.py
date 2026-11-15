"""Colours and scene files for the renders, the checks and the viewer.

    write_scene(us, lim, folder, pressed)   exports every part of the assembled box at a knob position to folder/,
                                            with scene.json (name, file, colour) for tools/render.js and the viewer
"""
import json
from pathlib import Path

from build123d import export_stl

import clamp_duo as C
import params as P

BOX, DECK, SEP = "#5f7488", "#4f6377", "#9fb0c2"
YELLOW, RED, GEAR, IDLER = "#f4c430", "#e8443a", "#d8dee6", "#b9c3cf"
PCB, BLACK, SILVER, LED = "#c8742e", "#1b1d21", "#c9ccd1", "#f3f6f8"
CLEAR = "#e8f4ff"
PLUG = "#3a3a3a"

COLOURS = {
    "tray": BOX, "lid": BOX, "deck": DECK, "separator": SEP,
    "pot_gear": GEAR, "idler": IDLER, "knob_gear": GEAR, "knob": YELLOW, "shuttle": "#3c4148",
    "slider_min": YELLOW, "slider_max": YELLOW, "adapter": "#9aa7b4", "disc": "#e6e9ed",
    "plunger": RED, "pipe": CLEAR,
    "board_pcb": PCB, "board_pot": "#e9e3d2", "board_knob0": BLACK, "board_button": BLACK, "board_leds": LED,
    "board_out_header": BLACK, "board_in_header": BLACK, "plug": PLUG,
}


def colour(name):
    for k in sorted(COLOURS, key=len, reverse=True):
        if name.startswith(k):
            return COLOURS[k]
    return "#999999"


def write_scene(folder, us=(1500, 1500), lim=(C.DEFAULT_LIMITS, C.DEFAULT_LIMITS), pressed=((False, False), (False, False)),
                big=None, with_plugs=False, tol=0.02):
    folder = Path(folder)
    folder.mkdir(parents=True, exist_ok=True)
    parts = []

    def put(name, shape, tol_=tol):
        f = folder / f"{name}.stl"
        export_stl(shape, str(f), tolerance=tol_, angular_tolerance=0.2)
        parts.append(dict(name=name, file=f.name, color=colour(name)))

    big = big or C.make_all()
    for k, v in big.items():
        put(k, v)
    for i in range(2):
        m = P.MODULES[i]
        for k, v in C.moving(i, us[i], lim[i], pressed[i]).items():
            put(f"{k}_{m}", v)
        for k, v in C.fixed_small(i).items():
            put(f"{k}_{m}", v)
        for k, v in C.board(i).items():
            put(f"board_{k}_{m}", v, 0.05)
        if with_plugs:
            a, b = C.plugs(i)
            put(f"plug_out_{m}", a)
            put(f"plug_in_{m}", b)
    sj = folder / "scene.json"
    sj.write_text(json.dumps(dict(parts=parts), indent=1))
    return sj
