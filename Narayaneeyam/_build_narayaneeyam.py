#!/usr/bin/env python3
"""Build the Nārāyaṇīyam pages (dashaka_NNN.html and index.html) from Vignanam's text.

vignanam_narayaneeyam_source.json holds each daśaka's verses as flat Devanagari strings. A daśaka
with a _verses_dNNN.py file gets hand-written IAST and meanings: its Devanagari is cut where those
IAST lines break, and the build stops if the IAST spells a verse differently. Other daśakas are
text only, with each half-verse split into two quarters by counting syllables.
"""
import html
import importlib
import json
import os
import re
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.expanduser('~/code/sloka_words/tools'))
sys.path.insert(0, os.path.join(HERE, '..', 'Vishnu'))
from build_deck import deva_to_telugu  # noqa: E402
from _build_mukundamala import cut, nasals, endings, joined  # noqa: E402
from _titles_en import TITLES_EN  # noqa: E402

VOWELS = {'अ': 'a', 'आ': 'ā', 'इ': 'i', 'ई': 'ī', 'उ': 'u', 'ऊ': 'ū', 'ऋ': 'ṛ', 'ॠ': 'ṝ', 'ऌ': 'ḷ',
          'ए': 'e', 'ऐ': 'ai', 'ओ': 'o', 'औ': 'au'}
SIGNS = {'ा': 'ā', 'ि': 'i', 'ी': 'ī', 'ु': 'u', 'ू': 'ū', 'ृ': 'ṛ', 'ॄ': 'ṝ', 'ॢ': 'ḷ',
         'े': 'e', 'ै': 'ai', 'ो': 'o', 'ौ': 'au'}
CONS = dict(zip('कखगघङचछजझञटठडढणतथदधनपफबभमयरलवशषसहळ',
                'k kh g gh ṅ c ch j jh ñ ṭ ṭh ḍ ḍh ṇ t th d dh n p ph b bh m y r l v ś ṣ s h ḷ'.split()))
