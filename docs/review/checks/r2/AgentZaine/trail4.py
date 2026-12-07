import sys, math, json
exec(open(__import__("os").path.join(__import__("os").path.dirname(__file__), "trail2.py")).read().split("for f in (15400")[0])
for f in (14200, 15400, 17350, 17600):
    M[f]["separation_mrad"] = 1e-9
    o = run(f, wscale=1.0, sink=1.0, a0=1.0, radii=(100,), mw=(10.0, 25.0))
    r = o["res"]["line_left<-trail_left_R100"]
    print(f, "centre line within 100 m, ERA5 wind, straight air track, ages>=1 s:", r["Lw"], "m; ice (both pairs) max", round(2 * r["ice"][1], 2))
# n from paths.json and Measurements.json
W = "."  # the root of this repository: run from there
P = {r["name"]: r for r in json.load(open(W + "/results/paths.json"))["paths"]}
Mm = {m["frame"]: m for m in json.load(open(W + "/data/geometry/Measurements.json"))}
def EI(f): r = P[f"IB6830_ref_f{f}"]; return r["bands"]["MX15_3-5um_750K"]["total"] / r["range_km"] ** 2
Er = EI(10450) / EI(14200)
for k in ("whole_half_height_equivalent_diameter_px",):
    dr = Mm[10450][k] / Mm[14200][k]
    print("E ratio", round(Er, 4), "d_eq ratio", round(dr, 4), "n", round(math.log(Er) / math.log(dr), 3))
bl = max(Mm[10450]["whole_half_height_bbox_px"]) / max(Mm[14200]["whole_half_height_bbox_px"])
print("long ratio", round(bl, 4), "n", round(math.log(Er) / math.log(bl), 3))
g = P["G_hyp_E20_J200_b261_far"]; i = P["IB6830_ref_f11000"]
print("E20 J200 far / f11000 MX15:", round((g["bands"]["MX15_3-5um_750K"]["total"] / g["range_km"] ** 2) / (i["bands"]["MX15_3-5um_750K"]["total"] / i["range_km"] ** 2), 3))
