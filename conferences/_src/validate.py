#!/usr/bin/env python3
"""Validate data/<conf>-<year>.py files. Usage: validate.py [--no-net] [id ...]"""
import sys, os, re, glob, importlib.util, subprocess
HERE = os.path.dirname(os.path.abspath(__file__))
CONFS = {"sigcomm","osdi","eurosys","mlsys","neurips"}
TAGS = re.compile(r"<(?!/?(p|ul|li|strong|em|code|sup|sub|br|ol)\b)")

def load(path):
    spec = importlib.util.spec_from_file_location("c", path); m = importlib.util.module_from_spec(spec); spec.loader.exec_module(m); return m.CONF

def http_ok(url):
    try:
        r = subprocess.run(["curl", "-sIL", "-A", "Mozilla/5.0", "--max-time", "25", "-o", "/dev/null", "-w", "%{http_code}", url], stdout=subprocess.PIPE, universal_newlines=True, timeout=40)
        code = r.stdout.strip()[-3:]
        if code in ("403", "405", "999") or code == "000":   # some sites block HEAD; retry as GET
            r = subprocess.run(["curl", "-sL", "-A", "Mozilla/5.0", "--max-time", "40", "-o", "/dev/null", "-w", "%{http_code}", url], stdout=subprocess.PIPE, universal_newlines=True, timeout=60)
            code = r.stdout.strip()[-3:]
        return code.startswith("2") or code.startswith("3"), code
    except Exception as e:
        return False, str(e)

def ascii_ok(s, where, errs, lines=16, cols=78):
    L = s.split("\n")
    if len(L) > lines: errs.append(f"{where}: {len(L)} lines (max {lines})")
    if max(len(x) for x in L) > cols: errs.append(f"{where}: wider than {cols} cols")
    if "&lt;" in s or "&gt;" in s: errs.append(f"{where}: HTML entities in ASCII")

def html_ok(s, where, errs, minp=1):
    if TAGS.search(s): errs.append(f"{where}: raw < or unexpected tag")
    if s.count("<p>") < minp and "<ul>" not in s: errs.append(f"{where}: fewer than {minp} <p>")
    if "—" in s: errs.append(f"{where}: em dash")

def validate(C, fid, net, seen_slugs):
    errs = []
    for k in ["conf","year","name","full_name","dates","url","status","topics","summary_html","papers"]:
        if k not in C: errs.append(f"missing {k}")
    if errs: return errs
    if f"{C['conf']}-{C['year']}" != fid: errs.append(f"conf/year {C['conf']}-{C['year']} != file {fid}")
    if C["conf"] not in CONFS: errs.append("bad conf id")
    if C["status"] not in ("held","accepted","upcoming"): errs.append("bad status")
    if not (3 <= len(C["topics"]) <= 6): errs.append("topics: want 3..6")
    html_ok(C["summary_html"], "summary_html", errs, 2)
    if C["status"] != "upcoming" and not (4 <= len(C["papers"]) <= 12): errs.append(f"{len(C['papers'])} papers (want 6..10, min 4)")
    urls = [("CONF.url", C["url"])]
    for i, P in enumerate(C["papers"]):
        w = f"paper {i} ({P.get('slug','?')})"
        for k in ["slug","title","authors","url","pdf","topics","problem","solution","key_result","detail"]:
            if k not in P: errs.append(f"{w}: missing {k}")
        if any(k not in P for k in ["slug","detail"]): continue
        if not re.fullmatch(r"[a-z0-9][a-z0-9-]{1,60}", P["slug"]): errs.append(f"{w}: bad slug")
        if P["slug"] in seen_slugs: errs.append(f"{w}: duplicate slug (also in {seen_slugs[P['slug']]})")
        seen_slugs[P["slug"]] = fid
        if not (1 <= len(P["topics"]) <= 3): errs.append(f"{w}: topics 1..3")
        for k in ["problem","solution","key_result"]:
            if "<" in P.get(k,""): errs.append(f"{w}: {k} must be plain text")
            if "—" in P.get(k,""): errs.append(f"{w}: em dash in {k}")
        if not re.search(r"\(.*\)", P.get("authors","")): errs.append(f"{w}: authors should include affiliation in parentheses")
        D = P["detail"]
        for k in ["problem_html","method_html","method_diagrams","results_html","results_chart","results_ascii","takeaways_html"]:
            if k not in D: errs.append(f"{w}: detail missing {k}")
        if any(k not in D for k in ["problem_html","method_html","method_diagrams","results_html","takeaways_html"]): continue
        html_ok(D["problem_html"], w+" problem_html", errs, 2); html_ok(D["method_html"], w+" method_html", errs, 3)
        html_ok(D["results_html"], w+" results_html", errs, 2); html_ok(D["takeaways_html"], w+" takeaways_html", errs, 0)
        if D["takeaways_html"].count("<li>") < 3: errs.append(f"{w}: takeaways need 3+ <li>")
        if not (1 <= len(D["method_diagrams"]) <= 3): errs.append(f"{w}: 1..3 method_diagrams")
        for j, g in enumerate(D["method_diagrams"]):
            if "title" not in g or "ascii" not in g: errs.append(f"{w}: diagram {j} needs title and ascii"); continue
            ascii_ok(g["ascii"], f"{w} diagram {j}", errs)
        if D.get("results_ascii"): ascii_ok(D["results_ascii"], w+" results_ascii", errs)
        ch = D.get("results_chart")
        if ch is not None:
            if not all(k in ch for k in ("title","unit","note","bars")): errs.append(f"{w}: results_chart keys")
            elif not (2 <= len(ch["bars"]) <= 6) or not all(isinstance(b.get("value"), (int,float)) and "label" in b for b in ch["bars"]): errs.append(f"{w}: results_chart bars")
        urls.append((w+" url", P["url"]))
        if P.get("pdf"): urls.append((w+" pdf", P["pdf"]))
    if net:
        for label, u in urls:
            ok, code = http_ok(u)
            if not ok: errs.append(f"{label}: HTTP {code} for {u}")
    return errs

if __name__ == "__main__":
    args = [a for a in sys.argv[1:] if not a.startswith("--")]; net = "--no-net" not in sys.argv
    ids = args or sorted(os.path.basename(p)[:-3] for p in glob.glob(os.path.join(HERE, "data", "*.py")))
    seen = {}; bad = 0
    # pre-load all files for cross-file slug uniqueness
    for fid in sorted(os.path.basename(p)[:-3] for p in glob.glob(os.path.join(HERE, "data", "*.py"))):
        if fid in ids: continue
        try:
            for P in load(os.path.join(HERE, "data", fid + ".py")).get("papers", []): seen[P.get("slug","?")] = fid
        except Exception: pass
    for fid in ids:
        try: C = load(os.path.join(HERE, "data", fid + ".py"))
        except Exception as e: print(f"FAIL {fid}\n   - import error: {e}"); bad += 1; continue
        e = validate(C, fid, net, seen)
        if e: bad += 1; print(f"FAIL {fid}"); [print("   -", x) for x in e]
        else: print(f"PASS {fid} ({len(C['papers'])} papers)")
    print(f"{len(ids)-bad}/{len(ids)} passed"); sys.exit(1 if bad else 0)
