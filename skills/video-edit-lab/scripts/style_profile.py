#!/usr/bin/env python3
"""style_profile.py - Video Edit Lab (v1.4.0): build style_profile.json, the one direction file every stage reads.

4 vectors -> 1 profile: edit type (archetype), music mood family (+ genre), anime era, character persona, on top of the
user's standing preferences. Clash rule: the MUSIC sets cut timing and motion speed (mood family); the CHARACTER and ERA
set look, fonts, wobble and restraint. Claude only adds the 3-sentence manifesto (--manifesto) and per-edit overrides.

  python3 -I style_profile.py --archetype hype --mood aggressive --genre phonk --era modern --persona stoic \
      [--user user_adarsh] [--set motion.drift_px=1.5] [--manifesto "..."] --out style_profile.json
Lists choices: python3 -I style_profile.py --list
Output keys: archetype, mood/motion_family, motion (defaults for motion.py / edl "motion_defaults"), fonts (role -> file),
palette, texture (edl "texture"), text_policy, effect_budget, avoid, notes, manifesto.
"""
import argparse, json, os, sys
P = os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "presets")
L = lambda n: json.load(open(os.path.join(P, n + ".json")))

def build(archetype, mood, era, persona, genre=None, user="user_adarsh", sets=(), manifesto=None):
    A, C, R, F, U = L("archetypes"), L("curves"), L("eras"), L("personas"), (L(user) if user else {})
    fonts = L("fonts")["roles"]; fam = C["families"]
    for nm, d, k in (("archetype", A, archetype), ("mood", fam, mood), ("era", R, era), ("persona", F, persona)):
        if k not in d: sys.exit(f"unknown {nm} '{k}'. Choices: {[x for x in d if not x.startswith('_')]}")
    a, e, p = A[archetype], R[era], F[persona]
    motion = dict(fam[mood]); motion.update(p.get("motion", {}))            # persona tweaks texture, not timing
    for k in ("fo", "fi"): motion[k] = fam[mood][k]                          # clash rule: timing stays the music's
    if archetype == "atmospheric": motion["bridge"] = "zoom" if motion["bridge"] in ("push", "whip") else motion["bridge"]
    prof = {"version": "1.4.0", "archetype": archetype, "archetype_label": a["label"], "mood": mood, "motion_family": mood, "genre": genre,
            "era": era, "persona": persona,
            "motion": motion, "bridges_allowed": a["bridges"], "pacing": a["pacing"], "effect_budget": a["effect_budget"],
            "fonts": {"primary": dict(fonts[p["font"]], role=p["font"]), "secondary": dict(fonts["sans_light"], role="sans_light"),
                      "accent": dict(fonts["kanji_accent"], role="kanji_accent")},
            "palette": p["palette"], "texture": dict(U.get("texture", {}), **e["texture"]) if era != "modern" else dict(e["texture"], **U.get("texture", {})),
            "text_policy": a["text_policy"] + "; " + U.get("text", {}).get("default", ""), "look_notes": [e["lean"], p["fx"], a["note"]],
            "avoid": U.get("avoid", []), "user_format": U.get("format", {}), "manifesto": manifesto or "TODO: 3 sentences - how the 4 vectors blend for this edit"}
    for s in sets:                                                           # --set motion.drift_px=1.5
        k, v = s.split("="); d = prof; ks = k.split(".")
        for x in ks[:-1]: d = d.setdefault(x, {})
        try: v = json.loads(v)
        except Exception: pass
        d[ks[-1]] = v
    return prof

if __name__ == "__main__":
    ap = argparse.ArgumentParser(); ap.add_argument("--archetype"); ap.add_argument("--mood"); ap.add_argument("--era", default="modern")
    ap.add_argument("--persona", default="hero"); ap.add_argument("--genre"); ap.add_argument("--user", default="user_adarsh")
    ap.add_argument("--set", action="append", default=[]); ap.add_argument("--manifesto"); ap.add_argument("--out", default="style_profile.json"); ap.add_argument("--list", action="store_true")
    A_ = ap.parse_args()
    if A_.list:
        for n in ("archetypes", "eras", "personas"): print(n, [k for k in L(n) if not k.startswith("_")])
        print("moods", [k for k in L("curves")["families"] if not k.startswith("_")]); sys.exit()
    pr = build(A_.archetype, A_.mood, A_.era, A_.persona, A_.genre, A_.user or None, A_.set, A_.manifesto)
    json.dump(pr, open(A_.out, "w"), indent=1, ensure_ascii=False)
    m = pr["motion"]; print(f"{A_.out}: {pr['archetype']} | {pr['mood']} | {pr['era']} | {pr['persona']} -> bridge {m['bridge']}, in {m['in']}, "
          f"drift {m['drift_px']} px, font {pr['fonts']['primary']['role']}, texture {pr['texture']}")
    print('edl: "motion":"v2", "motion_family":"%s", "motion_defaults": <profile.motion>, "texture": <profile.texture>' % pr["mood"])
