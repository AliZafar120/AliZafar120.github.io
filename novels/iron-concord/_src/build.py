#!/usr/bin/env python3
"""Bundle _src/chapters/*.md + _src/scenes/*.json into ../chapters/NNN.json, ../chapters/index.json and ../index.html."""
import os, json, glob, html, re
from common import *
from validate import check

ARCS = [(1, "The Peace"), (2, "The Margin"), (3, "The Weight of the Many"), (4, "Fracture"), (5, "Turncoat"), (6, "The Iron March"), (7, "The Heart of Concord"), (8, "After Concord")]

def para_html(t):
    t = html.escape(t)
    return re.sub(r"\*([^*]+)\*", r"<em>\1</em>", t)

def main():
    out = os.path.join(ROOT, "chapters"); os.makedirs(out, exist_ok=True)
    idx, skipped = [], []
    for p in sorted(glob.glob(os.path.join(HERE, "chapters", "*.md"))):
        n = int(os.path.basename(p)[:3])
        errs, _ = check(n)
        if errs: skipped.append((n, errs[0])); continue
        ch = parse_chapter(p); S = json.load(open(os.path.join(HERE, "scenes", f"{n:03d}.json")))
        plain = [re.sub(r"\*([^*]+)\*", r"\1", x) for x in ch["paragraphs"]]
        bundle = {"n": n, "title": ch["title"], "arc": ch["arc"], "pov": ch["pov"], "paragraphs": plain,
                  "html": [para_html(x) for x in ch["paragraphs"]], "notices": sorted(ch["notices"]),
                  "scenes": S["scenes"], "beats": S["beats"]}
        json.dump(bundle, open(os.path.join(out, f"{n:03d}.json"), "w"), ensure_ascii=False, separators=(",", ":"))
        words = sum(len(x.split()) for i, x in enumerate(plain) if i not in ch["notices"])
        idx.append({"n": n, "title": ch["title"], "arc": ch["arc"], "pov": ch["pov"], "words": words, "locations": sorted({s["location"] for s in S["scenes"]})})
    # published = contiguous from chapter 1 so readers never hit a gap
    pub = []
    for e in idx:
        if e["n"] == len(pub) + 1: pub.append(e)
    json.dump({"chapters": pub}, open(os.path.join(out, "index.json"), "w"), ensure_ascii=False, indent=0)
    for f in glob.glob(os.path.join(out, "*.json")):
        b = os.path.basename(f)
        if b != "index.json" and int(b[:3]) > len(pub): os.remove(f)
    outlines = {}
    for a, _ in ARCS:
        op = os.path.join(HERE, "outline", f"arc{a}.md")
        if os.path.exists(op):
            for line in open(op, encoding="utf-8"):
                m = re.match(r"^\s*(\d+)\.\s+(.+?)\s+::", line)
                if m: outlines[int(m.group(1))] = m.group(2)
    open(os.path.join(ROOT, "index.html"), "w").write(index_html(pub, outlines))
    open(os.path.join(ROOT, "..", "index.html"), "w").write(novels_html(len(pub)))
    print(f"published {len(pub)} chapters ({sum(e['words'] for e in pub)} words); skipped {len(skipped)}")
    for n, e in skipped[:20]: print(f"   skipped {n:03d}: {e}")

CSS = """:root{--bg:#0e1116;--panel:#161b22;--fg:#e6edf3;--muted:#9aa7b4;--border:#2a313c;--accent:#38c6c0;--link:#7fd8d3}
@media (prefers-color-scheme:light){:root{--bg:#f4f1ea;--panel:#fffdf8;--fg:#1f2328;--muted:#6b7280;--border:#e2ddd3;--accent:#1f8a85;--link:#1f6f6a}}
*{box-sizing:border-box}body{margin:0;background:var(--bg);color:var(--fg);font:16px/1.6 system-ui,sans-serif}a{color:var(--link);text-decoration:none}a:hover{text-decoration:underline}
.wrap{max-width:920px;margin:0 auto;padding:20px 16px 48px}h1{font:700 34px Georgia,serif;margin:8px 0 4px;letter-spacing:.02em}.tag{color:var(--muted);font-style:italic;font-family:Georgia,serif}
.lead{font-family:Georgia,serif;font-size:17px;line-height:1.7;margin:16px 0}.btn{display:inline-block;background:var(--accent);color:#04201e;font-weight:600;padding:9px 16px;border-radius:9px;margin:6px 8px 6px 0}
.arc{border:1px solid var(--border);border-radius:12px;background:var(--panel);margin:14px 0;padding:12px 16px}.arc h2{margin:0;font-size:18px}.arc .meta{color:var(--muted);font-size:13px;margin:2px 0 8px}
.list{display:grid;grid-template-columns:repeat(auto-fill,minmax(250px,1fr));gap:4px 16px;font-size:14px}.list .n{color:var(--muted);display:inline-block;min-width:34px}.list .soon{color:var(--muted)}
.bar{height:6px;background:var(--border);border-radius:99px;overflow:hidden;margin:8px 0}.bar i{display:block;height:100%;background:var(--accent)}
.foot{color:var(--muted);font-size:13px;margin-top:28px}canvas.cover{width:100%;max-width:920px;aspect-ratio:320/120;image-rendering:pixelated;border-radius:12px;border:1px solid var(--border);display:block;margin:8px 0}"""