MARKS = {'ं': 'ṃ', 'ः': 'ḥ', 'ँ': 'm̐', 'ऽ': '’', 'ॐ': 'oṃ'}
LONG = set('ाीूॄेैोौआईऊॠएऐओऔ')
BREAK = '\x02'
# Daśakas, or (daśaka, verse) pairs, in gīti, a moraic metre: each half-verse is 12 + 18 morae.
GITI = {44, 57, 66, (80, 5)}
# Typos in the Vignanam text, by (daśaka, verse).
FIXES = {
    (1, 1): [('ब्रह्म तत्वं', 'ब्रह्म तत्त्वं')],
    (1, 3): [('स्वच्छ्त्वा', 'स्वच्छत्वा')],
    (2, 3): [('यत्त्त्रै', 'यत्त्रै')],
    (4, 11): [('वलर्क्ष', 'वलक्ष')],
    (5, 5): [('निष्पाद्कः', 'निष्पादकः')],
    (6, 4): [('नेत्रै', 'नेत्रे')],
    (7, 5): [('जना- तत्ते', 'जना- स्तत्ते')],
    (9, 2): [('स्विदिदम्बुजं', 'स्विदिदमम्बुजं')],
    (9, 3): [('सम्भ्वे', 'सम्भवे')],
    (9, 6): [('कमलजन्मे', 'कमलजन्मने')],
    (10, 7): [('तत्राङिगराः', 'तत्राङ्गिराः')],
    (10, 9): [('श्रितोभूत्', 'श्रितोऽभूत्')],
    (10, 10): [('स्रीपुंस', 'स्त्रीपुंस')],
    (11, 3): [('भवद्दिद्दृक्षून्', 'भवद्दिदृक्षून्')],
    (12, 2): [('स्वयम्भूः - रम्भो', 'स्वयम्भू- रम्भो')],
    (12, 4): [('भोयोऽथ', 'भूयोऽथ')],
    (12, 7): [('स्तोतृन्', 'स्तोतॄन्')],
    (15, 8): [('कपिल्तनु', 'कपिलतनु')],
    (20, 3): [('ॠषभा', 'ऋषभा')],
    (21, 7): [('बिज्ञनुत', 'विज्ञनुत')],
    (24, 1): [('प्रतिज्ञमातेने', 'प्रतिज्ञामातेने')],
    (24, 7): [('गिरीन्द्रवक्षिप्तो', 'गिरीन्द्रावक्षिप्तो')],
    (26, 3): [('दग्धाम्भो', 'दुग्धाम्भो')],
    (26, 5): [('बर्तमानः', 'वर्तमानः')],
    (27, 1): [('दर्वासा', 'दुर्वासा')],
    (31, 9): [('प्रह्लाद्स्तं', 'प्रह्लादस्तं')],
    (36, 10): [('पितृन्', 'पितॄन्')],
    (38, 5): [('॥ आनन्दवाष्प', '। आनन्दवाष्प')],
    (41, 1): [('गतस्वाम्', 'गतस्त्वाम्')],
    (44, 2): [('वृन्दिष्टं', 'वृन्दिष्ठं')],
    (45, 11): [('शाखाग्रे विधुं', 'शाखाग्रेऽथ विधुं'), ('फलमित्य्म्बां', 'फलमित्यम्बां'), ('ते कर्मगात्', 'ते करमगात्')],
    (47, 5): [('त्वमवीक्ष्य', 'त्वामवीक्ष्य')],
    (48, 5): [('इतीरेतौ', 'इतीरितौ')],
    (48, 8): [('भव्दङ्घ्रि', 'भवदङ्घ्रि')],
    (50, 7): [('विस्मृतं', 'विस्तृतं')],
    (54, 6): [('श्रीकटक्षैः', 'श्रीकटाक्षैः')],
    (55, 2): [('तरङ्ग्गणे', 'तरङ्गगणे')],
    (61, 9): [('भर्तृनपि', 'भर्तॄनपि')],
    (62, 9): [('बिभ्राण;', 'बिभ्राणः'), ('द्यैविंहसितो', 'द्यैर्विहसितो')],
    (64, 8): [('॥ निरीक्ष्य', 'निरीक्ष्य')],
    (67, 2): [('गोविन्द् ', 'गोविन्द ')],
    (69, 6): [('॥ काचिदा', 'काचिदा')],
    (70, 1): [('पुरमम्बिकामितु', 'पुरमम्बिकाकमितु')],
    (70, 2): [('वैद्यधरीम्', 'वैद्याधरीम्')],
    (71, 5): [('तद् वृद्धि', 'तद्वृद्धि')],
    (72, 4): [('क्वनु', 'क्व नु')],
    (74, 2): [('सुभगाः त्वन्', 'सुभगास्त्वन्'), ('भवत् दृष्टिवत्', 'भवद्दृष्टिवत्')],
    (74, 5): [('पथिपुनर्', 'पथि पुनर्')],
    (75, 5): [('गोपेशु', 'गोपेषु')],
    (75, 8): [('कंस संवार्य', 'कंसः संवार्य'), ('पितृंस्ता', 'पितॄंस्ता')],
    (75, 10): [('तद्भ्रातृनष्ट', 'तद्भ्रातॄनष्ट')],
    (76, 3): [('प्रातर्द्दृष्ट्वा', 'प्रातर्दृष्ट्वा')],
    (76, 9): [('ररमदयं', 'ररमयदयं')],
    (76, 11): [('एवं भक्ति सकल', 'एवं भक्तिः सकल')],
    (77, 3): [('वदेत् बुध', 'वदेद्बुध')],
    (77, 4): [('विद्बबभौ', 'विद्बभौ')],
    (77, 5): [('धृतराष्ट्र्चेष्टाम्', 'धृतराष्ट्रचेष्टाम्')],
    (77, 9): [('तत्राऽथ', 'तत्राथ')],
    (78, 8): [('सुतनोरतनोत् भृशं', 'सुतनोरतनोद्भृशं')],
    (79, 3): [('निरगमत् भवद', 'निरगमद्भवद')],
    (79, 7): [('क्वनु', 'क्व नु')],
    (80, 5): [('बुध्वाऽथ', 'बुद्ध्वाऽथ')],
    (80, 6): [('ब्रीलालोलो', 'व्रीलालोलो')],
    (81, 1): [('सशक्रप्रस्थं', 'शक्रप्रस्थं')],
    (81, 4): [('बध्वा सप्तापि', 'बद्ध्वा सप्तापि')],
    (81, 7): [('रथाङ्गेन छित्वा', 'रथाङ्गेन च्छित्वा')],
    (83, 6): [('बाण्ररणा', 'बाणरणा')],
    (84, 6): [('कृतपरिरम्भणेत्वयि', 'कृतपरिरम्भणे त्वयि')],
    (84, 9): [('शुभान्तरैः रि', 'शुभान्तरैरि')],
    (84, 10): [('भेजु ः', 'भेजुः')],
    (85, 4): [('राजयुद्ध्वा', 'राजयुध्वा')],
    (85, 5): [('बिटप', 'विटप'), ('जररस्सुतं', 'जरसस्सुतं')],
    (85, 9): [('भिमुखस्यविद्वेषिण', 'भिमुखस्य विद्वेषिण')],
    (86, 1): [('कुरुंस्त्वत्', 'कुरूंस्त्वत्')],
    (86, 8): [('तत्रे त्रापि', 'तत्रे तत्रापि')],
    (86, 9): [('यज्ञघ्नं वल्कलं', 'यज्ञघ्नं बल्वलं')],
    (86, 11): [('स्म्प्राप्तो द्वरकां', 'सम्प्राप्तो द्वारकां')],
    (87, 5): [('रपर्तुवर्ष तद', 'रपर्तुवर्षं तद')],
    (87, 9): [('भ्रम्मन्', 'भ्रमन्')],
    (88, 2): [('प्रापिथं', 'प्रापिथ')],
    (89, 4): [('शिरः छित्वा', 'शिरश्छित्वा')],
    (89, 5): [('दैत्यात् भीत्या', 'दैत्याद्भीत्या')],
    (89, 8): [('चिन्हम', 'चिह्नम')],
    (90, 5): [('व्याख्यात् भवत्', 'व्याख्याद्भवत्')],
    (90, 8): [('यत् ब्राह्म', 'यद्ब्राह्म')],
    (94, 4): [('वरद् कृपण', 'वरद कृपण')],
    (77, 10): [('पदभ्यां', 'पद्भ्यां'), ('पद्भ्यां त्वां', 'पद्भ्यां त्वं')],
    (82, 5): [('युयुधानेनयुयुधे', 'युयुधानेन युयुधे')],
    (82, 6): [('परास्कन्द्त्', 'परास्कन्दत्')],
    (82, 10): [('पवनेश्वर्', 'पवनेश्वर')],
    (94, 7): [('शब्द्ब्रह्मण्य', 'शब्दब्रह्मण्य')],
    (94, 8): [('भूम्- न्नेव', 'भूम- न्नेव')],
}


