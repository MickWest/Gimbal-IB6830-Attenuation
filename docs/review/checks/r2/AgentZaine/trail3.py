import sys, math
sys.argv = ["x"]
exec(open(__import__("os").path.join(__import__("os").path.dirname(__file__), "trail2.py")).read().split("for f in (15400")[0])
for f in (15400, 17350):
    for sink in (1.0, 2.0):
        for wsc in (1.0, 1.5):
            o = run(f, wscale=wsc, sink=sink, a0=1.0, radii=(5, 10, 20, 40))
            s = []
            for R in (5, 10, 20, 40):
                rr = o["res"][f"line_right<-trail_left_R{R}"]; ll = o["res"][f"line_left<-trail_left_R{R}"]
                lr = o["res"][f"line_left<-trail_right_R{R}"]; rrr = o["res"][f"line_right<-trail_right_R{R}"]
                s.append(f"R{R}: right line {rr['ice'][0]+rrr['ice'][0]:.2f}-{rr['ice'][1]+rrr['ice'][1]:.2f} / left line {ll['ice'][0]+lr['ice'][0]:.2f}-{ll['ice'][1]+lr['ice'][1]:.2f}")
            print(f"f{f} sink {sink} wind x{wsc}: trail dir {o['trail_dir_img_deg']} deg; " + "; ".join(s))
