#!/usr/bin/env python3
"""Check that a paper's write-up is in our own words.

Usage:
  python3 check_overlap.py <conf-year> <slug> <source>
where <source> is the paper as a local .pdf or .txt file, or a URL to its PDF.

Prints the longest run of identical words shared with the source and every
sentence-length run (12+ words). Rewrite anything it flags. Result sentences
made only of numbers and model names are facts and are fine, but rewording
them costs nothing.
"""
import sys, re, html, subprocess, tempfile, os, importlib.util
def words(s): return re.findall(r"[a-z0-9]+(?:[.'][a-z0-9]+)*", html.unescape(re.sub(r'<[^>]+>', ' ', s)).lower())
fid, slug, src = sys.argv[1:4]
here = os.path.dirname(os.path.abspath(__file__))
spec = importlib.util.spec_from_file_location("c", os.path.join(here, "data", fid + ".py")); m = importlib.util.module_from_spec(spec); spec.loader.exec_module(m)
P = [p for p in m.CONF["papers"] if p["slug"] == slug][0]; D = P["detail"]
ours = words(" ".join([P["problem"], P["solution"], P["key_result"], D["problem_html"], D["method_html"], D["results_html"], D["takeaways_html"]]))
tmp = tempfile.mkdtemp()
if src.startswith("http"):
    subprocess.run(["curl", "-sL", "-A", "Mozilla/5.0", "-o", os.path.join(tmp, "p.pdf"), src]); src = os.path.join(tmp, "p.pdf")
if src.endswith(".pdf"):
    subprocess.run(["pdftotext", "-q", src, os.path.join(tmp, "p.txt")]); src = os.path.join(tmp, "p.txt")
theirs = words(open(src, errors="replace").read())
if len(theirs) < 200: sys.exit("could not read enough text from the source")
grams = {}
N = 12
for i in range(len(theirs) - N + 1): grams.setdefault(tuple(theirs[i:i+N]), i)
hits, i = [], 0
while i <= len(ours) - N:
    if tuple(ours[i:i+N]) in grams:
        j = i + N
        while j < len(ours) and " ".join(ours[i:j+1]) in " ".join(theirs): j += 1
        hits.append(" ".join(ours[i:j])); i = j
    else: i += 1
longest = max((len(h.split()) for h in hits), default=0)
if not hits:
    best = 0
    for n in range(4, N):
        g = {tuple(theirs[k:k+n]) for k in range(len(theirs) - n + 1)}
        if any(tuple(ours[k:k+n]) in g for k in range(len(ours) - n + 1)): best = n
        else: break
    print(f"OK  {slug}: longest shared run {best} words (under {N})")
else:
    print(f"REVIEW {slug}: {len(hits)} run(s) of {N}+ identical words, longest {longest}")
    for h in hits: print("   -", h)
