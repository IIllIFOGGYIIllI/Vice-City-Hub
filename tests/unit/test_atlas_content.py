import json
import sys
import unittest
from pathlib import Path
ROOT=Path(__file__).resolve().parents[2]
sys.path.insert(0,str(ROOT/'scripts'/'atlas'))
from atlas_content import apply_operations, apply_site_guidance
class ContentTests(unittest.TestCase):
    def test_reference_has_required_and_bonus_identities(self):
        ref=json.loads((ROOT/'data/atlas/operation-identities.json').read_text())
        rows=[]
        summary=apply_operations(rows,ref,[])
        self.assertEqual(summary['required'],39)
        self.assertEqual(summary['bonus'],1)
        self.assertEqual(summary['restored'],40)
        self.assertEqual(len({r['key'] for r in rows}),40)
        self.assertEqual(sum(r.get('operationRequired') is False for r in rows),1)
    def test_original_coordinates_are_preserved(self):
        ref=json.loads((ROOT/'data/atlas/operation-identities.json').read_text())
        p=dict(ref['records'][0],x=ref['records'][0]['x']+1)
        rows=[p]
        old=(p['x'],p['y'])
        apply_operations(rows,ref,[])
        self.assertEqual((p['x'],p['y']),old)
        self.assertEqual(p['operationNumber'],1)

    def test_site_guidance_preserves_coordinates_and_requires_source_identity(self):
        rows=[{'key':'a','x':-5274,'y':8138,'communityCandidate':True,'sourceId':'waink-curiosity-001'},
              {'key':'b','x':-5273,'y':8131,'sourceComparisons':[{'id':'clothing-pickups-9076','distance':5}]},
              {'key':'c','x':-5274,'y':8138,'sourceComparisons':[{'id':'waink-curiosity-001','distance':100}]},
              {'key':'d','x':-100,'y':100,'communityCandidate':True,'sourceId':'waink-curiosity-001'}]
        before=[(p['key'],p['x'],p['y']) for p in rows]
        self.assertEqual(apply_site_guidance(rows),2)
        self.assertIn('WAiNK',rows[0]['siteGuide']['itemNote'])
        self.assertNotIn('siteGuide',rows[2])
        self.assertNotIn('siteGuide',rows[3])
        self.assertEqual(before,[(p['key'],p['x'],p['y']) for p in rows])
