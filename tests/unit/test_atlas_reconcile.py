import unittest
import sys
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parents[2]/'scripts'/'atlas'))
from atlas_reconcile import reconcile

class AtlasReconciliationTests(unittest.TestCase):
    def test_full_accounting_and_stable_keys(self):
        base=[dict(key='old',name='The Gang: Warehouse',category='illegal-operations',categoryName='Illegal Operations',group='Crime',x=100,y=200)]
        secondary=[dict(id='same',name='Warehouse',categories=['illegal-operations','criminal-compounds'],kind='gang',x=110,y=200,area='',note='Reference',edition='',screenshot=True),dict(id='new',name='Other Compound',categories=['illegal-operations','criminal-compounds'],kind='gang',x=2000,y=2000,area='',note='',edition='',screenshot=False),dict(id='new-kind',name='Helipad',categories=['helipads'],kind='transport',x=300,y=400,area='',note='',edition='',screenshot=False)]
        result,audit=reconcile(base,secondary,'test')
        self.assertEqual(audit['totals']['sourceRecords'],3)
        self.assertEqual(audit['totals']['matched'],1)
        self.assertEqual(audit['totals']['additionalReports'],2)
        self.assertEqual(result[0]['key'],'old')
        self.assertEqual((result[0]['x'],result[0]['y']),(100,200))
        self.assertEqual(result[0]['comparison']['distance'],10)
        self.assertTrue(result[1]['communityCandidate'])
        self.assertEqual(result[2]['category'],'community-helipads')

    def test_unrelated_nearby_locations_do_not_inherit_directions(self):
        base=[dict(key='old',name='Warehouse A',category='garages',categoryName='Garages',group='Vehicles',x=100,y=200)]
        secondary=[dict(id='other',name='Warehouse B',categories=['garages'],kind='safehouse',x=101,y=201,area='',note='Other entrance',edition='',screenshot=True)]
        result,audit=reconcile(base,secondary,'test')
        self.assertNotIn('comparison',result[0])
        self.assertEqual(audit['totals']['matched'],0)
        self.assertEqual(result[1]['key'],'community-report:other')
        self.assertEqual(result[1]['identityReview']['kind'],'near_only')
        self.assertFalse(result[1]['identityReview']['candidates'][0]['nameMatch'])
    def test_two_reports_do_not_merge_into_one_pin(self):
        base=[dict(key='old',name='Flamingo',category='cocaine-flamingos',categoryName='Flamingos',group='Collectibles',x=100,y=200)]
        def item(id,x):
            return dict(id=id,name='Flamingo',categories=['cocaine-flamingos'],kind='flamingo',x=x,y=200,area='',note='',edition='',screenshot=True)
        result,audit=reconcile(base,[item('a',100),item('b',110)],'test')
        self.assertEqual(audit['totals']['matched'],1)
        self.assertEqual(audit['totals']['additionalReports'],1)
        self.assertEqual(result[1]['possibleMatchKey'],'old')
        self.assertEqual(result[1]['identityReview']['kind'],'claimed')
        self.assertEqual(audit['identityReview'],{'claimed':1})
    def test_distant_same_name_is_not_automatically_merged(self):
        base=[dict(key='old',name='Warehouse',category='garages',categoryName='Garages',group='Vehicles',x=100,y=200)]
        secondary=[dict(id='far',name='Warehouse',categories=['garages'],kind='safehouse',x=600,y=200,area='',note='',edition='',screenshot=False)]
        result,audit=reconcile(base,secondary,'test')
        self.assertEqual(audit['totals']['matched'],0)
        self.assertEqual(result[1]['possibleMatchDistance'],500)
        self.assertEqual(result[1]['identityReview']['kind'],'distant_name')

    def test_ambiguous_nearby_names_are_not_merged(self):
        base=[dict(key=k,name='Yellow Loot Box',category='loot-boxes',categoryName='Loot Boxes',group='Collectibles',x=x,y=0) for k,x in [('a',0),('b',4)]]
        source=dict(id='box',name='Yellow Loot Box',categories=['loot-boxes'],kind='loot',x=2,y=0,area='',note='',edition='',screenshot=True)
        rows,audit=reconcile(base,[source],'test')
        self.assertEqual(len(rows),3)
        self.assertEqual(rows[2]['identityReview']['kind'],'ambiguous')
        self.assertEqual([c['key'] for c in rows[2]['identityReview']['candidates']],['a','b'])
        self.assertEqual(audit['identityReview'],{'ambiguous':1})
        self.assertEqual([(r['key'],r['x'],r['y']) for r in rows[:2]],[('a',0,0),('b',4,0)])
