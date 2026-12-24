"""Local, game-independent lookup by model and outfit ID."""
from pathlib import Path
from model_looks import read_csv


class Wardrobe:
    def __init__(self, folder):
        folder = Path(folder)
        self.items = {r['pair']: r for r in read_csv(folder/'Item-variants.csv')}
        self.models = {}
        for row in read_csv(folder/'Outfit-clothing.csv'):
            model = self.models.setdefault(row['model_key'], {})
            if row['outfit_id'] in model:
                raise ValueError('duplicate model/outfit combination')
            model[row['outfit_id']] = row

    def looks(self, model_key, *, cue=None, category=None):
        """Return outfits matching any requested individual cue and category together."""
        for row in self.models[model_key].values():
            if cue and cue not in row['cues'].split(' | '):
                continue
            if category and category not in row['categories'].split(' | '):
                continue
            yield row.copy()

    def components(self, model_key, outfit_id, *, include_all=False):
        """Return copies of component records in kit order, preserving duplicates."""
        for pair in self.models[model_key][outfit_id]['pairs'].split():
            item = self.items[pair]
            if include_all or item['category']:
                yield item.copy()
