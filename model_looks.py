"""Offline inventory of predefined NPC looks and observed appearances. No game API."""
import argparse
import csv
import importlib
import io
import json
import re
import subprocess
import sys
from collections import Counter, defaultdict
from pathlib import Path

KERO = 'aabebecc18709a9af2806f5972e1ed8faa83bd23'
VISE = '76e5dab6a5d1f429a4323a86f4b5f10b5ce341d9'


def source(refs, repo, path):
    commit = KERO if repo == 'kero' else VISE
    return subprocess.check_output(['git', '-C', refs / repo, 'show', commit + ':' + path])


def kit_reader(refs):
    # Only load the exact upstream reader inspected for this experiment.
    folder = 'tools/re/wardrobe_audit/scripts/'
    directory = (refs / 'kero' / folder).resolve()
    for file in ('npc_kits.py', 'piece_names.py'):
        if (directory / file).read_bytes().replace(b'\r\n', b'\n') != source(refs, 'kero', folder + file):
            raise ValueError('Unexpected Kerosene reader version')
    original = sys.path[:]
    try:
        sys.path.insert(0, str(directory))
        reader = importlib.import_module('npc_kits')
        # The pinned reader uses open(...).read() without closing the handle.
        # Supply only the kit bytes, keeping ownership of disk IO here.
        def read_bytes(path, mode):
            if mode != 'rb':
                raise ValueError('expected binary kit input')
            return io.BytesIO(Path(path).read_bytes())
        reader.open = read_bytes
        return reader
    finally:
        sys.path[:] = original


def array(text, marker):
    return text.split(marker, 1)[1].split('};', 1)[0]


def wardrobe(refs):
    """Exact pack/item keys and declared aliases. Item-only identifications stay separate."""
    extra = defaultdict(set)
    aliases = defaultdict(set)
    base = defaultdict(set)
    src = source(refs, 'kero', 'src/wardrobe_catalog.inc').decode('utf8')
    categories = re.findall(r'\{"([^"]+)",', array(src, 'kCats[] = {'))
    names = re.findall(r'^\s*"(.*)",', array(src, 'kStr[] = {'), re.M)
    for h, cat, name in re.findall(r'\{0x(\w{8})u, (\d+), (\d+),', array(src, 'kItems[] = {')):
        base[h].add((categories[int(cat)], names[int(name)]))
    if len(base) != 6312:
        raise ValueError('Kerosene item catalogue drift')
    for item, pack, cat, name, kind in re.findall(
            r'\{0x(\w{8})u, 0x(\w{8})u, (-?\d+), (\d+), \d+, \d+, (\d+)\}', array(src, 'kExtras[] = {')):
        if int(cat) >= 0 and kind != '3':
            extra[pack+item].add((categories[int(cat)], names[int(name)]))
    for item, pack, alt in re.findall(r'\{0x(\w{8})u, 0x(\w{8})u, 0x(\w{8})u\}', array(src, 'kKitAlts[] = {')):
        aliases[pack+alt].update(extra.get(pack+item, ()))
    src = source(refs, 'vise', 'plugins/vise-menu/src/wardrobe_catalog_data.hpp').decode('utf8')
    cats = re.findall(r'\{"([^"]+)",', array(src, 'kWardrobeCategories = {{'))
    strings = re.findall(r'^\s*"(.*)",', array(src, 'kWardrobeStrings = {{'), re.M)
    vis = re.findall(r'\{0x(\w{8})u, (\d+)u, (\d+)u,', array(src, 'kWardrobeItems = {{'))
    if len(vis) != 6311 or len(strings) != 4112 or len(cats) != 43:
        raise ValueError('VISE wardrobe drift')
    for h, cat, name in vis:
        base[h].add((cats[int(cat)], strings[int(name)]))
    return extra, aliases, base


# A garment gives a cue, never a guarantee of a complete style or a passenger decision.
RULES = {
    'formal': r'\b(?:suit jacket|tuxedo|blazer|dress shirt|dress pants|dress shoes|bow tie|necktie|formal)\b',
    'casual': r'\b(?:casual|jeans|chinos|hoodie|polo|t-shirt|sneakers)\b',
    'swim': r'\b(?:bikini|swim|swimsuit|swimming|board shorts|wetsuit|scuba suit)\b',
    'sport': r'\b(?:tennis|gym|jogging|running|track pants|sports bra|sport suit|athletic|basketball)\b',
    'workwear': r'\b(?:uniform|overalls|work boots|coveralls|hard hat|high vis)\b',
    'special role': r'\b(?:police|tactical|swat|costume|military|security|paramedic)\b',
}


def read_csv(path):
    with path.open(encoding='utf-8-sig', newline='') as handle:
        return list(csv.DictReader(handle))


def write_csv(path, rows, fields):
    with path.open('w', encoding='utf-8-sig', newline='') as f:
        writer = csv.DictWriter(f, fieldnames=fields)
        writer.writeheader()
        writer.writerows(rows)


