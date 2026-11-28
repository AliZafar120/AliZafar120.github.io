#!/usr/bin/env python3
"""Generate conferences/index.html, conferences/<conf>-<year>/index.html and conferences/<conf>-<year>/<slug>/index.html."""
import os, sys, json, glob, html, importlib.util
HERE = os.path.dirname(os.path.abspath(__file__))
OUT = os.environ.get("OUT", os.path.normpath(os.path.join(HERE, "..")))
CSS = open(os.path.join(HERE, "problem.css")).read()
ICSS = open(os.path.join(HERE, "index.css")).read()
META = {
  "osdi":   ("USENIX OSDI",  "Operating Systems Design and Implementation. The flagship systems venue; since 2023 it has carried most of the influential LLM serving and training-infrastructure papers."),
  "sigcomm":("ACM SIGCOMM",  "The main networking conference. Relevant here for datacenter fabrics, collective communication and transport built for GPU clusters."),
  "eurosys":("ACM EuroSys",  "Europe's premier systems conference, with a strong line of GPU scheduling, serving and training-efficiency papers."),
  "mlsys":  ("MLSys",        "The conference at the intersection of machine learning and systems: kernels, compilers, serving, quantization and distributed training."),
  "neurips":("NeurIPS",      "The largest ML conference. Only its systems-flavoured papers are covered here: efficient inference and training, MoE, long context, kernels."),
}
ORDER = ["osdi", "mlsys", "eurosys", "sigcomm", "neurips"]
EXTRA_CSS = """
.meta{display:flex;flex-wrap:wrap;gap:10px 18px;align-items:center;margin:8px 0 14px;font-size:14px;color:var(--muted)}
.tags{display:inline-flex;flex-wrap:wrap;gap:6px}.tagc{font-size:11px;text-transform:uppercase;letter-spacing:.05em;border:1px solid var(--border);color:var(--muted);border-radius:999px;padding:1px 8px}
.sec{margin-top:26px}.sec h2{margin:0 0 10px;border-bottom:1px solid var(--border);padding-bottom:6px}
.sec p{margin:0 0 12px}
.dg{margin:14px 0}.dg .cap{font-size:13px;color:var(--muted);margin-bottom:4px}
pre.ascii{margin-top:0}
.chart{margin:14px 0;background:var(--panel);border:1px solid var(--border);border-radius:10px;padding:12px 14px}
.chart .cap{font-size:14px;margin-bottom:8px}.chart .note{font-size:12px;color:var(--muted);margin-top:6px}
.chart svg{width:100%;height:auto;display:block}
.paper{border:1px solid var(--border);border-radius:12px;padding:14px 16px;margin:12px 0;background:var(--panel)}
.paper h3{margin:0 0 4px;font-size:17px}.paper .auth{font-size:13px;color:var(--muted);margin-bottom:8px}
.paper .ps{display:grid;grid-template-columns:1fr 1fr;gap:10px 18px;font-size:14px}.paper .ps b{display:block;font-size:11px;text-transform:uppercase;letter-spacing:.06em;color:var(--muted);margin-bottom:2px}
.paper .kr{margin-top:10px;font-size:14px;padding:8px 10px;background:var(--code);color:#cfe3d6;border-radius:8px}
.paper .links{margin-top:10px;font-size:13px;display:flex;gap:14px;flex-wrap:wrap}
@media (max-width:700px){.paper .ps{grid-template-columns:1fr}}
.pn{display:flex;justify-content:space-between;gap:12px;margin-top:22px;font-size:14px}
.conf{border:1px solid var(--border);border-radius:12px;background:var(--panel);padding:14px 16px;margin:14px 0}
.conf h2{margin:0 0 4px}.conf .desc{font-size:14px;color:var(--muted);margin:0 0 10px}
.yr{border-top:1px solid var(--border);padding:10px 0}
.yr .head{display:flex;flex-wrap:wrap;gap:8px 14px;align-items:center;cursor:pointer}
.yr .head .y{font-weight:600;font-size:16px;min-width:100px}.yr .head .sub{font-size:13px;color:var(--muted)}
.yr .head .st{font-size:11px;text-transform:uppercase;letter-spacing:.05em;color:var(--accent);border:1px solid var(--accent);border-radius:999px;padding:1px 7px}
.yr .head .n{font-size:12px;color:var(--muted);margin-left:auto}
.yr .body{display:none;margin-top:10px;font-size:14px}.yr.open .body{display:block}
.yr .body .more{display:inline-block;margin-top:6px;font-weight:600}
"""

def load_all():
    out = []
    for p in sorted(glob.glob(os.path.join(HERE, "data", "*.py"))):
        spec = importlib.util.spec_from_file_location("c", p); m = importlib.util.module_from_spec(spec); spec.loader.exec_module(m); out.append(m.CONF)
    out.sort(key=lambda c: (ORDER.index(c["conf"]), c["year"]))
    return out

