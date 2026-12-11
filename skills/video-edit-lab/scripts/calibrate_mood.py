#!/usr/bin/env python3
"""Re-calibrate music_mood.py's texture/mood thresholds against earshot's models (run rarely; the edit pipeline never
needs it). Needs earshot with the listen extra (torch, transformers, librosa: ~2.2 GB of models on first use).

Usage:
  python calibrate_mood.py collect TRACK [TRACK ...] --out calib/ [--max-dur 120]
      per track: music_mood.py phrases (4 s windows) + per phrase: AudioSet (AST) probabilities of music classes and
      CLAP z-scores of texture descriptions -> calib/rows.json (one row per phrase, features + model scores)
  python calibrate_mood.py analyse calib/ [--min-pos 8]
      per music_mood rule: agreement (balanced accuracy) of the CURRENT threshold with the model reference, and the
      best threshold on the same data -> calib/report.md + calib/report.json. Changes nothing: you decide, then edit
      the T dict at the top of music_mood.py and note it in learnings section 1.

The model reference is a second opinion, not ground truth: AST hears <= 8 kHz in 10 s windows (a 4 s phrase is padded),
and earshot marks music descriptions in its CLAP vocabulary as unvalidated. Only move a threshold when the gain is
clear (>= 0.10 balanced accuracy), the rule has >= --min-pos positives from >= 3 tracks, and the new value still reads
right by ear on a track you know.
"""
import re, unicodedata
import argparse
import json
import os
import subprocess
import sys

import numpy as np

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)

# music_mood rule -> (feature, direction, current threshold, model reference: ('ast', [labels], top-k rank) or ('clap', query, z))
RULES = {
    'sub-heavy':        ('low_share', '>=', 0.45, ('clap', 'heavy sub bass, 808 bass', 2.0)),
    'no bass':          ('low_share', '<', 0.05, ('clapneg', 'heavy sub bass, 808 bass', 0.0)),
    'bright hats/air':  ('air_share', '>=', 0.015, ('ast', ['Hi-hat', 'Cymbal'], 10)),
    'dark/warm tone':   ('brightness_hz', '<', 1500, ('clap', 'dark warm muffled music', 2.0)),
    'bright tone':      ('brightness_hz', '>', 3000, ('clap', 'bright crisp shimmering music', 2.0)),
    'vocals (mid-led)': ('mid_share', '>=', 0.7, ('ast', ['Singing', 'Female singing', 'Male singing', 'Speech', 'Rapping', 'Vocal music', 'Choir'], 10)),
    'percussive':       ('sustain', '<=', None, ('ast', ['Drum', 'Drum kit', 'Drum machine', 'Snare drum', 'Bass drum'], 10)),
    'sustained/pad':    ('sustain', '>=', 0.75, ('ast', ['Ambient music', 'Synthesizer', 'Orchestra', 'Piano'], 10)),
    'near-silent':      ('loud_db', '<', -22, ('ast', ['Silence'], 10)),
    'busy':             ('onsets_per_s', '>=', 7, ('clap', 'busy fast dense drums', 2.0)),
    'sparse':           ('onsets_per_s', '<=', 2.5, ('clap', 'sparse slow minimal music', 2.0)),
    'rising':           ('riser_slope', '>', 1.0, ('clap', 'rising build-up riser before a drop', 2.0)),
    'high arousal':     ('arousal', '>=', 0.55, ('ast_diff', (['Exciting music', 'Angry music'], ['Tender music', 'Sad music']), 0.0)),
}
AST_LABELS = sorted({l for _, _, _, r in RULES.values() if r[0] == 'ast' for l in r[1]} |
                    {'Exciting music', 'Angry music', 'Tender music', 'Sad music', 'Happy music', 'Scary music'})
CLAP_QUERIES = sorted({r[1] for _, _, _, r in RULES.values() if r[0] in ('clap', 'clapneg')})


def collect(a):
    import audio_measure as am
    from earshot import vocab
    from earshot.models import ast as ast_mod
    os.makedirs(a.out, exist_ok=True)
    t = ast_mod.get()
    v = vocab.get()
    rows = []
    for path in a.tracks:
        name = re.sub(r'[^A-Za-z0-9]+', '-', unicodedata.normalize('NFKD', os.path.splitext(os.path.basename(path))[0]).encode('ascii', 'ignore').decode()).strip('-').lower()[:40] or 'track'   # v1.9.0: safe folder names (spaces/brackets/#/accents broke the .plugin zip)
        md = os.path.join(a.out, 'mood', name)
        cmd = [sys.executable, os.path.join(HERE, 'music_mood.py'), path, '--out', md] + (
            ['--dur', str(a.max_dur)] if a.max_dur else [])
        subprocess.run(cmd, check=True, stdout=subprocess.DEVNULL)
        mood = json.load(open(os.path.join(md, 'music_mood.json')))
        x = am.load(path, None, a.max_dur).mean(axis=1)
        segs = [x[int(p['start'] * am.SR): int(p['end'] * am.SR)] for p in mood['phrases']]
        n_ast = int(10.24 * am.SR)  # AST reads 10.24 s windows: repeat the phrase instead of padding it with silence
        P = t.probs([np.tile(s, int(np.ceil(n_ast / max(1, len(s)))))[:n_ast] for s in segs])
        from earshot.models import clap as clap_mod
        A = clap_mod.get().embed_audio(segs)
        A = A / (np.linalg.norm(A, axis=1, keepdims=True) + 1e-9)
        S = v.scores(A, CLAP_QUERIES)
        for i, p in enumerate(mood['phrases']):
            r = dict(track=name, **{k: p[k] for k in p if k not in ('texture', 'mood', 'suggest')},
                     texture=p['texture'], mood=p['mood'])
            r['ast'] = {l: round(float(t.prob_of(P[i], l)), 4) for l in AST_LABELS}
            order = np.argsort(-P[i])
            r['ast_rank'] = {l: int(np.nonzero(order == t.index[l])[0][0]) + 1 for l in AST_LABELS}
            r['clap_z'] = {s['query']: s['z'] for s in S[i]}
            rows.append(r)
        print(f'{name}: {len(mood["phrases"])} phrases, mood {mood["mood_candidates"]}, key {mood["key"]}')
    with open(os.path.join(a.out, 'rows.json'), 'w', encoding='utf-8') as fh:
        json.dump(rows, fh, indent=0)
    print(f'{len(rows)} phrases from {len(a.tracks)} tracks -> {a.out}/rows.json')


