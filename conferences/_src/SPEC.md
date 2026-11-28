# ML-systems conference walkthroughs: data specification

One Python file per conference-year at `data/<conf>-<year>.py`, e.g. `data/osdi-2024.py`, defining one
module-level dict `CONF`. See `data/osdi-2024.py` for the exemplar; copy its shape exactly.

Conferences and ids: `sigcomm` (ACM SIGCOMM), `osdi` (USENIX OSDI), `eurosys` (ACM EuroSys), `mlsys` (MLSys),
`neurips` (NeurIPS). Years: 2024, 2025, 2026.

## CONF dict

| key | type | notes |
|---|---|---|
| conf | str | one of the ids above |
| year | int | |
| name | str | e.g. "OSDI 2024" |
| full_name | str | e.g. "18th USENIX Symposium on Operating Systems Design and Implementation" |
| dates | str | e.g. "July 10 to 12, 2024, Santa Clara, CA" |
| url | str | the official program or accepted-papers page you used |
| status | str | "held" if the conference has taken place; "accepted" if only the accepted list exists so far; "upcoming" if nothing is public yet (then `papers` may be empty and `summary_html` says so) |
| topics | list[str] | 3 to 6 short tags describing the ML-systems themes of that year, e.g. "LLM serving", "MoE training", "KV cache", "GPU scheduling", "collective communication" |
| summary_html | str | 2 to 4 `<p>`: what this year's program said about ML systems: the dominant themes, what changed from the previous year, 2 or 3 standout papers by name. This is shown when the year is clicked on the index. |
| papers | list | 6 to 10 papers per year (fewer only if the venue genuinely had fewer ML-systems papers; say so in summary_html). Pick the papers most relevant to **inference/serving, training, MoE, KV cache, scheduling, networking and collective communication for ML, GPU/accelerator systems, compilation for ML**. |

## Paper dict (each item of `papers`)

| key | type | notes |
|---|---|---|
| slug | str | lowercase, hyphens, unique across the whole site, usually the system name: "distserve", "llumnix" |
| title | str | exact title |
| authors | str | first author et al. plus affiliations in parentheses, e.g. "Yinmin Zhong et al. (Peking University, UC San Diego, StepFun)" |
| url | str | the paper's official page (usenix.org, dl.acm.org, openreview.net, proceedings.mlsys.org) or arXiv abs page. Must be a real URL you fetched. |
| pdf | str or None | direct PDF link if known |
| topics | list[str] | 1 to 3 tags from the same vocabulary as CONF.topics |
| problem | str | plain text, 2 to 3 sentences: what was wrong or slow before this paper |
| solution | str | plain text, 2 to 3 sentences: the key idea |
| key_result | str | one sentence with the headline number(s) **as stated in the abstract or paper**. If the abstract gives no number, state the qualitative claim and say "(no headline number in the abstract)". |
| detail | dict | see below |

### detail dict

| key | type | notes |
|---|---|---|
| problem_html | str | 2 to 4 `<p>`: the setting, why existing approaches fall short, with concrete mechanisms (what interferes with what, where the time goes). |
| method_html | str | 3 to 6 `<p>`: how the system works, component by component. Name the mechanisms. |
| method_diagrams | list | 1 to 3 `{"title": str, "ascii": str}`: architecture or timeline drawn in ASCII, under 16 lines and 78 columns each. Draw the actual mechanism (which component talks to which, what moves where), not a generic box. |
| results_html | str | 2 to 4 `<p>`: setup (models, hardware, baselines) and what the main experiments showed. Only numbers that appear in the paper or abstract. |
| results_chart | dict or None | `{"title": str, "unit": str, "note": str, "bars": [{"label": str, "value": float}, ...]}`: one headline comparison rendered as a bar chart, 2 to 6 bars, values from the paper (e.g. throughput, goodput, speedup with baseline = 1.0). `note` says which figure/table/abstract sentence it comes from. None if the paper gives no comparable numbers. |
| results_ascii | str or None | optional ASCII sketch of a key result (e.g. a timeline before/after), same limits as diagrams |
| takeaways_html | str | `<ul>` of 3 to 5 `<li>`: what to remember, limitations, what later work built on it. |

## Rules
- Every paper must be real and must have appeared at that conference and year. Verify against the official accepted-papers or program page (USENIX program pages, ACM DL proceedings TOC, OpenReview venue listing, MLSys proceedings, NeurIPS virtual site). Record that page as CONF.url.
- Base every claim on the paper's abstract, its official page or the PDF. Do not invent numbers, baselines, hardware, or author affiliations. When unsure, write qualitatively.
- Write in your own words. Do not paste abstracts.
- HTML only in the `_html` fields; use `<p>`, `<ul>`, `<li>`, `<strong>`, `<em>`, `<code>`, `<sup>`. No em dashes anywhere. No raw `<` or `>` inside text: use `&lt;` `&gt;`. ASCII fields are plain text.
- 2026: use whatever is public as of today (programs, accepted lists, arXiv versions). NeurIPS 2026 is in December; use its accepted list if published, otherwise status "upcoming" with an empty list and a summary saying when it is.

## Checking
`python3 validate.py <conf>-<year> ...` checks the schema, limits and slug uniqueness, and does an HTTP HEAD/GET on every
`url` and `pdf` (expects 200 or a redirect). Fix until every file you own prints PASS.

## Copyright rules (for anyone adding papers)
- Write every sentence yourself from your understanding of the paper. Never paste or lightly edit the abstract or body text.
- Do not copy figures, tables or screenshots. Redraw the idea as ASCII and give numbers as a `results_chart`, which is our own drawing of reported facts.
- Never commit a paper PDF to this repo (`.gitignore` blocks it). Link to the official page or the authors' copy instead, even for papers behind the ACM paywall.
- Short quotations are allowed only when marked with quote marks and essential; prefer paraphrase.
- Before committing, run `python3 check_overlap.py <conf-year> <slug> <paper.pdf or URL>` and reword anything it flags (12 or more identical words in a row).
