#!/usr/bin/env python3
"""Build Vishnu/mukundamala.html from the Vignanam text (vignanam_mukundamala_source.json) and _mukundamala_verses.py.

The Devanagari and Telugu lines are Vignanam's text, cut where the IAST lines in _mukundamala_verses.py
break; the build stops if the IAST spells any verse differently from the Devanagari.
"""
import html
import json
import os
import re
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.expanduser('~/code/sloka_words/tools'))
from build_deck import iast_to_deva, deva_to_telugu  # noqa: E402
from _mukundamala_verses import VERSES  # noqa: E402

CLASSES = {'ङ': 'कखगघ', 'ञ': 'चछजझ', 'ण': 'टठडढ', 'न': 'तथदध', 'म': 'पफबभ'}
TE = {chr(ord(k) + 0x300): ''.join(chr(ord(c) + 0x300) for c in v) for k, v in CLASSES.items()}
DEVA_DIGITS = str.maketrans('0123456789', '०१२३४५६७८९')


def units(s, deva):
    """Letters of s with their end offsets; a nasal before a stop of its class counts as an anusvara."""
    classes, virama, anusvara = (CLASSES, '्', 'ं') if deva else (TE, '్', 'ం')
    out, i = [], 0
    while i < len(s):
        ch = s[i]
        nxt = s[i + 2:].lstrip()[:1]
        if ch in classes and s[i + 1:i + 2] == virama and nxt and nxt in classes[ch]:
            out.append((anusvara, i + 2))
            i += 2
            continue
        if ch in 'మम' and s[i + 1:i + 2] == virama and not s[i + 2:i + 3].strip():
            out.append((anusvara, i + 2))
            i += 2
            continue
        if not (ch.isspace() or ch in '-।॥|' or ch.isdigit()):
            out.append(({'ळ': 'ल', 'ళ': 'ల'}.get(ch, ch), i + 1))
        i += 1
    return out


def clean(text):
    text = re.sub(r'-\s+-[ऽఽ]{2}', '', text)
    text = re.sub(r'-\s+-', '', text)
    return re.sub(r'\s+', ' ', text.replace('।', ' ')).strip()


def cut(source, iast_lines, deva, n):
    """Cut the Vignanam text into lines with the same letters as the IAST lines."""
    src = units(source, deva)
    lines, at = [], 0
    mines = []
    for line in iast_lines:
        # A vowel meeting a vowel across a space (bhṛtya iti) stays two vowels.
        hiatus = re.sub(r'(?<=[aāiīuūṛeo]) (?=[aāiīuūṛeo])|(?<=[kgcjṭḍtdpb]) (?=h)', '\x01', line)
        mine = iast_to_deva(re.sub(r"[\s\-|]", '', hiatus)).replace('\x01', '')
        mines.append(deva_to_telugu(mine) if not deva else mine)
    for i, mine in enumerate(mines):
        # A nasal ending the line can meet a stop starting the next one.
        after = mines[i + 1][:1] if i + 1 < len(mines) else ''
        want = [u for u, end in units(mine + ' ' + after, deva) if end <= len(mine)]
        got = [u for u, _ in src[at:at + len(want)]]
        if got != want:
            k = next((j for j, (a, b) in enumerate(zip(got, want)) if a != b), min(len(got), len(want)))
            raise SystemExit(f"verse {n}: {'deva' if deva else 'te'} differs at {''.join(want[:k])}|"
                             f" source {''.join(got[k:k + 8])!r} vs IAST {''.join(want[k:k + 8])!r}")
        start = src[at - 1][1] if at else 0
        at += len(want)
        lines.append(source[start:src[at - 1][1]].strip())
    if at != len(src):
        raise SystemExit(f"verse {n}: source has extra text {source[src[at][1] - 1:]!r}")
    return lines


def nasals(line):
    """वंदे -> वन्दे: an anusvara inside a word before a stop becomes that stop's nasal."""
    for nasal, stops in CLASSES.items():
        line = re.sub(f'ं(?=[{stops}])', nasal + '्', line)
    return line


