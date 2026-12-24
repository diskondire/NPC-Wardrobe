import unittest

from research.collect_garments import ZERO, expand, merge, read_log, render
from research.classify_garments import describe, summarize

KEY = '0102030405060708'
ITEM = 'ABCDEF01'
PACK = '11223344'
PARENT = 'AB000000'
PAIR = PACK+ITEM
MODELS = {'0x'+KEY: dict(ids=['0x00000001'],kit='0x00000002')}
LOG = [f'[Cloth T] {line}' for line in (
    'begin 1.0.2.1','start '+KEY,'model '+KEY+' 00000002',
    'links 1 1 0000000100000003','defs 0 1',
    'k00000003 1 1 0000000000000004','k00000004 2 1 '+PAIR+PAIR,
    'done '+KEY+' 2 0 0','end 1')]


class Tests(unittest.TestCase):
    def test_graph(self):
        jobs,_ = read_log(LOG,'T',MODELS)
        job = jobs['0x'+KEY]
        self.assertEqual(expand(job['roots'][0],job['kits']), [PAIR, PAIR])
        self.assertEqual(read_log(LOG[:-2],'T',MODELS,True), ({},{}))

    def test_reject(self):
        for lines in [LOG[:-1], LOG+LOG, LOG[:4]+LOG[5:], LOG[:6]+LOG[7:],
                      [s.replace('0000000100000003','0000000500000003') for s in LOG],
                      [s.replace('k00000004 2 1','k00000004 2 2') for s in LOG]]:
            with self.assertRaises(ValueError):
                read_log(lines,'T',MODELS)
        with self.assertRaises(ValueError):
            expand(ITEM,{ITEM:[ZERO+ITEM]})
        with self.assertRaises(ValueError):
            expand(ITEM,{})

    def test_holder_vs_hint(self):
        t=({PACK+PARENT:{('Jackets','Blazer Jacket 2')}},{},{})
        for count, expected in [(0,'formal'),(1,'unclassified')]:
            values={ITEM:[PARENT,'12340000',count],PARENT:[ZERO,'12340000',2]}
            item=describe(PAIR,values,t,({'12340000':'jackets'},{'jackets':'Jackets'},set()))
            self.assertEqual(summarize([item])['style'],expected)
        self.assertEqual(summarize([item])['weaker_cues'],'formal')

    def test_conflict(self):
        _,defs,conf = merge([({}, {ITEM:[PARENT,'12340000',i]}) for i in range(2)])
        self.assertEqual(defs[ITEM],[ZERO,'12340000',-1])
        self.assertIn(ITEM,conf)

    def test_job(self):
        s=render(MODELS,'T')
        self.assertIn(KEY+':00000002:1:00000001',s)
        self.assertEqual(s.count('VISE::_REQUEST_MODEL_OUTFIT'),1)
        self.assertEqual(s.count('MISC::_RELEASE_OUTFIT_REQUEST'),1)
        self.assertNotIn('PED::',s)
        self.assertNotIn('ENTITY::',s)
        self.assertNotIn('vise.memory.write',s)


if __name__=='__main__':
    unittest.main()