def deva_to_iast(s):
    out, i = [], 0
    while i < len(s):
        ch = s[i]
        if ch in CONS:
            out.append(CONS[ch])
            nxt = s[i + 1:i + 2]
            if nxt == '्':
                i += 2
                continue
            out.append(SIGNS.get(nxt, 'a'))
            i += 2 if nxt in SIGNS else 1
            continue
        out.append(VOWELS.get(ch) or MARKS.get(ch) or ch)
        i += 1
    return ''.join(out)


def syllable_ends(s):
    """Offsets just after each syllable's vowel and any anusvara or visarga."""
    ends, i = [], 0
    while i < len(s):
        ch = s[i]
        if ch in CONS and s[i + 1:i + 2] != '्':
            j = i + 2 if s[i + 1:i + 2] in SIGNS else i + 1
        elif ch in VOWELS:
            j = i + 1
        else:
            i += 1
            continue
        while j < len(s) and s[j] in 'ंःँ':
            j += 1
        ends.append(j)
        i = j
    return ends


def flat(verse):
    """Vignanam's verse without its number; a word running across quarters is joined by BREAK."""
    v = re.sub(r'[\s।॥0-9०-९]+$', '', verse)
    return re.sub(r'\s*-\s*', BREAK, v)


def halves(v):
    parts = [p.strip() for p in v.split('।') if p.strip()]
    if len(parts) == 2:
        return parts
    whole = ' '.join(parts)
    ends = syllable_ends(whole)
    return list(split_at(whole, len(ends) // 2, ends))


def split_at(text, k, ends):
    """Split text after its k-th syllable, preferring a gap between words at that point."""
    gaps = [m.start() for m in re.finditer(f'[ {BREAK}]', text)]
    at = next((g for g in gaps if sum(e <= g for e in ends) == k), None)
    if at is None:
        at = ends[k - 1]
        return text[:at] + '-', text[at:]
    return text[:at] + ('-' if text[at] == BREAK else ''), text[at + 1:]


def morae(s, ends):
    """Morae of each syllable: long if its vowel is long, or it ends in ं or ः, or a cluster follows."""
    out = []
    for k, e in enumerate(ends):
        seg = s[ends[k - 1] if k else 0:e]
        follows = re.match(f'[ {BREAK}]*[क-हळ]्', s[e:])
        out.append(2 if any(c in LONG for c in seg) or seg[-1] in 'ंः' or follows else 1)
    return out


def giti_split(half, ends):
    """Syllables in the first 12 morae of a gīti half-verse."""
    total = 0
    for k, m in enumerate(morae(half, ends), 1):
        total += m
        if total >= 12:
            return k
    return len(ends) // 2


def quarters(v, giti=False):
    """Lines of a text-only verse and the syllable count of each quarter."""
    out, counts = [], []
    for half in halves(v):
        ends = syllable_ends(half)
        n = len(ends)
        gaps = [m.start() for m in re.finditer(f'[ {BREAK}]', half)]
        if giti:
            k = giti_split(half, ends)
        else:
            k = next((t for t in (n // 2, (n + 1) // 2) if any(sum(e <= g for e in ends) == t for g in gaps)), n // 2)
        a, b = split_at(half, k, ends)
        out += [a, b]
        counts += [k, n - k]
    if max(counts) < 11 and not giti:
        out = [(out[0].rstrip('-') if out[0].endswith('-') else out[0] + ' ') + out[1],
               (out[2].rstrip('-') if out[2].endswith('-') else out[2] + ' ') + out[3]]
    return [l.replace(BREAK, '') for l in out], counts


def text_box(n, verse, giti):
    deva, counts = quarters(flat(verse), giti)
    deva = [nasals(l) for l in deva]
    te = [deva_to_telugu(l) for l in deva]
    iast = [deva_to_iast(l) for l in deva]
    d_end, t_end, i_end = endings(len(deva), n)
    return f'''    <div class="verse-box">
        <strong>Verse {n}</strong>
        <div class="scripts">
            <div class="sanskrit">{joined(deva, d_end)}</div>
            <div class="telugu">{joined(te, t_end)}</div>
        </div>
        <div class="english">{joined(iast, i_end)}</div>
    </div>
''', counts


def meaning_box(n, verse, data):
    title, iast, words, te_meaning, en_meaning = data
    source = re.sub(r'\s+', ' ', flat(verse).replace(BREAK, '').replace('।', ' ')).strip()
    deva = [nasals(l) for l in cut(source, iast, True, n)]
    for i, line in enumerate(iast):
        if line.endswith('-'):
            deva[i] += '-'
    te = [deva_to_telugu(l) for l in deva]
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


STYLE = '''    <style>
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
            color: #7b241c;
            border-bottom: 2px solid #7b241c;
            padding-bottom: 10px;
        }
        h2 {
            background-color: #fbeee6;
            padding: 10px;
            border-left: 5px solid #7b241c;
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
        .sanskrit { font-size: 1em; color: #7b241c; font-weight: bold; }
        .telugu   { font-size: 1em; color: #a04000; font-weight: bold; }
        .english  { font-style: italic; font-weight: bold; color: #2c3e50; margin-bottom: 5px; font-size: 0.95em; }
        .word-meaning { font-size: 0.9em; color: #555; margin-bottom: 5px; }
        .telugu-meaning { background-color: #fdf2e9; padding: 8px; border-left: 3px solid #a04000; font-size: 0.95em; margin-bottom: 6px; }
        .full-meaning { background-color: #f9f9f9; padding: 8px; border-left: 3px solid #27ae60; font-size: 0.9em; }
        .author-note { text-align: center; color: #777; font-style: italic; margin-bottom: 20px; }
        .summary { background: #fdf8f4; padding: 12px 16px; border-radius: 8px; margin-bottom: 20px; font-size: 0.95em; }
        .nav { text-align: center; margin: 10px 0 20px; }
        .nav a { color: #7b241c; margin: 0 8px; }
        .contents { columns: 2; column-gap: 32px; padding-left: 0; list-style: none; }
        .contents li { break-inside: avoid; margin-bottom: 8px; }
        .contents a { color: #7b241c; font-weight: bold; text-decoration: none; }
        .contents .deva { color: #555; }
        .badge { font-size: 0.8em; color: #27ae60; }
        @media (max-width: 700px) {
            .scripts { grid-template-columns: 1fr; gap: 8px; }
            .contents { columns: 1; }
        }
        @media print {
            body { max-width: 100%; padding: 0; }
            .verse-box { border: 1px solid #ccc; }
            .nav { display: none; }
        }
    </style>
'''

DEVA_DIGITS = str.maketrans('0123456789', '०१२३४५६७८९')
NUMBER_WORDS = {9: 'Nine', 10: 'Ten', 11: 'Eleven', 12: 'Twelve', 13: 'Thirteen', 14: 'Fourteen', 15: 'Fifteen'}


def page_name(n):
    return f'dashaka_{n:03d}.html'


def nav(n):
    links = ['<a href="index.html">Contents</a>']
    if n > 1:
        links.insert(0, f'<a href="{page_name(n - 1)}">‹ Daśaka {n - 1}</a>')
    if n < 100:
        links.append(f'<a href="{page_name(n + 1)}">Daśaka {n + 1} ›</a>')
    return f'    <p class="nav">{" · ".join(links)}</p>\n'


def load_meanings(n):
    if not os.path.exists(os.path.join(HERE, f'_verses_d{n:03d}.py')):
        return None
    return importlib.import_module(f'_verses_d{n:03d}')


def fixed(n, verses):
    out = list(verses)
    for (d, i), subs in FIXES.items():
        if d == n:
            for old, new in subs:
                if old not in out[i - 1]:
                    raise SystemExit(f'daśaka {d}.{i}: fix {old!r} not found')
                out[i - 1] = out[i - 1].replace(old, new)
    return out


def page(n, verses, title_deva):
    verses = fixed(n, verses)
    title_en = TITLES_EN[n - 1]
    e = lambda s: html.escape(s, quote=False)
    mod = load_meanings(n)
    count = len(verses)
    note = ('Complete in Sanskrit, Telugu, English with word-by-word and full meaning.' if mod else
            'Text in Sanskrit, Telugu and English transliteration; meanings will be added in a later batch.')
    parts = [f'''<!DOCTYPE html>
<html lang="en">
<head>
    <meta charset="UTF-8">
    <meta name="viewport" content="width=device-width, initial-scale=1.0">
    <title>Narayaneeyam Dashaka {n} — {e(title_en)}</title>
{STYLE}</head>
<body>
    <h1>Nārāyaṇīyam — Daśaka {n}</h1>
    <p style="text-align: center;">दशकम् {str(n).translate(DEVA_DIGITS)} · {e(title_deva)} — {e(title_en)}</p>
    <p class="author-note">{note} {count} verses.</p>
''', nav(n)]
    if mod and getattr(mod, 'SUMMARY', ''):
        parts.append(f'    <div class="summary">\n        {e(mod.SUMMARY)}\n    </div>\n')
    parts.append(f'    <h2>The {NUMBER_WORDS.get(count, str(count))} Verses</h2>\n')
    counts = {}
    if mod:
        if len(mod.VERSES) != count:
            raise SystemExit(f'daśaka {n}: {len(mod.VERSES)} verses in _verses_d{n:03d}.py, source has {count}')
        for i, (v, data) in enumerate(zip(verses, mod.VERSES), 1):
            try:
                parts.append(meaning_box(i, v, data))
            except SystemExit as err:
                raise SystemExit(f'daśaka {n}, {err}')
    else:
        for i, v in enumerate(verses, 1):
            giti = n in GITI or (n, i) in GITI
            box, count = text_box(i, v, giti)
            if not giti:
                counts[i] = count
            parts.append(box)
    if n == 100:
        parts.append('''    <p class="author-note" style="margin-top:40px;">॥ इति श्रीमन्नारायणीयं समाप्तम् ॥<br>
    ॥ ఇతి శ్రీమన్నారాయణీయం సమాప్తమ్ ॥<br>
    Thus ends the Śrīman Nārāyaṇīyam.</p>
''')
    parts.append(nav(n))
    parts.append('</body>\n</html>\n')
    return ''.join(parts), counts


def contents(titles, source):
    e = lambda s: html.escape(s, quote=False)
    items = []
    for n in range(1, 101):
        badge = ' <span class="badge">· with meanings</span>' if load_meanings(n) else ''
        items.append(f'        <li><a href="{page_name(n)}">Daśaka {n} — {e(TITLES_EN[n - 1])}</a>{badge}<br>'
                     f'<span class="deva">{e(titles[str(n)])}</span></li>\n')
    total = sum(len(v) for v in source.values())
    return f'''<!DOCTYPE html>
<html lang="en">
<head>
    <meta charset="UTF-8">
    <meta name="viewport" content="width=device-width, initial-scale=1.0">
    <title>Narayaneeyam — Contents</title>
{STYLE}</head>
<body>
    <h1>Śrīman Nārāyaṇīyam</h1>
    <p style="text-align: center;">श्रीमन्नारायणीयम् · శ్రీమన్నారాయణీయమ్ — Sanskrit, Telugu and English transliteration.</p>
    <p class="author-note">By Mēlpattūr Nārāyaṇa Bhaṭṭatiri (1587). 100 daśakas, {total:,} verses.</p>
    <div class="summary">
        Nārāyaṇa Bhaṭṭatiri, crippled by rheumatism, sat before Guruvāyūrappan, the Kṛṣṇa of the
        Guruvāyūr temple in Kerala, and each day offered a daśaka — a set of about ten verses —
        retelling the Bhāgavata Purāṇa to the Lord himself, in the second person. The poem moves from
        the Lord's nature and the path of devotion, through creation and the avatāras, to Kṛṣṇa's life
        and the teaching of devotion and knowledge, and ends with a vision of the Lord from crown to
        feet. Most daśakas close with a prayer to the Lord of Guruvāyūr (Vātālayeśa, Pavanapureśa)
        to cure the poet's illness. Text as in the
        <a href="https://www.vignanam.org/meaning/devanagari/narayaniyam-dashaka-1.html" target="_blank" rel="noopener">Vignanam</a> pāṭha.
    </div>
    <ul class="contents">
{''.join(items)}    </ul>
</body>
</html>
'''


def main():
    source = json.load(open(os.path.join(HERE, 'vignanam_narayaneeyam_source.json'), encoding='utf-8'))
    titles = json.load(open(os.path.join(HERE, '_titles.json'), encoding='utf-8'))
    assert len(source) == 100 and len(TITLES_EN) == 100
    odd = []
    for n in range(1, 101):
        text, counts = page(n, source[str(n)], titles[str(n)])
        open(os.path.join(HERE, page_name(n)), 'w', encoding='utf-8').write(text)
        odd += [(n, i, c) for i, c in counts.items() if c[0] != c[2] or c[1] != c[3]]
    open(os.path.join(HERE, 'index.html'), 'w', encoding='utf-8').write(contents(titles, source))
    print(f'wrote 100 daśaka pages and index.html; {len(odd)} text-only verses with uneven quarters')
    for n, i, c in odd:
        print(f'  {n}.{i}: {c}')


if __name__ == '__main__':
    main()
