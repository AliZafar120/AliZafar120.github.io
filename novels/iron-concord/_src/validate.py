#!/usr/bin/env python3
"""Validate chapters/NNN.md + scenes/NNN.json. Usage: validate.py [N ...] (default: all chapters present)."""
import sys, os, json, glob, re, math
from common import *

def check(n):
    errs, warns = [], []
    cp = os.path.join(HERE, "chapters", f"{n:03d}.md"); sp = os.path.join(HERE, "scenes", f"{n:03d}.json")
    if not os.path.exists(cp): return [f"missing chapters/{n:03d}.md"], []
    try: ch = parse_chapter(cp)
    except Exception as e: return [f"chapter parse: {e}"], []
    paras = ch["paragraphs"]; prose = [p for i, p in enumerate(paras) if i not in ch["notices"]]
    if not (9 <= len(prose) <= 10): errs.append(f"{len(prose)} prose paragraphs (want 9 or 10)")
    if len(ch["notices"]) > 2: errs.append("more than 2 system notices")
    words = sum(len(p.split()) for p in prose)
    if not (1100 <= words <= 1900): errs.append(f"{words} words (want 1100..1900)")
    for i, p in enumerate(prose):
        if len(p.split()) < 60: warns.append(f"paragraph {i+1} only {len(p.split())} words")
    full = "\n".join(paras) + ch["title"]
    if "—" in full or " -- " in full: errs.append("em dash found (use commas, colons or new sentences)")
    if not ch["arc"] or not ch["pov"]: errs.append("header needs 'arc:' and 'pov:' lines")
    if not os.path.exists(sp): errs.append(f"missing scenes/{n:03d}.json"); return errs, warns
    try: S = json.load(open(sp))
    except Exception as e: return errs + [f"scene JSON: {e}"], warns
    C = chars()
    if not isinstance(S, dict) or not isinstance(S.get("scenes"), list) or not isinstance(S.get("beats", {}), dict): return errs + ["scene JSON must be {scenes: [...], beats: {...}}"], warns
    scenes = S.get("scenes", []); beats = S.get("beats", {})
    if not scenes: errs.append("no scenes")
    if any(not isinstance(sc, dict) or not isint(sc.get("from_p")) for sc in scenes): return errs + ["every scene needs an integer from_p"], warns
    if any(not isinstance(v, list) or not all(isinstance(c, dict) for c in v) for v in beats.values()): return errs + ["each beats entry must be a list of command objects"], warns
    if scenes and scenes[0].get("from_p") != 1: errs.append("first scene must have from_p 1")
    if any(not (1 <= sc["from_p"] <= len(paras)) for sc in scenes): errs.append("from_p outside the paragraph range")
    fps = [s.get("from_p") for s in scenes]
    if fps != sorted(fps) or len(set(fps)) != len(fps): errs.append("scenes from_p must be strictly increasing")
    if len(scenes) > 6: errs.append("more than 6 scenes")
    if not isinstance(ch["title"], str) or len(ch["title"]) > 60: errs.append("title too long (max 60 chars)")
    np = len(paras)
    for k in beats:
        if not k.isdigit() or not (1 <= int(k) <= np): errs.append(f"beats key {k!r} outside 1..{np}")
    covered = sum(1 for k in range(1, np + 1) if beats.get(str(k)))
    if covered < np - 1: errs.append(f"only {covered}/{np} paragraphs have beats (want all, at most one empty)")
    def inb(at, what):
        if not (isinstance(at, list) and len(at) == 2 and all(isint(v) for v in at) and 0 <= at[0] < W and 0 <= at[1] < H):
            errs.append(f"{what}: bad coordinate {at} (ints, x 0..19, y 0..11)")
    for si, sc in enumerate(scenes):
        loc = sc.get("location", "")
        if "/" not in loc or loc.split("/")[0] not in CITIES or loc.split("/")[1] not in TYPES: errs.append(f"scene {si}: bad location {loc!r}")
        if sc.get("time", "day") not in TIMES: errs.append(f"scene {si}: bad time")
        if sc.get("weather", "clear") not in WEATHER: errs.append(f"scene {si}: bad weather")
        present = set()
        if sc.get("caption") is not None and not isinstance(sc.get("caption"), str): errs.append(f"scene {si}: caption must be text")
        for a in sc.get("cast", []):
            i = a.get("id")
            if not isinstance(i, str) or not re.fullmatch(r"[a-z0-9][a-z0-9-]{0,30}", i): errs.append(f"scene {si}: cast id {i!r} must be lowercase letters, digits, hyphens"); continue
            if i in present: errs.append(f"scene {si}: duplicate cast id {i!r}")
            if i not in C and a.get("kind") not in KINDS: errs.append(f"scene {si}: cast {i!r} is not a character and has no valid kind")
            if a.get("face", "down") not in DIRS: errs.append(f"scene {si}: cast {i!r} bad face")
            inb(a.get("at"), f"scene {si} cast {i}"); present.add(i)
        end = scenes[si + 1]["from_p"] - 1 if si + 1 < len(scenes) else np
        for p in range(sc.get("from_p", 1), end + 1):
            for ci, cmd in enumerate(beats.get(str(p), [])):
                w = f"p{p} cmd{ci} {cmd.get('cmd')}"
                c = cmd.get("cmd")
                if c in ("move", "face", "say", "emote", "despawn", "strike", "hurt"):
                    if cmd.get("who") not in present: errs.append(f"{w}: {cmd.get('who')!r} is not on stage")
                if "async" in cmd and not isinstance(cmd["async"], bool): errs.append(f"{w}: async must be true/false")
                for f in ("ms", "power", "count"):
                    if f in cmd and not ((isint(cmd[f]) or isinstance(cmd[f], float)) and math.isfinite(cmd[f])): errs.append(f"{w}: {f} must be a finite number")
                if isinstance(cmd.get("ms"), (int, float)) and not isinstance(cmd.get("ms"), bool) and not (0 <= cmd["ms"] <= 15000): errs.append(f"{w}: ms must be 0..15000")
                if isint(cmd.get("count")) and not (1 <= cmd["count"] <= 12): errs.append(f"{w}: count must be 1..12")
                if c == "move":
                    inb(cmd.get("to"), w)
                    if "face" in cmd and cmd["face"] not in DIRS: errs.append(f"{w}: bad face")
                elif c == "face":
                    if cmd.get("dir") not in ("up", "down", "left", "right"): errs.append(f"{w}: bad dir")
                elif c == "say":
                    t = cmd.get("text", "")
                    if not isinstance(t, str) or not t or len(t) > 90: errs.append(f"{w}: say text must be a string of 1..90 chars"); t = ""
                    elif any(len(x) > 24 for x in t.split()): warns.append(f"{w}: very long word in say text")
                    if cmd.get("mood") not in (None, "neutral", "angry", "sad", "surprised", "smile"): errs.append(f"{w}: mood must be neutral, angry, sad, surprised or smile")
                    if "—" in t: errs.append(f"{w}: em dash")
                elif c == "emote":
                    if cmd.get("icon") not in EMOTES: errs.append(f"{w}: bad icon {cmd.get('icon')!r}")
                elif c == "spawn":
                    i = cmd.get("id") or cmd.get("who")
                    if not isinstance(i, str) or not re.fullmatch(r"[a-z0-9][a-z0-9-]{0,30}", i): errs.append(f"{w}: spawn id {i!r} must be lowercase letters, digits, hyphens"); continue
                    if i in present: errs.append(f"{w}: {i!r} is already on stage (despawn first or use another id)")
                    if i not in C and cmd.get("kind") not in KINDS: errs.append(f"{w}: spawn {i!r} unknown id and no valid kind")
                    if "face" in cmd and cmd["face"] not in DIRS: errs.append(f"{w}: bad face")
                    inb(cmd.get("at"), w); present.add(i)
                    if cmd.get("fx") and cmd["fx"] not in FX: errs.append(f"{w}: bad spawn fx")
                elif c == "despawn":
                    if cmd.get("fx") not in (None, "explode"): errs.append(f"{w}: despawn fx must be 'explode' or absent")
                    present.discard(cmd.get("who"))
                elif c == "fx":
                    if cmd.get("type") not in FX: errs.append(f"{w}: bad fx type {cmd.get('type')!r}")
                    if cmd.get("type") not in ("flash",): inb(cmd.get("at"), w)
                    for f in ("big", "persist"):
                        if f in cmd and not isinstance(cmd[f], bool): errs.append(f"{w}: {f} must be true/false")
                    if cmd.get("type") in ("gunfire", "laser"): inb(cmd.get("to"), w + " to")
                elif c == "weather":
                    if cmd.get("type") not in WEATHER: errs.append(f"{w}: bad weather")
                elif c == "time":
                    if cmd.get("time") not in TIMES: errs.append(f"{w}: bad time")
                elif c == "strike":
                    if cmd.get("target") not in present: errs.append(f"{w}: strike target {cmd.get('target')!r} is not on stage")
                    if cmd.get("target") == cmd.get("who"): errs.append(f"{w}: a character cannot strike itself")
                elif c == "hurt": pass
                elif c == "closeup":
                    if not cmd.get("off") and cmd.get("who") not in present: errs.append(f"{w}: closeup needs an on-stage 'who' (or off: true)")
                    if cmd.get("with") is not None and cmd.get("with") not in present: errs.append(f"{w}: closeup 'with' is not on stage")
                    if "off" in cmd and not isinstance(cmd["off"], bool): errs.append(f"{w}: off must be true/false")
                    if cmd.get("with") is not None and cmd.get("with") == cmd.get("who"): errs.append(f"{w}: closeup needs two different characters")
                elif c == "caption":
                    if not isinstance(cmd.get("text"), str) or not cmd.get("text"): errs.append(f"{w}: caption needs text")
                elif c in ("wait", "shake"): pass
                else: errs.append(f"{w}: unknown command")
            if len(beats.get(str(p), [])) > 14: warns.append(f"p{p}: {len(beats[str(p)])} commands (keep it under 14)")
    return errs, warns

if __name__ == "__main__":
    ns = [int(a) for a in sys.argv[1:] if a.isdigit()] or sorted(int(os.path.basename(p)[:3]) for p in glob.glob(os.path.join(HERE, "chapters", "*.md")))
    bad = 0
    for n in ns:
        e, w = check(n)
        if e: bad += 1; print(f"FAIL {n:03d}"); [print("   -", x) for x in e]
        else: print(f"PASS {n:03d}" + (f"  ({len(w)} warnings: {'; '.join(w)})" if w else ""))
    print(f"{len(ns)-bad}/{len(ns)} passed"); sys.exit(1 if bad else 0)
