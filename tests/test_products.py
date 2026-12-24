"""Exercise the documented interfaces using only temporary synthetic data."""
import json
from pathlib import Path
from tempfile import TemporaryDirectory
from unittest import TestCase

from explorer.__main__ import build
from explorer.demo import generate
from sdk import Wardrobe
from sdk.export import make_records, serialize


class ProductTests(TestCase):
    def test_demo_to_explorer_and_sdk(self):
        with TemporaryDirectory() as path:
            folder = Path(path)
            generate(folder)
            build(folder)
            page = (folder / "Clothing-catalogue.html").read_text(encoding="utf8")
            self.assertIn("Demo sneakers", page)
            self.assertNotIn("__DATA__", page)
            db = Wardrobe(folder)
            records = make_records(db, "0x0000000000000001", category="Shoes")
            self.assertEqual(len(records), 1)
            self.assertEqual(records[0]["outfit"], "0x00000001")
            self.assertEqual(json.loads(serialize(records, ".json")), records)
            self.assertIn('model="0x0000000000000001"', serialize(records, ".luau"))

    def test_doc_links(self):
        root = Path(__file__).resolve().parents[1]
        import re
        for folder in ("", "sdk", "explorer", "research", "docs"):
            for doc in (root / folder).glob("*.md"):
                text = doc.read_text(encoding="utf8")
                for url in re.findall(r"\]\(([^)]+)\)", text):
                    if "://" in url:
                        continue
                    name, _, anchor = url.partition("#")
                    dest = doc.parent / name
                    if dest.is_dir():
                        dest = dest / "README.md"
                    self.assertTrue(dest.is_file(), f"{doc} links to {url}")
                    if anchor:
                        headings = re.findall(r"^#+ (.+)", dest.read_text(encoding="utf8"), re.M)
                        self.assertIn(anchor, [h.lower().replace(" ", "-") for h in headings])
