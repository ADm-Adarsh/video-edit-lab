#!/usr/bin/env python3
"""edl_lint.py - Video Edit Lab (v1.4.0; rules C-03, F-01 + v1.9.0 transitions added in 1.9.0): checkable lessons as rules, run before every render (render-deliver gate).

  python3 -I edl_lint.py edl.json [--lyrics Lyrics.txt] [--map map/] [--json out.json]
Prints <= 20 lines: ERROR (must fix), WARN (fix or justify in the storyboard Why), INFO. Exit 1 if any ERROR.
Each rule cites its lesson (references/learnings.md, by topic). New checkable lesson -> add a rule here + its ID in
learnings.md; judgment lessons stay in learnings.md. Works on render_edit edls and job renderers using the same slot keys.
"""
import argparse, json, os, re, subprocess, sys

SHOWCASE = {"twirl", "liquid_morph", "matte_wipe", "page_curl", "eye_dive", "card_flip", "torn_wipe", "kaleido_cut", "shatter", "fly_through", "datamosh", "pixel_sort"}
WARPS = {"twirl", "liquid_morph", "matte_wipe"}
SOFT = {"dissolve", "dip", "luma_fade", "whiteout", "whiteout_tr", "fade_black"}
TWO_SHOT = {"split_bands", "torn_wipe", "spin", "dissolve", "dip", "zoom", "iris", "spin_whip", "slide_push", "crash_zoom", "fly_through", "pendulum_swing",
            "pre_reveal", "silhouette_fill", "eye_dive", "path_wipe", "ghost_trail", "page_curl", "bulge_cut", "liquid_morph", "twirl", "kaleido_cut",
            "slit_stretch", "datamosh", "pixel_sort", "vhs_roll", "halation_burn", "luma_fade", "shatter", "pixelate", "matte_wipe",
            "flash_in", "window_reveal", "defocus_whip", "silhouette_flash", "inset_box"}           # v1.9.0
RULES = {
 "T-01": "same graphic transition twice in a row (learnings 4: one showcase per section, no back-to-back repeats)",
 "T-02": "showcase transition shorter than 0.4 s (learnings 4: showcase transitions need time; mark fast fill cuts with \"fill\": true)",
 "T-03": "showcase warp in a calm/slow section reads as a slideshow (learnings 4, 2026-11-23)",
 "T-04": "soft transition (dissolve/dip/fade) on a drop or phrase landing (playbook 6: no soft dissolves on hits)",
 "T-05": "two-shot transition out of a black slot delays the hit (learnings 4, 2026-11-22)",
 "T-06": "radial burst longer than 0.4 s hides the shot (learnings 4)",
 "P-01": "cut density above the phrase rule (learnings 3: ~1-1.3 cuts/s; short vocal hype edits up to ~3)",
 "P-02": "slot shorter than 4 frames (cut detector reads it as a glitch unless planned)",
 "P-03": "no breather: no hold >= 1.6 s in a 12 s stretch (sync-pacing: breathe after dense sections)",
 "X-01": "lots of on-screen words (learnings 6: no random floating words; text only where it means something)",
 "X-02": "song lyric on screen (learnings 6: never transcribe or show lyrics)",
 "X-03": "title/text window not fully formed 1 s before the next cut (learnings 6)",
 "C-01": "wide/letterboxed source without a crop filter -> black bars (learnings 5)",
 "C-03": "\"break\" before the end draws render_edit's closing letterbox bars (no black bars, learnings 5); set \"break_bars\": false or move break past the end (v1.9.0)",
 "F-01": "font roulette / fast flicker held > 2.5 s: hard to read and a photosensitivity risk; keep it to the held note, <= ~2 s per stretch (EDIT Reels R6, v1.9.0)",
 "C-02": "gritty texture (dust / heavy grain) without a gritty brief (learnings 5: clean pro look)",
 "M-01": "masked slot without mask QA sign-off (project rule: zoom-check face/hair/belt; solid, no holes, no ghost doubles)",
 "MO-01": "motion v2 is off: old flat path (no bridges, linear push)",
 "MO-02": "slow speed (< 0.9x) on a < 48 fps source judders; flow blending smears action (learnings 2/sync)",
 "MO-03": "camera bridge out of/into a black slot (use a hard cut + punch)",
 "MO-04": "landing cut with a travel bridge instead of a punch (hit must land on the cut)",
 "MO-05": "vertical whip/push bridge reveals the renderer's mirrored (reflect) border as a kaleidoscope smear; use a zoom that lands from > 1x or a punch-in (LUFFY 2026-12)",
 "B-01": "creator tag only in the last 4.5 s: viewers leave as the music fades; stamp it during the outro and hold it to the end (LUFFY 2026-12)",
 "S-01": "slot without a cue/why (core rule: every cut names its musical moment)"}