def _ref(r, ref):
    kind, what, th = ref
    if kind == 'ast':
        return min(r['ast_rank'][l] for l in what) <= th   # in the phrase's top-k of 527 AudioSet classes
    if kind == 'ast_diff':
        hi, lo = what
        return sum(r['ast'][l] for l in hi) - sum(r['ast'][l] for l in lo) > th
    if kind == 'clap':
        return r['clap_z'][what] >= th
    if kind == 'clapneg':
        return r['clap_z'][what] < th
    raise ValueError(kind)


def _bacc(pred, ref):
    pred, ref = np.asarray(pred, bool), np.asarray(ref, bool)
    tpr = (pred & ref).sum() / max(1, ref.sum())
    tnr = (~pred & ~ref).sum() / max(1, (~ref).sum())
    return 0.5 * (tpr + tnr)


def analyse(a):
    rows = json.load(open(os.path.join(a.folder, 'rows.json'), encoding='utf-8'))
    sus_med = {}
    for tr in {r['track'] for r in rows}:
        sus_med[tr] = float(np.median([r['sustain'] for r in rows if r['track'] == tr]))
    out, md = {}, ['# music_mood calibration vs earshot models', '',
                   f'{len(rows)} phrases, {len(sus_med)} tracks. Balanced accuracy (0.5 = chance) of each rule against '
                   'the model reference; best = best threshold on this data (in-sample: treat small gains as noise).', '',
                   '| Rule | Feature | Current | BA now | Best | BA best | Ref positives (tracks) | Move? |',
                   '|---|---|---|---|---|---|---|---|']
    for rule, (feat, op, cur, ref) in RULES.items():
        if rule == 'percussive':  # relative rule: sustain <= track median - 0.06
            vals = np.array([r['sustain'] - sus_med[r['track']] for r in rows]); cur_ = -0.06
        else:
            vals = np.array([r[feat] for r in rows], float); cur_ = cur
        y = np.array([_ref(r, ref) for r in rows])
        npos, ntr = int(y.sum()), len({r['track'] for r, yy in zip(rows, y) if yy})
        f = (lambda th: vals >= th) if op in ('>=', '>') else (lambda th: vals <= th)
        now = _bacc(f(cur_), y) if npos and npos < len(y) else float('nan')
        cands = np.unique(np.percentile(vals, np.linspace(2, 98, 97)))
        scores = [(_bacc(f(c), y), c) for c in cands] if npos and npos < len(y) else []
        best_ba, best = max(scores) if scores else (float('nan'), cur_)
        move = bool(scores and best_ba - now >= 0.10 and npos >= a.min_pos and ntr >= 3)
        out[rule] = dict(feature=feat, op=op, current=cur_, ba_now=round(float(now), 3), best=round(float(best), 4),
                         ba_best=round(float(best_ba), 3), ref_pos=npos, ref_tracks=ntr, move=move,
                         reference=list(ref) if not isinstance(ref[1], tuple) else [ref[0], list(map(list, ref[1])), ref[2]])
        md.append(f'| {rule} | {feat} {op} | {cur_:g} | {now:.2f} | {best:.4g} | {best_ba:.2f} | {npos} ({ntr}) | '
                  f'{"**yes**" if move else "no"} |')
    with open(os.path.join(a.folder, 'report.json'), 'w', encoding='utf-8') as fh:
        json.dump(out, fh, indent=1)
    open(os.path.join(a.folder, 'report.md'), 'w', encoding='utf-8').write('\n'.join(md) + '\n')
    print('\n'.join(md))


def main():
    ap = argparse.ArgumentParser(description=__doc__.split('\n')[0])
    sub = ap.add_subparsers(dest='cmd', required=True)
    c = sub.add_parser('collect'); c.add_argument('tracks', nargs='+'); c.add_argument('--out', default='calib')
    c.add_argument('--max-dur', type=float, default=120)
    n = sub.add_parser('analyse'); n.add_argument('folder'); n.add_argument('--min-pos', type=int, default=8)
    a = ap.parse_args()
    collect(a) if a.cmd == 'collect' else analyse(a)


if __name__ == '__main__':
    main()
