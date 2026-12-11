#!/usr/bin/env python3
"""Build (or rebuild) the owned SFX bank in scripts/sfx_bank/ with earshot, once. Not needed at edit time:
fx.py reads the WAVs + index.json; earshot is only needed to run this script again or add a sound.

Usage: python build_sfx_bank.py [--only NAME,NAME] [--force]
  Renders every entry of BANK below (earshot sfx render for the bank ids, earshot make for foley), 48 kHz 24-bit,
  peak -1 dBFS, then measures each take with audio_measure.py and writes sfx_bank/index.json:
  name, file, kind (what fx.py places it as), tags, dur_s, onset_s, peak_s, attack_ms, lufs, true_peak_dbtp, source.
  Existing WAVs are kept unless --force (or --only names them).
Add a sound: append a line to BANK, run with --only <name>. Every sound earshot makes is free to use in any product
(generated audio, not a recording someone else holds rights to).

Kinds (mix_sfx placement): impact/sub_drop/glitch/shutter/foley start ON the event (onset aligned); whoosh is centred
on its peak; riser and swell END on the event (peak aligned); downlifter starts on the event.
"""
import argparse
import json
import os
import subprocess
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
OUT = os.path.join(HERE, 'sfx_bank')
sys.path.insert(0, HERE)
import audio_measure as am  # noqa: E402

