import sys
from PIL import Image
import motion as M, videos, videos2
videos.VIDEOS.update(videos2.VIDEOS2)
key = sys.argv[1]; fmtn = sys.argv[2] if len(sys.argv) > 2 else "9x16"
v = videos.VIDEOS[key](); f = M.Fmt(fmtn)
print(v.name, "dur", v.DUR, [round(b.t0, 2) for b in v.beats])
ts = [b.t0 + min(1.2, b.dur * 0.6) for b in v.beats] + [v.DUR - 0.3]
ims = [v.frame(t, f) for t in ts]
w = 360 if f.tall else 400; h = int(w * f.H / f.W)
sh = Image.new("RGB", (w * len(ims), h), "white")
for i, im in enumerate(ims): sh.paste(im.resize((w, h)), (i * w, 0))
sh.save(f"/tmp/claude-0/s/311960314598/scratchpad/sheet_{key}_{fmtn}.png")