def head(title):
    return f"""<!doctype html><html lang="en"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1">
<title>{html.escape(title)}</title><meta name="robots" content="noindex,nofollow"><style>{CSS}{EXTRA_CSS}</style></head><body><div class="wrap">"""

def tags(ts): return '<span class="tags">' + "".join(f'<span class="tagc">{html.escape(t)}</span>' for t in ts) + "</span>"

def chart_svg(ch):
    bars = ch["bars"]; vmax = max(b["value"] for b in bars) or 1
    W, lab, rowh, pad = 640, 170, 30, 8
    H = len(bars) * rowh + pad * 2
    rows = ""
    for i, b in enumerate(bars):
        y = pad + i * rowh; w = max(2, (W - lab - 80) * b["value"] / vmax)
        rows += f'<text x="{lab-8}" y="{y+19}" text-anchor="end" font-size="13" fill="currentColor">{html.escape(str(b["label"]))}</text>'
        rows += f'<rect x="{lab}" y="{y+5}" width="{w:.1f}" height="{rowh-12}" rx="4" fill="var(--accent)" opacity="{0.55 if i==0 else 0.9}"/>'
        rows += f'<text x="{lab+w+6:.1f}" y="{y+19}" font-size="13" fill="currentColor">{b["value"]:g}{html.escape(ch["unit"])}</text>'
    return f'<div class="chart"><div class="cap">{html.escape(ch["title"])}</div><svg viewBox="0 0 {W} {H}" role="img" aria-label="{html.escape(ch["title"])}">{rows}</svg><div class="note">{html.escape(ch["note"])}</div></div>'

def ascii_block(title, text):
    return f'<div class="dg"><div class="cap">{html.escape(title)}</div><pre class="ascii">{html.escape(text)}</pre></div>'

def paper_page(C, P, prev_next):
    D = P["detail"]
    links = f'<a href="{html.escape(P["url"])}" target="_blank" rel="noopener">Paper page ↗</a>' + (f' <a href="{html.escape(P["pdf"])}" target="_blank" rel="noopener">PDF ↗</a>' if P.get("pdf") else "")
    diagrams = "".join(ascii_block(g["title"], g["ascii"]) for g in D["method_diagrams"])
    results = (chart_svg(D["results_chart"]) if D.get("results_chart") else "") + (ascii_block("Sketch of the result", D["results_ascii"]) if D.get("results_ascii") else "")
    return head(f'{P["title"]} · {C["name"]}') + f"""
<div class="top"><a href="../" class="back">← {html.escape(C["name"])}</a><div class="ttl">{html.escape(P["title"])}</div></div>
<div class="meta"><span>{html.escape(C["name"])}</span><span>{html.escape(P["authors"])}</span>{tags(P["topics"])}<span>{links}</span></div>
<div class="statement"><p><strong>In one line:</strong> {html.escape(P["key_result"])}</p></div>
<div class="sec"><h2>Problem</h2>{D["problem_html"]}</div>
<div class="sec"><h2>Method</h2>{D["method_html"]}{diagrams}</div>
<div class="sec"><h2>Results</h2>{D["results_html"]}{results}</div>
<div class="sec"><h2>Takeaways</h2>{D["takeaways_html"]}</div>
<div class="pn">{prev_next}</div>
<div class="foot">This is an independent summary written in our own words from the paper. Diagrams and charts are our own drawings; figures are not copied. Numbers are the authors' reported results. The paper and its figures belong to its authors and publisher: read and cite the original via the links above.</div>
</div></body></html>"""

def conf_page(C, prev_next):
    cards = ""
    for P in C["papers"]:
        cards += f"""<div class="paper"><h3><a href="./{P["slug"]}/">{html.escape(P["title"])}</a></h3><div class="auth">{html.escape(P["authors"])} · {tags(P["topics"])}</div>
<div class="ps"><div><b>Problem</b>{html.escape(P["problem"])}</div><div><b>Solution</b>{html.escape(P["solution"])}</div></div>
<div class="kr">{html.escape(P["key_result"])}</div>
<div class="links"><a href="./{P["slug"]}/">Full walkthrough: problem, method, results →</a><a href="{html.escape(P["url"])}" target="_blank" rel="noopener">Paper ↗</a></div></div>"""
    if not C["papers"]: cards = '<p class="hint">No papers listed yet.</p>'
    return head(f'{C["name"]} · ML systems papers') + f"""
<div class="top"><a href="../" class="back">← All conferences</a><div class="ttl">{html.escape(C["name"])} <span class="badge Medium">{html.escape(C["status"])}</span></div></div>
<div class="meta"><span>{html.escape(C["full_name"])}</span><span>{html.escape(C["dates"])}</span>{tags(C["topics"])}<a href="{html.escape(C["url"])}" target="_blank" rel="noopener">Official program ↗</a></div>
<div class="statement">{C["summary_html"]}</div>
<div class="sec"><h2>Papers ({len(C["papers"])})</h2>{cards}</div>
<div class="pn">{prev_next}</div>
<div class="foot">Selection: papers about inference, training, MoE, KV cache, scheduling, communication and compilers for ML. Not the full program.</div>
</div></body></html>"""

