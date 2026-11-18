"""Chrono: put it together and write the print kit.

    python cad/build.py      builds every part, writes print_kit/*.stl, print_kit/PRINT_LIST.md, out/parts/
"""
import json
import time
from math import cos, sin, radians

from build123d import Pos, Rot, export_stl

import params as P
from common import OUT, KIT, board, plugs, battery_parts, wiring, psi
import dial as D
from body import case, bridge, hatch


def moving(i, us=1500, off=(0.0, 0.0)):
    """The turning parts of dial i at a pulse width (off: the pot's axis off the knob's; the coupling takes it)."""
    a = psi(us)
    ca, sa = cos(radians(a)), sin(radians(a))
    dx, dy = off
    v = -dx * sa + dy * ca
    at = lambda s, ddx=0.0, ddy=0.0: Pos(P.XP[i] + ddx, ddy, 0) * Rot(0, 0, a) * s     # noqa: E731
    return {"knob": at(D.knob_body()), "crown": at(D.crown()), "disc": at(D.disc_local(), -v * sa, v * ca),
            "driver": at(D.driver_local(), dx, dy)}


def assembly(us=(1500, 1500), lim=(D.DEFAULT_LIMITS, D.DEFAULT_LIMITS)):
    a = {"case": case(), "bridge": bridge(), "hatch": hatch()}
    for i in range(2):
        m = P.MODULES[i]
        for k, v in moving(i, us[i]).items():
            a[f"{k}_{m}"] = v
        a[f"balance_{m}"] = Pos(P.XP[i], 0, 0) * D.balance(*lim[i])
        for k, v in board(i).items():
            a[f"board_{k}_{m}"] = v
        a[f"plug_{m}"] = plugs(i)
    a.update(battery_parts())
    a.update(wiring())
    return a


POSES = {"driver": lambda s: Rot(180, 0, 0) * s}


def print_orient(name, shape):
    s = POSES.get(name, lambda s: s)(shape)
    bb = s.bounding_box()
    return Pos(-(bb.min.X + bb.max.X) / 2, -(bb.min.Y + bb.max.Y) / 2, -bb.min.Z) * s


KIT_PARTS = {
    "case": (case, 1, "body colour", "the tray: the testers' rests and guides, the battery bay and its wall, the male "
             "TRX plug's stop, four bolt bosses with nut slots, the servo windows, the hatch's grooves"),
    "bridge": (bridge, 1, "body colour", "the top over the dials: two wells with their floors, the knobs' bearings, "
               "the latches (heads on leaf springs), the Select keys, the LED holes, the bezels"),
    "hatch": (hatch, 1, "body colour", "slides over the battery from the back; a sprung finger clicks it shut"),
    "balance": (lambda: D.balance(printed=True), 2, "tough", "the balance: inner rim (MIN stop), double hairspring, "
                "outer rim (MAX stop), one piece"),
    "knob": (D.knob_body, 2, "tough", "the knob's body: spigot, bayonet lugs, the coupling's recess, the crown's key "
             "and snap fingers"),
    "crown": (D.crown, 2, "accent colour", "the grip and the arm (pointer and stop anvil); snaps onto the body"),
    "disc": (D.disc_local, 2, "tough", "the coupling's middle disc ('TOP' up)"),
    "driver": (D.driver_local, 2, "tough", "pushed onto the pot's shaft; its flange shows in the knob"),
}
CRITICAL = {
    "case": "guides, nut slots, the hatch's grooves (face up; supports only under the floor)",
    "bridge": "the latches' teeth and springs, the bearings, the Select keys (face up); supports only under it",
    "hatch": "the side tongues (supports under the plate only)",
    "balance": "the rims' teeth (vertical faces, no supports), the stops' faces; light supports under the rims",
    "knob": "the recess, its tongues, the fingers' barbs, the spigot's outside",
    "crown": "the arm's flat sides, the key way, the lip",
    "disc": "the slot, the tongues",
    "driver": "the bore and its lands, the flange's slot (flange down: they face up)",
}
PLATES = {"case": 2, "bridge": 1, "hatch": 2, "balance": 1, "knob": 2, "crown": 1, "disc": 1, "driver": 2}


