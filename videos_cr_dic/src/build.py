"""Uso: python3 build.py V01 [V02 ...] [--fmt 9x16|1x1]  → ../CR_Vxx_nombre_9x16.mp4 y _1x1.mp4"""
import json, os, sys
import motion as M, anim, videos, videos2
videos.VIDEOS.update(videos2.VIDEOS2)
args = [a for a in sys.argv[1:] if not a.startswith("--")]
fmts = [M.Fmt(f) for f in (["9x16", "1x1"] if "--fmt" not in sys.argv else [sys.argv[sys.argv.index("--fmt") + 1]])]
args = [a for a in args if a not in ("9x16", "1x1")]
os.makedirs(os.path.join(M.ROOT, "out", "covers"), exist_ok=True)
for k in args:
    v = videos.VIDEOS[k]()
    for f in fmts:
        out = os.path.join(M.ROOT, f"{v.name}_{f.name}.mp4")
        viol = anim.render(v, f, out, os.path.join(M.ROOT, "out", "covers", f"{v.name}_{f.name}.png"))
        rep = {"video": v.name, "fmt": f.name, "dur": v.DUR, "violations": viol[:20], "n_viol": len(viol),
               "vo": [anim.clean(b.vo) for b in v.beats], "text": sorted(M.TEXT_LOG)}
        json.dump(rep, open(os.path.join(M.ROOT, "out", f"{v.name}_{f.name}.json"), "w"), ensure_ascii=False, indent=1)
        print(v.name, f.name, v.DUR, "viol", len(viol), flush=True)
