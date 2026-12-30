"""Offline regression coverage for Support review-only discovery."""
import sys
import unittest
from pathlib import Path
ROOT=Path(__file__).resolve().parents[2]
sys.path.insert(0,str(ROOT/'scripts'/'editorial'))
import check_support as support

class SupportTests(unittest.TestCase):
    def html(self,body='Fixed a number of stability issues across the game.',date='December 8, 2026'):
        return '<nav>Other games</nav><h2>GTAVI Title Update 930.087.001 Notes (PS5 / Xbox Series X|S)</h2><p>Last Updated: '+date+'</p><p>[December 8, 2026]</p><ul><li>'+body+'</li></ul><h4>Still need help?</h4><p>Footer.</p>'
    def test_discovery_rejects_other_games_and_external_links(self):
        url=support.KNOWN['2Xfk96a8GyQSMKFrogTzNL'][0]
        html=f'<a href="{url}?pubDate=20261208">Patch</a><a href="https://evil.example{url}">Fake</a><a href="/articles/123456789012345/gtav-title-update-1-31-notes">Other</a>'
        self.assertEqual(support.discover(html),{'2Xfk96a8GyQSMKFrogTzNL':support.SUPPORT+url})
    def test_platform_article_slug(self):
        key='4QfG4FmZCf5W1gS8jy4UVT'
        self.assertEqual(support.article_url(support.KNOWN[key][0])[0],key)
        self.assertIsNone(support.reason(key,{'date':'2026-11-18','digest':'baseline'},None))
    def test_same_date_content_changes_trigger_review(self):
        a=support.fingerprint(self.html())
        b=support.fingerprint(self.html('Fixed a number of stability issues across the game, plus save failures.'))
        key='2Xfk96a8GyQSMKFrogTzNL'
        self.assertIsNone(support.reason(key,a,None))
        self.assertIsNone(support.reason(key,a,a))
        self.assertEqual(support.reason(key,b,a),'Article content changed (same displayed date)')
        self.assertNotIn('Fixed',str(a))
        self.assertEqual(a['digest'],support.fingerprint(self.html().replace('<nav>Other games</nav>','<nav>New navigation</nav>').replace('Footer.','Different footer.'))['digest'])
    def test_new_dates_and_articles(self):
        a=support.fingerprint(self.html())
        b=support.fingerprint(self.html(date='December 9, 2026'))
        self.assertEqual(support.reason('new',a,None),'New or newly dated official Support article')
        self.assertEqual(support.reason('2Xfk96a8GyQSMKFrogTzNL',b,a),'Updated article date')
    def test_incomplete_or_wrong_article_fails_closed(self):
        for html in ('<h2>GTAVI Title Update Notes</h2>',self.html().replace('GTAVI','GTAV'),self.html(body='Short').replace('[December 8, 2026]','')):
            with self.assertRaises(ValueError):
                support.fingerprint(html)
