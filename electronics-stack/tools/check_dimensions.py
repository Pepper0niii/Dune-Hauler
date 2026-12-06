"""Check dimensions.yaml for mistakes and print what still needs confirming.

    python electronics-stack/tools/check_dimensions.py

Exits with 1 if a hard check fails (a part cannot fit, a number contradicts another). Open questions are listed, not failed.
"""
import pathlib, sys
import yaml

HERE = pathlib.Path(__file__).resolve().parent.parent
D = yaml.safe_load((HERE / "dimensions.yaml").read_text())
fails, notes = [], []


def v(path):
    node = D
    for k in path.split("."):
        node = node[k]
    return node["value"] if isinstance(node, dict) and "value" in node else node


def check(ok, msg):
    (notes if ok else fails).append(("ok   " if ok else "FAIL ") + msg)


# every entry with a status must have a known status word
STATUSES = {"measured", "repo", "derived", "assumed", "to_confirm"}
open_items = []
def walk(node, path=""):
    if isinstance(node, dict):
        if "status" in node:
            if node["status"] not in STATUSES:
                check(False, f"{path}: unknown status '{node['status']}'")
            if node["status"] in ("to_confirm", "assumed"):
                open_items.append((node["status"], path, node.get("note", "")))
            return
        for k, x in node.items():
            walk(x, f"{path}.{k}" if path else k)
walk(D)

# car deck
L, W = v("car.deck.length"), v("car.deck.width")
bx0, bl, bw = v("car.bump_rect.x_from_rear"), v("car.bump_rect.length"), v("car.bump_rect.width")
check(bx0 + bl <= L, f"rectangular bump ends at x = {bx0 + bl:.1f} inside the {L} mm deck")
check(bw <= W, f"rectangular bump {bw} mm fits the {W} mm deck width ({(W - bw) / 2:.2f} mm flat each side)")
rx, rd = v("car.bump_round.x_center"), v("car.bump_round.diameter")
check(rx + rd / 2 <= L, f"round bump ends at x = {rx + rd / 2:.1f}, {L - rx - rd / 2:.1f} mm before the arm base")
check(v("car.bump_round.height") <= v("car.bump_rect.height"), "round bump is lower than the rectangle")
base_under = v("car.bump_rect.height") + v("clearances.over_bump")
notes.append(f"info base underside must sit at z >= {base_under:.1f} mm above the deck")

# inch conversions
for k, inch in (("length", 1.8), ("width", 1.35), ("height", 0.37)):
    check(abs(v(f"parts.opto_board.{k}") - inch * 25.4) < 0.01, f"breadboard {k} = {inch} in x 25.4")

# battery: 2/3A NiMH cell about 17.0 mm across, 28.5 mm long (+ shrink wrap)
cell_d, cell_l = 17.0, 28.5
bl_, bw_, bh_ = v("parts.battery.length"), v("parts.battery.width"), v("parts.battery.height")
n_long, n_wide = round(bl_ / cell_l - 0.3), round(bw_ / cell_d)
check(n_long * n_wide == v("parts.battery.cells"),
      f"battery {bl_} x {bw_} x {bh_} = {n_wide} rows x {n_long} cells = {n_long * n_wide} cells ({n_long * n_wide * 1.2:.1f} V)")
check(abs(bh_ - cell_d) < 1.0, "battery height is one cell diameter (cells lie flat)")

# buck vs LM2596 HW-411 (43.4 x 21.2 x 13.15)
check(abs(v("parts.buck.length") - 43.4) <= 1.0 and abs(v("parts.buck.height") - 13.15) <= 0.3,
      "buck length and height match the LM2596 HW-411")

# real layout (tools/layout.py): parts inside the walls and not overlapping, box on the deck
sys.path.insert(0, str(HERE / "tools"))
from layout import build, check as layout_check
Lo = build()
probs, _ = layout_check(Lo)
check(not probs, "layout v2: every part inside the walls, under the lid, no overlaps" + ("" if not probs else ": " + "; ".join(probs)))
b = Lo["base"]
check(Lo["L"] <= L, f"box {Lo['L']} long fits the {L} mm deck ({L - Lo['L']:.1f} mm spare)")
check(b["W"] <= v("car.rear_tire_gap") - 20, f"base {b['W']} wide clears the {v('car.rear_tire_gap')} mm tyre gap by 10+ mm a side")
check(b["rail_y"][0] > v("car.bump_rect.width") / 2 and b["rail_y"][1] < W / 2, "base rails stand on the flat strips beside the lid")
check(Lo["channel"] >= 10.0, f"wiring channel {Lo['channel']:.1f} mm wide (10+)")
notes.append(f"info box {Lo['L']} x {Lo['W']} x {Lo['H']} + lid {Lo['lid']['h']}, lid top {Lo['total_height']:.1f} mm above the deck")

# print design v4 (tools/layout_v4.py): one-piece base, parts flat, fits the car
from layout_v4 import build as build_v4, check as check_v4
L4 = build_v4()
p4, r4 = check_v4(L4)
check(not p4, "layout v4: parts inside the rim, gaps kept, grooves clear of mounts" + ("" if not p4 else ": " + "; ".join(p4)))
notes += ["info v4 " + x for x in r4]
check(L4["TW"] <= v("car.rear_tire_gap") - 2 * v("car.tire_side_clearance"), f"v4 base {L4['TW']} wide keeps {v('car.tire_side_clearance')} mm to each rear tyre")
check(L4["TL"] <= L - v("car.arm_base_gap") + v("car.rear_overhang_max"), f"v4 base {L4['TL']} long fits deck - arm gap + rear overhang")

print("\n".join(notes + fails))
print("\nOpen items:")
for s, p, n in open_items:
    print(f"  [{s}] {p}" + (f": {n.strip()}" if n else ""))
sys.exit(1 if fails else 0)