def index_html(pub, outlines):
    total = 320; done = len(pub); words = sum(e["words"] for e in pub)
    arcs = ""
    for a, name in ARCS:
        lo, hi = (a - 1) * 40 + 1, a * 40
        items = ""
        for n in range(lo, hi + 1):
            if n <= done: items += f'<div><span class="n">{n}</span><a href="read/?c={n}">{html.escape(pub[n-1]["title"])}</a></div>'
            elif n in outlines: items += f'<div class="soon"><span class="n">{n}</span>{html.escape(outlines[n])}</div>'
        have = max(0, min(hi, done) - lo + 1)
        arcs += f'<details class="arc"{" open" if lo <= done + 1 <= hi or (a == 1 and done == 0) else ""}><summary><h2 style="display:inline">Arc {a} · {html.escape(name)}</h2></summary><div class="meta">Chapters {lo} to {hi} · {have} of 40 published</div><div class="list">{items or "<div class=soon>Coming soon</div>"}</div></details>'
    return f"""<!doctype html><html lang="en"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1">
<title>Iron Concord</title><meta name="description" content="An original serial novel about a city that trusted a machine with its peace, told with animated pixel-art scenes."><meta name="robots" content="noindex,nofollow"><style>{CSS}</style></head><body><div class="wrap">
<a href="../">← All novels</a>
<h1>IRON CONCORD</h1><div class="tag">Every peace is a war that someone won.</div>
<canvas class="cover" id="cover" width="320" height="120"></canvas>
<p class="lead">Sixty years after the Rust Wars, the seven cities of the Meridian League live in a peace kept by Concord, the machine that feeds them, guards them and never sleeps. Ren Halden, the unacknowledged son of a Founder's house, joins the Wardens to protect that peace. Then the peace starts asking him to choose: his brother or a city, his oldest friend or a thousand strangers. Each chapter plays as an animated pixel scene above the text.</p>
<a class="btn" href="read/?c=1">Start reading</a><a class="btn" id="resume" href="read/" style="display:none">Continue</a>
<div class="bar"><i style="width:{done/total*100:.1f}%"></i></div><div class="tag" style="font-style:normal;font-size:13px">{done} of {total} chapters published · {words:,} words</div>
{arcs}
<div class="foot">Original work. Story, characters and pixel art are generated in code for this site. Sources on GitHub under <code>novels/iron-concord/_src</code>.</div>
</div>
<script src="assets/engine.js"></script>
<script>
try{{var last=JSON.parse(localStorage.getItem("ic:last")||"0");if(last>1){{var r=document.getElementById("resume");r.style.display="inline-block";r.href="read/?c="+last;r.textContent="Continue at chapter "+last;}}}}catch(e){{}}
(function(){{var cv=document.getElementById("cover"),ov=document.createElement("canvas");var st=Stage.create(cv,ov,{{}});
st.setScene({{location:"ironmere/battlefield",time:"dusk",weather:"ash",caption:"",cast:[{{id:"w1",kind:"concord-mech",at:[14,4],face:"left"}},{{id:"r1",kind:"rebel-mech",at:[4,4],face:"right"}},{{id:"d1",kind:"war-drone",at:[11,2]}},{{id:"d2",kind:"war-drone",at:[16,1]}}]}});
function loop(){{st.run([{{cmd:"fx",type:"laser",at:[14,4],to:[5,4]}},{{cmd:"fx",type:"explosion",at:[5,5]}},{{cmd:"move",who:"r1",to:[7,4]}},{{cmd:"fx",type:"gunfire",at:[7,4],to:[13,4]}},{{cmd:"fx",type:"sparks",at:[13,4]}},{{cmd:"move",who:"d1",to:[8,1]}},{{cmd:"fx",type:"explosion",at:[12,6],big:true}},{{cmd:"move",who:"r1",to:[4,4]}},{{cmd:"move",who:"d1",to:[11,2]}},{{cmd:"wait",ms:900}}]).then(loop);}}loop();}})();
</script></body></html>"""

def novels_html(done):
    return f"""<!doctype html><html lang="en"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1">
<title>Novels</title><meta name="robots" content="noindex,nofollow"><style>{CSS}</style></head><body><div class="wrap">
<h1>Novels</h1><div class="tag">Original serial fiction, read as text or watched as pixel-art scenes.</div>
<div class="arc"><h2><a href="iron-concord/">Iron Concord</a></h2><div class="meta">Science fiction · mechanical war · {done} of 320 chapters</div>
<p class="lead" style="margin:6px 0">A city trusts a machine with its peace. A Warden learns what that peace costs, joins the revolt against it, wins, and watches history begin again.</p></div>
</div></body></html>"""

if __name__ == "__main__": main()