def clean_stl(f):
    import trimesh
    m = trimesh.load(str(f))
    m.merge_vertices()
    if not m.is_watertight:
        m = trimesh.load(str(f))
        m.merge_vertices(digits_vertex=4)
    m.remove_unreferenced_vertices()
    assert m.is_watertight, f
    m.export(str(f))


def export_kit():
    KIT.mkdir(exist_ok=True)
    info = {}
    for name, (fn, n, mat, what) in KIT_PARTS.items():
        s = print_orient(name, fn())
        f = KIT / f"{name}.stl"
        big = name in ("case", "bridge", "hatch")
        export_stl(s, str(f), tolerance=0.02 if big else 0.004, angular_tolerance=0.2 if big else 0.06)
        clean_stl(f)
        bb = s.bounding_box()
        info[name] = dict(count=n, material=mat, what=what, size_mm=[round(bb.size.X, 1), round(bb.size.Y, 1),
                                                                    round(bb.size.Z, 1)], volume_ml=round(s.volume / 1000, 2))
        print("kit", name, info[name]["size_mm"], info[name]["volume_ml"], flush=True)
    return info


def write_print_list(info):
    rows = []
    for k, (name, d) in enumerate(info.items(), 1):
        sx, sy, sz = d["size_mm"]
        rows.append(f"| {k} | `{name}.stl` | {d['count']} | {PLATES[name]} | {d['material']} | "
                    f"{sx} x {sy} x {sz} | {d['volume_ml']} ml | {CRITICAL[name]} | {d['what']} |")
    total = sum(d["count"] * d["volume_ml"] for d in info.values())
    text = f"""# Analog Servo Tester {P.VERSION} "Chrono": print list

**Not printed yet.** Generated by `cad/build.py` (rebuild instead of editing). Units: mm. Every STL is one closed
solid, already in its printing pose: lay it on the plate **as exported**.

Printer: Saturn 4 Ultra 16K (plate 211.68 x 118.37, Z 220), lift **5 mm** on supports, **Light** preset, mode
**+Platform** (supports grow only from the plate). Plate 1 = `bridge` + the balances, crowns and discs; plate 2 =
`case` + `hatch` + the knobs and drivers. No clear resin: every part is opaque.

| # | File | Print | Plate | Resin | Size as printed | Volume each | No supports on | What it is |
|---|---|---|---|---|---|---|---|---|
""" + "\n".join(rows) + f"""

Resin: about **{total:.0f} ml** in all.

**Tough resin for the balances** (their hairspring blades are {P.SPRING['t']} mm thick and bend about 1 % when the
stops are wound fully apart), and for the bridge if you can: its latches are leaf springs too. Print the balances
upright, on light supports under the rims; their teeth are on the rims' sides, so no support touches them.

After washing: clear the gaps round the latches and the Select keys, the bearings and their notches, the driver's
bore, the disc's slot and the nut slots; brush the rims' teeth; cure.

Hardware, M3 only: **4 x M3 x {P.BOLT_L} countersunk bolts** down through the bridge into **4 M3 nuts** in the case.
"""
    (KIT / "PRINT_LIST.md").write_text(text)


if __name__ == "__main__":
    t0 = time.time()
    (OUT / "parts").mkdir(parents=True, exist_ok=True)
    for f in (OUT / "parts").glob("*.stl"):
        f.unlink()
    for k, v in assembly().items():
        big = k in ("case", "bridge", "hatch")
        export_stl(v, str(OUT / "parts" / f"{k}.stl"), tolerance=0.02 if big else 0.008,
                   angular_tolerance=0.2 if big else 0.1)
    print("assembly", round(time.time() - t0, 1), "s", flush=True)
    info = export_kit()
    (OUT / "kit.json").write_text(json.dumps(info, indent=1))
    write_print_list(info)
    print("done", round(time.time() - t0, 1), "s")