# name, kind, tags, ('sfx', bank id, {dur, apex}) or ('make', id, {dur})
BANK = [
    # impacts: landings, punches, drops
    ('impact_air', 'impact', 'wide,airy,medium', ('sfx', 'pro_impact/air', {})),
    ('impact_deep', 'impact', 'heavy,dark,cinematic', ('sfx', 'pro_impact/deep', {})),
    ('impact_rumble', 'impact', 'heavy,dark,long,boss', ('sfx', 'pro_impact/rumble', {})),
    ('impact_short', 'impact', 'tight,punchy,short', ('sfx', 'pro_impact/short', {})),
    ('impact_swell', 'impact', 'swelling,cinematic', ('sfx', 'pro_impact/swell', {})),
    ('impact_classic', 'impact', 'trailer,heavy,long', ('sfx', 'impact/classic', {'dur': 2.5})),
    ('impact_metal', 'impact', 'metal,clang,heavy', ('sfx', 'impact/metal', {'dur': 2.5})),
    ('hit_punch', 'impact', 'punch,tight,short,cut', ('sfx', 'cut_hit/punch', {})),
    ('hit_kick', 'impact', 'kick,sub,short,cut', ('sfx', 'cut_hit/kick', {})),
    ('hit_sub', 'impact', 'sub,short,cut', ('sfx', 'cut_hit/sub', {})),
    ('hit_air', 'impact', 'sub,airy,cut', ('sfx', 'cut_hit/air', {})),
    # whooshes: whips, camera bridges, transitions
    ('whoosh_crisp', 'whoosh', 'fast,crisp,whip', ('sfx', 'whoosh_fast/crisp', {'dur': 0.6, 'apex': 0.3})),
    ('whoosh_heavy', 'whoosh', 'fast,heavy,whip', ('sfx', 'whoosh_fast/heavy', {'dur': 0.6, 'apex': 0.3})),
    ('whoosh_tight', 'whoosh', 'fast,tight,subtle', ('sfx', 'whoosh_fast/tight', {'dur': 0.4, 'apex': 0.2})),
    ('whoosh_whip', 'whoosh', 'fast,whip,pan', ('sfx', 'whoosh_fast/whip', {'dur': 0.5, 'apex': 0.25})),
    ('whoosh_reverse', 'whoosh', 'reverse,suck,inhale', ('sfx', 'whoosh_fast/reverse', {'dur': 0.6, 'apex': 0.3})),
    ('whoosh_big_gritty', 'whoosh', 'big,gritty,slow', ('sfx', 'pro_whoosh_big/gritty', {'dur': 1.0, 'apex': 0.5})),
    ('whoosh_big_long', 'whoosh', 'big,long,slow', ('sfx', 'pro_whoosh_big/long', {'dur': 1.2, 'apex': 0.6})),
    ('whoosh_big_windy', 'whoosh', 'big,wind,airy', ('sfx', 'pro_whoosh_big/windy', {'dur': 1.0, 'apex': 0.5})),
    ('whoosh_cape', 'whoosh', 'cloth,cape,big', ('sfx', 'whoosh_big/cape', {'dur': 1.2, 'apex': 0.6})),
    ('swish_blade', 'whoosh', 'blade,sword,sharp,short', ('sfx', 'swish/blade', {'dur': 0.36, 'apex': 0.18})),
    ('swish_zing', 'whoosh', 'zing,sharp,metal', ('sfx', 'swish/zing', {'dur': 0.5, 'apex': 0.25})),
    # risers: builds into a landing (end on the event)
    ('riser_air_gate', 'riser', 'gated,airy,short', ('sfx', 'pro_riser/air_gate', {})),
    ('riser_roll', 'riser', 'roll,snare,short', ('sfx', 'pro_riser/roll', {})),
    ('riser_build', 'riser', 'build,medium', ('sfx', 'riser/build', {})),
    ('riser_rush', 'riser', 'rush,noise,medium', ('sfx', 'riser/rush', {})),
    ('riser_tension', 'riser', 'tension,tonal,long', ('sfx', 'riser/tension', {})),
    ('riser_snatch', 'riser', 'snatch,short,suck', ('sfx', 'riser/snatch', {})),
    # glitches: kick rolls, datamosh, frame locks
    ('glitch_standard', 'glitch', 'digital,medium', ('sfx', 'pro_glitch/standard', {})),
    ('glitch_fastroll', 'glitch', 'roll,fast,stutter', ('sfx', 'pro_glitch/fastroll', {})),
    ('glitch_crunchy', 'glitch', 'crunchy,distorted', ('sfx', 'pro_glitch/crunchy', {})),
    ('glitch_framelock', 'glitch', 'framelock,freeze', ('sfx', 'pro_glitch/framelock', {})),
    ('glitch_hit', 'glitch', 'hit,short', ('sfx', 'glitch/hit', {})),
    ('glitch_stutter', 'glitch', 'stutter,roll', ('sfx', 'glitch/stutter', {})),
    # drops, falls, swells
    ('sub_drop_ref', 'sub_drop', 'sub,808,drop', ('sfx', 'pro_sub_drop/ref', {})),
    ('sub_drop_quick', 'sub_drop', 'sub,short,drop', ('sfx', 'pro_sub_drop/quick', {})),
    ('sub_drop_808', 'sub_drop', '808,long,drop', ('sfx', 'sub_drop/808', {})),
    ('downlifter_air', 'downlifter', 'fall,airy,exit', ('sfx', 'downlifter/air_fall', {})),
    ('downlifter_tape', 'downlifter', 'tape,stop,fall', ('sfx', 'downlifter/tape', {})),
    ('swell_cymbal', 'swell', 'reverse,cymbal', ('sfx', 'reverse_swell/cymbal', {})),
    ('swell_short', 'swell', 'reverse,short', ('sfx', 'reverse_swell/short', {})),
    ('shutter_snap', 'shutter', 'camera,flash,click', ('sfx', 'shutter/snap', {})),
    # foley (earshot make: models learned from public-domain recordings)
    ('sword_draw', 'foley', 'sword,metal,draw', ('make', 'sword/draw', {})),
    ('sword_swing', 'foley', 'sword,swing,air', ('make', 'sword/swing', {})),
    ('cloth_rustle', 'foley', 'cloth,fabric,move', ('make', 'cloth/rustle', {})),
    ('cloth_flap', 'foley', 'cloth,flag,wind', ('make', 'whoosh/cloth', {})),
    ('footstep_wood', 'foley', 'footstep,wood', ('make', 'step/floorboard', {})),
    ('crowd_cheer', 'foley', 'crowd,cheer,long', ('make', 'crowd/cheer', {})),
    ('wind_open', 'foley', 'wind,ambience,long', ('make', 'wind/open', {'dur': 6.0})),
    ('glass_break', 'foley', 'glass,shatter,break', ('make', 'glass/break', {})),
    ('punch_crit', 'foley', 'punch,heavy,crack', ('make', 'hit/crit', {})),
    ('thunder_crack', 'foley', 'thunder,crack,long', ('make', 'thunder/crack', {})),
    ('heartbeat', 'foley', 'heart,pulse,tension', ('make', 'heart/beat', {})),
    ('explosion_big', 'foley', 'explosion,boom,long', ('make', 'explosion/big', {})),
]


