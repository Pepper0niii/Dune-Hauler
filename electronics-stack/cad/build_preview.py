"""Write out/preview.html: the 3D preview of the real print files (run after build_parts, check_print, check_fit)."""
import base64, json, pathlib, sys
HERE = pathlib.Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parent / "tools"))
from layout import build
OUT = HERE / "out"
LO = build()
br = json.loads((OUT / "build_report.json").read_text())
pr = json.loads((OUT / "print_report.json").read_text())
NOTES = {
 "base": ("Base (saddle)", "Prints upside down, plate on the bed. Hollow rails stand on the flat strips beside the battery lid; two zip ties through the side slots go round the chassis. Four counterbored M3 holes take the screws up into the main box."),
 "main_box": ("Main box", "Prints open side up. Battery cradle, ESP32 carrier posts, buck posts, PCA9685 standoffs, switch hole, USB-C window, car-lead slot and the 6-pin port are all built in. Four corner tabs: M3 insert at the bottom (base screw) and at the top (lid screw)."),
 "lid": ("Main lid", "Prints upside down so the top comes out smooth. Servo window over the PCA9685 pins, two ribs that hold the battery down, a locating lip, and four recessed holes for the pod screws from below."),
 "pod": ("Remote pod", "Prints open side up. Two 19.4 mm posts carry the remote PCB over the opto breadboard pocket; 6-pin port at the rear, level with the main box's port."),
 "pod_cover": ("Pod cover", "Prints upside down. DUNE HAULER engraved on top, vents, locating lip, four M3 screws into the pod's tabs."),
 "petg_fit_coupon": ("PETG fit coupon", "Print this first. M3 insert holes 4.7 / 4.9 / 5.1, M2.5 insert holes 3.7 / 3.9 / 4.1, M2.5 and M2 screw pilots, an M3 hole with the 1.6 mm clamp, header pockets 2.65 / 2.75 / 2.85, one wall vent, and two pins where the remote PCB holes should be."),
}
parts = []
for k, (title, note) in NOTES.items():
    parts.append(dict(title=title, note=note, size=pr[k]["size"], volume_cm3=pr[k]["volume_cm3"], watertight=pr[k]["watertight"], fits_bed=pr[k]["fits_bed"], support=pr[k]["support_needed"]))
grams = round(sum(pr[k]["volume_cm3"] for k in NOTES) * 1.27 * 0.85)
stl = {n: base64.b64encode((OUT / "preview" / f"{n}.stl").read_bytes()).decode() for n in ("base", "main_box", "lid", "pod", "pod_cover")}
settings = [("Nozzle / layer", "0.4 mm / 0.2 mm"), ("Walls", "6 loops (2.4 mm walls print solid and clearest)"), ("Top / bottom", "5 / 4 layers"),
            ("Infill", "15 % gyroid (only the tabs and posts have any)"), ("Supports", "off: nothing needs them"),
            ("Plate", "Textured PEI with glue stick (PETG sticks too hard to smooth PEI)"), ("Speed", "outer wall 60-80 mm/s for clearer walls"),
            ("Cooling", "Bambu PETG Translucent profile; aux fan off or low"), ("Seam", "aligned to the back")]
hw = [("M3 × 4 pan head", "base → box 4, lid → box 4, lid → pod 4 (from below), cover → pod 4, buck 2", "18"),
      ("M2.5 × 4 pan head", "PCA9685 4 (2 into inserts, 2 tapping), ESP32 carrier 4", "8"),
      ("M2 × 5-6", "remote PCB on its two posts (tapping)", "2"),
      ("M3 insert 5 mm × 4", "box tabs 8, pod tabs 8, buck posts 2", "18"),
      ("M2.5 insert 4 mm × 4", "PCA9685 2, carrier 4", "6"),
      ("Zip ties ≥ 4.8 mm", "base round the chassis", "2"),
      ("6-pin female header 2.54 mm", "one in each rear port", "2"),
      ("6-wire male–male jumper", "between the ports", "1"),
      ("Mini toggle switch, 6 mm bushing", "right wall", "1"),
      ("Perfboard 21 × 16 holes", "ESP32 carrier; drill the 4 corner holes to 2.9 mm", "1")]
fit = "Fit check: every board, the battery and all 16 servo plugs were tested against every printed part in the assembled position: no collisions, and every screw passes a clear hole into its insert."
data = dict(lay=LO, stl=stl, parts=parts, grams=grams, settings=settings, hardware=hw, fit=fit)
src = (HERE / "preview_template.html").read_text()
(OUT / "preview.html").write_text(src.replace("/*__DATA__*/null", json.dumps(data, default=str).replace("</", "<\\/")))
print("wrote out/preview.html", (OUT / "preview.html").stat().st_size // 1024, "KB, about", grams, "g")