def index_page(confs):
    byconf = {}
    for C in confs: byconf.setdefault(C["conf"], []).append(C)
    cards = ""
    for cid in ORDER:
        if cid not in byconf: continue
        name, desc = META[cid]; yrs = ""
        for C in byconf[cid]:
            n = len(C["papers"])
            yrs += f"""<div class="yr" id="{C["conf"]}-{C["year"]}"><div class="head"><span class="y">{html.escape(C["name"])}</span>{tags(C["topics"])}<span class="st">{html.escape(C["status"])}</span><span class="n">{n} paper{"s" if n != 1 else ""} · click for summary</span></div>
<div class="body">{C["summary_html"]}<a class="more" href="./{C["conf"]}-{C["year"]}/">Details: {n} papers with problem, solution and results →</a></div></div>"""
        cards += f'<div class="conf"><h2>{html.escape(name)}</h2><p class="desc">{html.escape(desc)}</p>{yrs}</div>'
    total = sum(len(C["papers"]) for C in confs)
    return f"""<!doctype html><html lang="en"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1">
<title>ML Systems Conferences 2024 to 2026</title><meta name="robots" content="noindex,nofollow"><style>{ICSS}{EXTRA_CSS}</style></head><body><div class="wrap">
<div class="hdr"><h1>ML Systems at the Top Conferences</h1>
<p>{total} papers from OSDI, MLSys, EuroSys, SIGCOMM and NeurIPS, 2024 to 2026, chosen for inference and serving, training, Mixture-of-Experts, KV cache, scheduling and networking for ML. Click a year for its summary; open the details for every paper's problem, method and results, explained with diagrams.</p></div>
<div class="controls"><input id="q" placeholder="Filter by topic or conference…"></div>
<div id="list">{cards}</div>
<div class="foot">Independent summaries written in our own words; no paper text or figures are reproduced. Each paper page links to the original, which belongs to its authors and publisher.</div>
<script>
document.querySelectorAll(".yr .head").forEach(function(h){{ h.onclick=function(){{ h.parentNode.classList.toggle("open"); }}; }});
if(location.hash){{ var el=document.querySelector(location.hash); if(el) el.classList.add("open"); }}
var q=document.getElementById("q");
q.oninput=function(){{ var t=q.value.trim().toLowerCase();
  document.querySelectorAll(".yr").forEach(function(y){{ y.style.display = (!t || y.textContent.toLowerCase().indexOf(t)>=0) ? "" : "none"; }});
  document.querySelectorAll(".conf").forEach(function(c){{ var any=[].slice.call(c.querySelectorAll(".yr")).some(function(y){{return y.style.display!=="none";}}); c.style.display=any?"":"none"; }});
}};
</script></div></body></html>"""

if __name__ == "__main__":
    confs = load_all(); os.makedirs(OUT, exist_ok=True)
    allp = [(C, P) for C in confs for P in C["papers"]]
    for i, C in enumerate(confs):
        d = os.path.join(OUT, f'{C["conf"]}-{C["year"]}'); os.makedirs(d, exist_ok=True)
        prev = f'<a href="../{confs[i-1]["conf"]}-{confs[i-1]["year"]}/">← {html.escape(confs[i-1]["name"])}</a>' if i else "<span></span>"
        nxt = f'<a href="../{confs[i+1]["conf"]}-{confs[i+1]["year"]}/">{html.escape(confs[i+1]["name"])} →</a>' if i+1 < len(confs) else "<span></span>"
        open(os.path.join(d, "index.html"), "w").write(conf_page(C, prev + nxt))
        for j, P in enumerate(C["papers"]):
            pd = os.path.join(d, P["slug"]); os.makedirs(pd, exist_ok=True)
            pv = f'<a href="../{C["papers"][j-1]["slug"]}/">← {html.escape(C["papers"][j-1]["title"][:50])}</a>' if j else "<span></span>"
            nx = f'<a href="../{C["papers"][j+1]["slug"]}/">{html.escape(C["papers"][j+1]["title"][:50])} →</a>' if j+1 < len(C["papers"]) else "<span></span>"
            open(os.path.join(pd, "index.html"), "w").write(paper_page(C, P, pv + nx))
    open(os.path.join(OUT, "index.html"), "w").write(index_page(confs))
    print(f"built {len(confs)} conference pages, {len(allp)} paper pages, index -> {OUT}")