def render(name, src, force):
    path = os.path.join(OUT, name + '.wav')
    if os.path.exists(path) and not force:
        return path, 'kept'
    tool, sid, kw = src
    if tool == 'sfx':
        cmd = [sys.executable, '-m', 'earshot', 'sfx', 'render', sid, '-o', path, '--peak', '-1', '--sr', '48000']
        for k in ('dur', 'apex'):
            if k in kw:
                cmd += [f'--{k}', str(kw[k])]
    else:
        cmd = [sys.executable, '-m', 'earshot', 'make', '--sound', sid, '-o', path, '--no-loop']
        if 'dur' in kw:
            cmd += ['--dur', str(kw['dur'])]
    p = subprocess.run(cmd, capture_output=True, text=True)
    if p.returncode != 0 or not os.path.exists(path):
        raise RuntimeError(f'{name}: earshot failed: {(p.stderr or p.stdout).strip()[-300:]}')
    return path, 'rendered'


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('--only', help='comma-separated names to (re)render')
    ap.add_argument('--force', action='store_true')
    a = ap.parse_args()
    os.makedirs(OUT, exist_ok=True)
    only = set(a.only.split(',')) if a.only else None
    idx_path = os.path.join(OUT, 'index.json')
    old = {e['name']: e for e in json.load(open(idx_path, encoding='utf-8'))['sounds']} if os.path.exists(idx_path) else {}
    rows, fails = [], []
    for name, kind, tags, src in BANK:
        if only and name not in only:
            if name in old:
                rows.append(old[name])
            continue
        try:
            path, how = render(name, src, a.force or bool(only))
        except Exception as e:  # noqa: BLE001
            fails.append(str(e))
            continue
        r = am.measure(path, light=True)
        x = am.load(path)
        e10 = am.smooth_env(x.mean(axis=1), 10)
        onset = float((e10 >= e10.max() * 10 ** (-40 / 20)).argmax()) / 1000  # first ms within 40 dB of the peak
        rows.append({'name': name, 'file': name + '.wav', 'kind': kind, 'tags': tags.split(','),
                     'dur_s': r['duration'], 'onset_s': round(onset, 3), 'peak_s': r.get('peak_at'),
                     'attack_ms': r.get('attack_ms'), 'lufs': r.get('lufs'), 'true_peak_dbtp': r.get('true_peak_dbtp'),
                     'source': f'earshot {src[0]} {src[1]}' + (f' {src[2]}' if src[2] else '')})
        print(f'{how:8} {name:20} {r["duration"]:.2f} s  peak {r.get("peak_at")} s  {r.get("lufs")} LUFS')
    rows.sort(key=lambda e: [n for n, *_ in BANK].index(e['name']) if e['name'] in [n for n, *_ in BANK] else 999)
    idx = {'about': 'Owned SFX bank for Video Edit Lab, rendered once with earshot (generated audio, free to use). '
                    'fx.py mix_sfx(bank=...) picks by kind + tags; the 4 synth SFX stay the fallback. '
                    'Rebuild/add: build_sfx_bank.py.',
           'sr': 48000, 'peak_dbfs': -1, 'sounds': rows}
    with open(idx_path, 'w', encoding='utf-8') as fh:
        json.dump(idx, fh, indent=1)
    print(f'{len(rows)} sounds in {idx_path}' + (f'; {len(fails)} failed:\n' + '\n'.join(fails) if fails else ''))
    return 1 if fails else 0


if __name__ == '__main__':
    sys.exit(main())
