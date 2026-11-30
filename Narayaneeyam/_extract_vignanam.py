#!/usr/bin/env python3
"""Add daśakas from saved Vignanam meaning pages to vignanam_narayaneeyam_source.json.

Usage: _extract_vignanam.py N=path/to/page.txt [N=path ...]

The pages are https://www.vignanam.org/meaning/devanagari/narayaniyam-dashaka-N.html as text;
each verse is the text between "श्लोकः" and "Meaning".
"""
import json
import os
import re
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
STORE = os.path.join(HERE, 'vignanam_narayaneeyam_source.json')


def verses(text):
    found = []
    for m in re.finditer(r'श्लोकः(.*?)Meaning', text, re.S):
        v = re.sub(r'\s+', ' ', m.group(1).replace('*', '')).strip()
        found.append(v)
    return found


def main():
    store = json.load(open(STORE, encoding='utf-8')) if os.path.exists(STORE) else {}
    for arg in sys.argv[1:]:
        n, path = arg.split('=', 1)
        text = open(path, encoding='utf-8').read()
        vs = verses(text)
        nums = [re.search(r'॥\s*(\d+)\s*॥\s*$', v) for v in vs]
        ok = all(m and int(m.group(1)) == i + 1 for i, m in enumerate(nums))
        store[str(int(n))] = vs
        print(f'daśaka {n}: {len(vs)} verses' + ('' if ok else '  (numbering irregular)'))
    store = dict(sorted(store.items(), key=lambda kv: int(kv[0])))
    json.dump(store, open(STORE, 'w', encoding='utf-8'), ensure_ascii=False, indent=1)
    print(len(store), 'daśakas stored')


if __name__ == '__main__':
    main()
