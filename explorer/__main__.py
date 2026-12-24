"""Produce a self-contained local catalogue that retains the full pair lists."""
import json
import argparse
from pathlib import Path
from sdk._csv import read_csv


def build(folder):
    items, positions, models = [], {}, {}
    for r in read_csv(folder/'Item-variants.csv'):
        positions[r['pair']] = len(items)
        items.append([r[k] for k in ('pair','category','slot','name','evidence','kind','slot_id','cues','hints')])
    for row in read_csv(folder/'Outfit-clothing.csv'):
        d = models.setdefault(row['model_key'], [row['model'],row['kit'],[]])
        d[2].append([int(row['index_zero_based']), row['outfit_id'],row['style'],row['cues'],
                     row['weaker_cues'],row['prior_readback'],[positions[p] for p in row['pairs'].split()],row.get('focus') or row['style']])
    payload = json.dumps([items,models],ensure_ascii=True,separators=(',',':')).replace('<',r'\u003c')
    (folder/'Clothing-catalogue.html').write_text(PAGE.replace('__DATA__',payload),encoding='utf8')


PAGE = Path(__file__).with_name('catalogue.html').read_text(encoding='utf8')


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--demo", action="store_true", help="Build a fictional catalogue under local/demo")
    parser.add_argument("folder", nargs="?", type=Path, help="Folder with Outfit-clothing.csv and Item-variants.csv")
    args = parser.parse_args()
    if args.demo == bool(args.folder):
        parser.error("Choose either --demo or a catalogue folder")
    if args.demo:
        from .demo import generate
        args.folder = Path("local/demo")
        if not args.folder.exists():
            generate(args.folder)
    build(args.folder)
    print(args.folder / "Clothing-catalogue.html")