def probe(path):
    try:
        o = subprocess.run(["ffprobe", "-v", "error", "-select_streams", "v:0", "-show_entries", "stream=width,height,r_frame_rate", "-of", "csv=p=0", path],
                           capture_output=True, text=True, timeout=20).stdout.strip().split(",")
        w, h, r = int(o[0]), int(o[1]), o[2]; a, b = r.split("/"); return w, h, float(a) / float(b)
    except Exception: return None

def lint(E, lyrics=None, base="."):
    out = []; add = lambda lvl, rid, t, msg: out.append((lvl, rid, t, msg))
    S = sorted(E["slots"], key=lambda s: s["t"]); dur = E.get("duration", S[-1]["t"] + 2); fps = E.get("fps", 60)
    ends = [S[i + 1]["t"] if i + 1 < len(S) else dur for i in range(len(S))]
    phr = sorted(E.get("phrases", []) + E.get("cues", {}).get("extra_landings", []) + [h.get("t", h) if isinstance(h, dict) else h for h in E.get("impacts", [])])
    land = lambda t: any(abs(t - p) < 0.06 for p in phr)
    calm = []
    for sec in E.get("sections", []):
        nm = str(sec.get("name", "")).lower(); g = sec.get("gain", 1)
        if g < 0.5 or any(k in nm for k in ("intro", "calm", "outro", "break", "verse", "slow")):
            calm.append((sec.get("from", sec.get("t0", 0)), sec.get("to", sec.get("t1", 0))))
    in_calm = lambda t: any(a <= t < b for a, b in calm)
    srcfps = {}
    for k, v in E.get("sources", {}).items():
        path = v if isinstance(v, str) else v.get("file", "")
        p = path if os.path.isabs(path) else os.path.join(base, path); pr = probe(p) if os.path.exists(p) else None
        srcfps[k] = pr[2] if pr else None
        if pr and pr[0] / pr[1] > 1.9 and isinstance(v, str): add("WARN", "C-01", None, f"source {k} is {pr[0]}x{pr[1]}: add a crop vf")
    prev_tr = None
    for i, s in enumerate(S):
        t = s["t"]; D = ends[i] - t; tr = (s.get("in") or {}).get("type")
        if s.get("src") != "black" and D * fps < 4: add("WARN", "P-02", t, f"slot {i} is {D * fps:.1f} frames")
        if tr:
            f = (s.get("in") or {}).get("frames", 8)
            if tr == prev_tr and tr not in ("flash",): add("WARN", "T-01", t, f"{tr} again (slot {i})")
            if tr in SHOWCASE and f / fps < 0.4 and not land(t) and not s.get("fill"): add("WARN", "T-02", t, f"{tr} {f} frames ({f / fps:.2f} s)")
            if tr in WARPS and in_calm(t): add("WARN", "T-03", t, f"{tr} in a calm section")
            if tr in SOFT and land(t): add("WARN", "T-04", t, f"{tr} on a landing")
            if tr in TWO_SHOT and i > 0 and S[i - 1].get("src") == "black": add("ERROR", "T-05", t, f"{tr} out of black slot {i - 1}")
        prev_tr = tr
        if s.get("mask") or s.get("mseq") or s.get("bgswap") or s.get("src") == "pc":
            if not s.get("mask_qa"): add("WARN", "M-01", t, f"slot {i}: set \"mask_qa\": true after the full-res zoom check")
        sp = s.get("speed"); mn = min(x[1] for x in sp) if isinstance(sp, list) and sp and isinstance(sp[0], list) else (sp if isinstance(sp, (int, float)) else 1)
        fs = srcfps.get(s.get("src"))
        if fs and fs < 48 and (mn < 0.9 or s.get("ramp")): add("WARN", "MO-02", t, f"slot {i}: {mn}x on a {fs:.0f} fps source")
        b = s.get("bridge") or {}
        if E.get("motion") == "v2" and i > 0 and b.get("kind") not in (None, "none") and (s.get("src") == "black" or S[i - 1].get("src") == "black"):
            add("WARN", "MO-03", t, f"slot {i}: bridge {b.get('kind')} next to black")
        if E.get("motion") == "v2" and land(t) and b.get("kind") in ("push", "whip", "swing", "zoom"): add("WARN", "MO-04", t, f"slot {i}: {b.get('kind')} on a landing")
        d_ = b.get("dir"); vert = (isinstance(d_, str) and d_ in ("up", "down")) or (isinstance(d_, (list, tuple)) and len(d_) == 2 and abs(d_[1]) > abs(d_[0]))
        if b.get("kind") in ("whip", "push") and vert: add("WARN", "MO-05", t, f"slot {i}: vertical {b.get('kind')} (dir {d_})")
        tw = s.get("text_window")
        if tw and tw.get("letters") and max(tw["letters"]) + 1.0 > ends[i]: add("WARN", "X-03", t, f"'{tw.get('word')}' locks at {max(tw['letters']):.2f}, next cut {ends[i]:.2f}")
    for bu in E.get("bursts", []):
        if bu.get("kind") == "radial" and bu.get("dur", 1.0) > 0.4: add("WARN", "T-06", bu["t"], f"radial {bu.get('dur', 1.0)} s")
    # density per 8 s window and breathers
    cuts = [s["t"] for s in S[1:]]
    for w0 in [x * 4 for x in range(int(dur // 4) + 1)]:
        n = sum(1 for c in cuts if w0 <= c < w0 + 8); rate = n / 8; lim = 3.0 if dur <= 20 else 1.6
        if rate > lim: add("INFO", "P-01", w0, f"{rate:.1f} cuts/s in {w0:.0f}-{w0 + 8:.0f} s"); break
    if dur > 20:
        for w0 in range(0, int(dur - 12) + 1, 4):
            if not any(ends[i] - S[i]["t"] >= 1.6 for i in range(len(S)) if w0 <= S[i]["t"] < w0 + 12): add("INFO", "P-03", w0, f"{w0}-{w0 + 12} s"); break
    tags = [x for k in ("text", "stack", "lyrics") for x in E.get(k, []) if isinstance(x, dict) and str(x.get("word", x.get("text", ""))).strip().startswith("@") and isinstance(x.get("t", x.get("t0")), (int, float))]
    if tags and min(x.get("t", x.get("t0", 0)) for x in tags) > dur - 4.5: add("WARN", "B-01", min(x.get("t", x.get("t0", 0)) for x in tags), "tag appears only at the very end")
    words = [x.get("word", "") for k in ("lyrics", "stack") for x in E.get(k, [])] + [x.get("word", x.get("text", "")) for x in E.get("text", []) if isinstance(x, dict)]
    words += [s["text_window"]["word"] for s in S if s.get("text_window")]
    if len(words) > 12: add("INFO", "X-01", None, f"{len(words)} text items: check each has a purpose")
    if lyrics and os.path.exists(lyrics):
        lw = set(re.findall(r"[a-z']{3,}", open(lyrics, encoding="utf-8", errors="ignore").read().lower()))
        hits = sorted({w for x in words for w in re.findall(r"[a-z']{3,}", str(x).lower()) if w in lw})
        if hits: add("ERROR", "X-02", None, f"words from the lyric file on screen: {hits[:8]}")
    if E.get("break") is not None and E["break"] < dur - 0.2 and E.get("break_bars", True): add("WARN", "C-03", E["break"], "closing letterbox bars from \"break\"")
    for k in ("lyrics", "stack"):
        for x in E.get(k, []):
            if isinstance(x, dict) and x.get("fonts") and x.get("t_off") is not None and x["t_off"] - x.get("t_on", 0) > 2.5: add("WARN", "F-01", x.get("t_on"), f"'{x.get('word')}' roulette {x['t_off'] - x.get('t_on', 0):.1f} s")
    tx = E.get("texture", {})
    if (tx.get("dust", True) or tx.get("grain", 1.0) > 0.8) and not E.get("gritty"): add("INFO", "C-02", None, f"texture {tx or 'default (dust on, grain 1.0)'}")
    if E.get("motion") != "v2": add("INFO", "MO-01", None, "add \"motion\":\"v2\" (+ motion_family) for bridges and eased camera")
    miss = [i for i, s in enumerate(S) if not (s.get("cue") or s.get("why"))]
    if miss and len(miss) < len(S): add("INFO", "S-01", None, f"{len(miss)} slots without cue/why: {miss[:10]}")
    return out

if __name__ == "__main__":
    ap = argparse.ArgumentParser(); ap.add_argument("edl"); ap.add_argument("--lyrics"); ap.add_argument("--json")
    A = ap.parse_args(); E = json.load(open(A.edl)); res = lint(E, A.lyrics, os.path.dirname(os.path.abspath(A.edl)))
    order = {"ERROR": 0, "WARN": 1, "INFO": 2}; res.sort(key=lambda r: (order[r[0]], r[1], r[2] or 0))
    cnt = {k: sum(1 for r in res if r[0] == k) for k in order}
    print(f"edl_lint: {cnt['ERROR']} errors, {cnt['WARN']} warnings, {cnt['INFO']} info")
    seen = {}
    for lvl, rid, t, msg in res:
        seen[rid] = seen.get(rid, 0) + 1
        if seen[rid] <= 2: print(f"{lvl:5s} {rid:5s} {'' if t is None else f'{t:6.2f}s'} {msg}")
        elif seen[rid] == 3: print(f"      {rid}: ... more (see --json)")
    for rid in sorted(seen): print(f"  {rid}: {RULES[rid]}") if any(r[1] == rid and r[0] != 'INFO' for r in res) else None
    if A.json: json.dump([dict(level=a, rule=b, t=c, msg=d, why=RULES[b]) for a, b, c, d in res], open(A.json, "w"), indent=1)
    sys.exit(1 if cnt["ERROR"] else 0)
