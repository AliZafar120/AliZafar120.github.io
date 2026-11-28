# ML-systems conference sources

Pages under `conferences/` are generated. Edit `data/<conf>-<year>.py`, then:

    python3 validate.py [--no-net] [conf-year ...]   # schema, limits, slug uniqueness, live URL checks
    python3 build.py                                  # regenerates ../index.html and every conference and paper page

Format is in SPEC.md. Jekyll does not publish folders starting with an underscore.