def endings(count, n):
    num = '' if n == 0 else str(n)
    final_deva = f' ॥ {num.translate(DEVA_DIGITS)}॥' if num else ' ॥'
    final_te = f' ॥ {num} ॥' if num else ' ॥'
    final_iast = f' || {num} ||' if num else ' ||'
    mid = [''] * (count // 2 - 1)
    return ([*mid, ' ।', *mid, final_deva], [*mid, ' ।', *mid, final_te], [*mid, ' |', *mid, final_iast])


def joined(lines, ends):
    return '<br>\n'.join(html.escape(l + ('' if l.endswith('-') else e), quote=False) for l, e in zip(lines, ends))


def box(n, verse, src):
    title, iast, words, te_meaning, en_meaning = verse
    deva = [nasals(l) for l in cut(clean(src['deva'][n]), iast, True, n)]
    te = cut(clean(src['te'][n]), iast, False, n)
    for script in (deva, te):
        for i, line in enumerate(iast):
            if line.endswith('-'):
                script[i] += '-'
    d_end, t_end, i_end = endings(len(iast), n)
    e = lambda s: html.escape(s, quote=False)
    return f'''    <div class="verse-box">
        <strong>{e(title)}</strong>
        <div class="scripts">
            <div class="sanskrit">{joined(deva, d_end)}</div>
            <div class="telugu">{joined(te, t_end)}</div>
        </div>
        <div class="english">{joined(iast, i_end)}</div>
        <div class="word-meaning"><strong>Words:</strong> {e(words)}.</div>
        <div class="telugu-meaning"><strong>తెలుగు భావం:</strong> {e(te_meaning)}</div>
        <div class="full-meaning"><strong>Meaning:</strong> {e(en_meaning)}</div>
    </div>
'''


HEAD = '''<!DOCTYPE html>
<html lang="en">
<head>
    <meta charset="UTF-8">
    <meta name="viewport" content="width=device-width, initial-scale=1.0">
    <title>Mukundamala - Multilingual with Meaning</title>
    <style>
        body {
            font-family: 'Segoe UI', Tahoma, Geneva, Verdana, sans-serif;
            line-height: 1.4;
            max-width: 900px;
            margin: 0 auto;
            padding: 20px;
            color: #333;
        }
        h1 {
            text-align: center;
            color: #1a5276;
            border-bottom: 2px solid #1a5276;
            padding-bottom: 10px;
        }
        h2 {
            background-color: #eaf2f8;
            padding: 10px;
            border-left: 5px solid #1a5276;
            margin-top: 30px;
        }
        .verse-box {
            border: 1px solid #ddd;
            border-radius: 8px;
            padding: 15px;
            margin-bottom: 15px;
            background-color: #fff;
            page-break-inside: avoid;
        }
        .scripts {
            display: grid;
            grid-template-columns: 1fr 1fr;
            gap: 20px;
            margin-bottom: 10px;
            border-bottom: 1px dashed #eee;
            padding-bottom: 10px;
        }
        .sanskrit { font-size: 1em; color: #1a5276; font-weight: bold; }
        .telugu   { font-size: 1em; color: #2980b9; font-weight: bold; }
        .english  { font-style: italic; font-weight: bold; color: #2c3e50; margin-bottom: 5px; font-size: 0.95em; }
        .word-meaning { font-size: 0.9em; color: #555; margin-bottom: 5px; }
        .telugu-meaning { background-color: #f0f7fc; padding: 8px; border-left: 3px solid #2980b9; font-size: 0.95em; margin-bottom: 6px; }
        .full-meaning { background-color: #f9f9f9; padding: 8px; border-left: 3px solid #27ae60; font-size: 0.9em; }
        .author-note { text-align: center; color: #777; font-style: italic; margin-bottom: 20px; }
        .summary { background: #f7fafc; padding: 12px 16px; border-radius: 8px; margin-bottom: 20px; font-size: 0.95em; }
        .toc { background: #f7fafc; padding: 12px 16px; border-radius: 8px; margin-bottom: 24px; font-size: 0.95em; }
        .toc a { color: #1a5276; margin-right: 12px; }
        @media (max-width: 700px) {
            .scripts { grid-template-columns: 1fr; gap: 8px; }
        }
        @media print {
            body { max-width: 100%; padding: 0; }
            .verse-box { border: 1px solid #ccc; }
        }
    </style>
</head>
<body>
    <h1>Mukundamālā Stotram</h1>
    <p style="text-align: center;">मुकुन्दमाला स्तोत्रम् · ముకుందమాలా స్తోత్రం — Complete in Sanskrit, Telugu, English with Meaning.</p>
    <p class="author-note">By King Kulaśekhara Āḻvār. A dhyāna śloka and 40 verses.</p>
    <div class="summary">
        Kulaśekhara, a king of the Cēra country (Kerala) and one of the twelve Āḻvārs, wrote this
        garland of verses to Mukunda — Kṛṣṇa, the giver of liberation. He asks for no wealth, heaven
        or even release, only never to forget the Lord's feet in any birth; he calls on his mind,
        tongue and senses to turn to Nārāyaṇa, and offers the Lord's name as the one medicine for
        the disease of birth and death.
    </div>
    <div class="toc">
        <a href="#dhyanam">Dhyāna Śloka</a>
        <a href="#stotram">Stotram (40 Verses)</a>
    </div>
    <h2 id="dhyanam">Dhyāna Śloka</h2>
    <p class="author-note">Text as in the <a href="https://vignanam.org/telugu/mukunda-mala-stotram.html" target="_blank" rel="noopener">Vignanam</a> pāṭha; other editions differ in the number and order of verses.</p>
'''

FOOT = '''    <p class="author-note" style="margin-top:40px;">॥ इति कुलशेखरप्रणीता मुकुन्दमाला ॥<br>
    ॥ ఇతి కులశేఖరప్రణీతా ముకుందమాలా ॥<br>
    Thus ends the Mukundamālā composed by Kulaśekhara.</p>
</body>
</html>
'''


def main():
    src = json.load(open(os.path.join(HERE, 'vignanam_mukundamala_source.json'), encoding='utf-8'))
    assert len(src['deva']) == len(src['te']) == len(VERSES) == 41
    parts = [HEAD, box(0, VERSES[0], src), '    <h2 id="stotram">Stotram — The Forty Verses</h2>\n']
    parts += [box(n, VERSES[n], src) for n in range(1, len(VERSES))]
    parts.append(FOOT)
    out = sys.argv[1] if len(sys.argv) > 1 else os.path.join(HERE, 'mukundamala.html')
    open(out, 'w', encoding='utf-8').write(''.join(parts))
    print('wrote', out)


if __name__ == '__main__':
    main()
