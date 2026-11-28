# ML-systems conference sources

Pages under `conferences/` are generated. Edit `data/<conf>-<year>.py`, then:

    python3 validate.py [--no-net] [conf-year ...]   # schema, limits, slug uniqueness, live URL checks
    python3 build.py                                  # regenerates ../index.html and every conference and paper page

Format is in SPEC.md. Papers still to verify or add from restricted sources are tracked in RESTRICTED.md. Jekyll does not publish folders starting with an underscore.

Adding a paper you have access to (for example an ACM paper you downloaded):
1. Add its entry to `data/<conf>-<year>.py` in your own words (rules at the end of SPEC.md).
2. `python3 check_overlap.py <conf-year> <slug> ~/Downloads/paper.pdf` to confirm nothing is copied.
3. `python3 validate.py <conf-year>` then `python3 build.py`, and commit. Keep the PDF outside the repo.
