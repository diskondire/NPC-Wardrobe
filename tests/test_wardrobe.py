import unittest
from pathlib import Path
from tempfile import TemporaryDirectory

from research.classify_garments import summarize
from research.inventory import inventory
from sdk import Wardrobe


class Coverage(unittest.TestCase):
    def test_permissions(self):
        with TemporaryDirectory() as d:
            root=Path(d)
            scope=root/'scope.csv'
            scope.write_text('model,vise_key,lab_permission\none,0x1111111111111111,Manual\ntwo,0x2222222222222222,Hold\n')
            inventory(scope,root,'S01')
            log=root/'example.log'
            log.write_text('[NPCLooks S01] begin build=1.0.2.1\n'
                           '[NPCLooks S01] list 1111111111111111 12345678 1 1 ABCD0000\n'
                           '[NPCLooks S01] list 2222222222222222 12345679 1 1 ABCD0000\n'
                           '[NPCLooks S01] end models=2 rows=2\n')
            inventory(scope,root,'S01',log)
            self.assertNotIn('2222222222222222',(root/'VISE-outfits.json').read_text())
            self.assertIn('held',(root/'inventory.csv').read_text())

    def test_scope_and_duplicates(self):
        with TemporaryDirectory() as d:
            root=Path(d)
            (root/'Item-variants.csv').write_text('pair,category\nA,Pants\nB,\n')
            (root/'Outfit-clothing.csv').write_text('model_key,outfit_id,pairs,cues,categories\n1,2,A A B,casual,Pants\n2,2,B,,\n')
            db=Wardrobe(root)
            self.assertEqual(len(list(db.components('1','2'))),2)
            self.assertEqual(len(list(db.components('1','2',include_all=True))),3)
            self.assertEqual(len(list(db.components('2','2'))),0)
            self.assertEqual(len(list(db.looks('1',category='Pants',cue='casual'))),1)

    def test_mixed_keeps_both(self):
        item=dict(category='Shoes',name='Sneakers',evidence='exact',kind='garment or gear',
                  hints='',cues='casual')
        result=summarize([item,dict(item,name='Blazer',category='Jackets',cues='formal')])
        self.assertEqual(result['style'],'mixed')
        self.assertEqual(result['focus'],'formal')
        self.assertEqual(result['cues'],'casual | formal')
        self.assertEqual(summarize([dict(item,cues='',name='Jean Shorts')])['style'],'casual')
