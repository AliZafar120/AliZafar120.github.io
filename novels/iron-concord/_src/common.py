import os, re, json
HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.normpath(os.path.join(HERE, ".."))
CITIES = ["vel-arcadia", "ironmere", "saltreach", "greywater", "sunder", "hollowmarch", "fringe", "concord-core"]
TYPES = ["plaza", "street", "garden", "slum", "foundry", "harbor", "council", "control", "barracks", "home", "wall", "battlefield", "wasteland", "tunnel", "rooftop", "camp", "snowfield", "core", "train", "market", "prison", "academy"]
KINDS = ["warden", "rebel", "citizen", "worker", "child", "elder", "soldier", "drone", "war-drone", "robot", "enforcer", "mech", "concord-mech", "rebel-mech", "concord"]
EMOTES = ["!", "?", "...", "heart", "anger", "sweat", "music", "zzz", "light", "skull"]
FX = ["explosion", "smoke", "sparks", "fire", "flash", "gunfire", "laser", "emp", "hologram"]
TIMES = ["dawn", "day", "dusk", "night"]
WEATHER = ["clear", "rain", "snow", "ash", "fog"]
W, H = 20, 12
DIRS = ["up", "down", "left", "right"]
def isint(v): return isinstance(v, int) and not isinstance(v, bool)

def chars():
    return json.load(open(os.path.join(ROOT, "assets", "characters.json")))

def parse_chapter(path):
    """Return dict(title, arc, pov, paragraphs[list], notices[set of indexes])."""
    raw = open(path, encoding="utf-8").read().strip("\n")
    lines = raw.split("\n")
    m = re.match(r"^# (.+)$", lines[0])
    if not m: raise ValueError("first line must be '# Title'")
    title = m.group(1).strip(); meta = {}
    i = 1
    while i < len(lines) and re.match(r"^(arc|pov):", lines[i]):
        k, v = lines[i].split(":", 1); meta[k] = v.strip(); i += 1
    body = "\n".join(lines[i:]).strip()
    blocks = [re.sub(r"\s*\n\s*", " ", b).strip() for b in re.split(r"\n\s*\n", body) if b.strip()]
    paragraphs, notices = [], set()
    for b in blocks:
        n = re.match(r"^`(\[.*\])`$", b)
        if n: notices.add(len(paragraphs)); paragraphs.append(n.group(1))
        else: paragraphs.append(b)
    return {"title": title, "arc": meta.get("arc", ""), "pov": meta.get("pov", ""), "paragraphs": paragraphs, "notices": notices}
