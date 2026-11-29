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

# rough packing: main box with the three rows the CAD will use
gap = v("clearances.part_gap"); wall = v("clearances.wall")
row_a = bw_                                                     # battery row
row_b = max(v("parts.esp32.width"), v("parts.pca9685.width"))    # ESP32 + PCA9685 row
row_c = v("parts.buck.width")                                   # buck + MPU row
len_b = v("parts.esp32.length") + v("parts.esp32.usb_overhang") + gap + v("parts.pca9685.length")
len_a = bl_
len_c = v("parts.buck.length") + gap + v("parts.mpu6050.length")
in_len = max(len_a, len_b, len_c) + 2 * gap
in_wid = row_a + row_b + row_c + 4 * gap
out_len, out_wid = in_len + 2 * wall, in_wid + 2 * wall
check(out_len <= L, f"main box {out_len:.1f} long fits the {L} mm deck ({L - out_len:.1f} mm spare)")
notes.append(f"info main box about {out_len:.0f} x {out_wid:.0f} mm outside (deck {L} x {W}); width overhang {max(0, out_wid - W) / 2:.1f} mm a side")

rp = (v("parts.remote_pcb.length"), v("parts.remote_pcb.width"))
ob = (v("parts.opto_board.length"), v("parts.opto_board.width"))
end_to_end = (rp[0] + gap + ob[0] + 2 * gap, max(rp[1], ob[1]) + 2 * gap)
side_by_side = (max(rp[0], ob[0]) + 2 * gap, rp[1] + gap + ob[1] + 2 * gap)
fits = [n for n, (a, b) in (("end to end", end_to_end), ("side by side", side_by_side)) if a <= in_len and b <= in_wid]
check(bool(fits), f"remote PCB + breadboard fit the same footprint ({', '.join(fits) or 'neither way'})")
r_h = v("parts.opto_board.height") + v("parts.opto_board.parts_above")
notes.append(f"info remote box needs about {r_h:.0f} mm inside height (breadboard + optos + jumper loops)")

print("\n".join(notes + fails))
print("\nOpen items:")
for s, p, n in open_items:
    print(f"  [{s}] {p}" + (f": {n.strip()}" if n else ""))
sys.exit(1 if fails else 0)
