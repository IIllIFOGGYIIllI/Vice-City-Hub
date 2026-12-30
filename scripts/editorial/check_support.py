#!/usr/bin/env python3
"""Review-only official GTA VI Support discovery. Never publishes patch text."""
from __future__ import annotations
import hashlib
import json
import re
import sys
import urllib.parse
import urllib.request
from datetime import datetime, timezone
from html.parser import HTMLParser
from pathlib import Path
import check_news as gh

SUPPORT = 'https://support.rockstargames.com'
INDEX = SUPPORT + '/VI'
KNOWN = {
    '4QfG4FmZCf5W1gS8jy4UVT': ('/articles/4QfG4FmZCf5W1gS8jy4UVT/grand-theft-auto-vi-platform-editions-and-versions', '2026-11-18'),
    '2Xfk96a8GyQSMKFrogTzNL': ('/articles/2Xfk96a8GyQSMKFrogTzNL/gtavi-title-update-930-087-001-notes-ps5-xbox-series-x-or-s', '2026-12-08'),
    'sN5pEdFYZdlvijKXd6xpJ': ('/articles/sN5pEdFYZdlvijKXd6xpJ/grand-theft-auto-vi-launch-updates-ps5-xbox-series-x-or-s', '2026-11-23'),
}
STATE = Path('.editorial-cache/support.json')
LABEL = 'patch-review'
GAME = re.compile(r'\b(?:grand theft auto\s+vi|gta\s*vi|gta\s*6)\b', re.I)
PATCH = re.compile(r'\b(?:title update|launch updates?|patch notes|hotfix|platforms?,? editions,? and versions)\b', re.I)
DATE = re.compile(r'\b(?:January|February|March|April|May|June|July|August|September|October|November|December)\s+\d{1,2},\s+\d{4}\b', re.I)
MARKER = re.compile(r'<!-- rockstar-support:([A-Za-z0-9]+):([0-9a-f]{64}) -->')

def article_url(raw):
    u = urllib.parse.urlsplit(urllib.parse.urljoin(SUPPORT, raw))
    if u.scheme != 'https' or u.netloc != 'support.rockstargames.com':
        return None
    m = re.fullmatch(r'/articles/([A-Za-z0-9]{10,64})/([a-z0-9-]+)/?', u.path)
    if not m:
        return None
    slug = m[2].replace('-', ' ')
    if not GAME.search(slug) or not PATCH.search(slug):
        return None
    return m[1], SUPPORT + '/articles/' + m[1] + '/' + m[2]

class Page(HTMLParser):
    def __init__(self):
        super().__init__(convert_charrefs=True)
        self.links = []
        self.parts = []
        self.skip = []
    def handle_starttag(self, tag, attrs):
        if tag == 'a':
            self.links.extend(v for k,v in attrs if k == 'href' and v)
        if tag in ('head','script','style','noscript','svg','nav','footer','header'):
            self.skip.append(tag)
        if not self.skip and tag in ('p','li','h1','h2','h3','h4','h5','br','div','section','article'):
            self.parts.append('\n')
    def handle_endtag(self, tag):
        if self.skip and tag == self.skip[-1]:
            self.skip.pop()
        elif not self.skip and tag in ('p','li','h1','h2','h3','h4','h5','div','section','article'):
            self.parts.append('\n')
    def handle_data(self, data):
        if not self.skip:
            self.parts.append(data)

def parse(html):
    page = Page()
    page.feed(html)
    return page

def fetch(url):
    req = urllib.request.Request(url, headers={'User-Agent':'ViceCityHub/0.2.5 (official support review)', 'Accept':'text/html', 'Accept-Language':'en-US,en;q=0.9'})
    with urllib.request.urlopen(req, timeout=20) as res:
        final = urllib.parse.urlsplit(res.geturl())
        if final.scheme != 'https' or final.netloc != 'support.rockstargames.com':
            raise ValueError('Unexpected Support redirect')
        raw = res.read(6*1024*1024+1)
    if len(raw)>6*1024*1024:
        raise ValueError('Oversized Support response')
    return raw.decode('utf-8', errors='replace')

def discover(html):
    links = {}
    for raw in parse(html).links:
        item = article_url(raw)
        if item:
            links[item[0]] = item[1]
    return links

def fingerprint(html):
    # Do not hash markup, scripts, site navigation, or support footer.
    # A missing article/date is an error, never evidence of a new patch.
    page = parse(html)
    lines = [' '.join(x.split()) for x in ''.join(page.parts).splitlines()]
    lines = [x for x in lines if x]
    title_at = next((i for i,x in enumerate(lines) if GAME.search(x) and PATCH.search(x) and len(x)<240), None)
    if title_at is None:
        raise ValueError('GTA VI Support title missing')
    text = ' '.join(lines[title_at:])
    m = re.search(r'Last Updated:\s*('+DATE.pattern+r')', text, re.I)
    if not m:
        raise ValueError('Support update date missing')
    date = datetime.strptime(m[1],'%B %d, %Y').date().isoformat()
    if date > datetime.now(timezone.utc).date().isoformat():
        raise ValueError('Future Support update date')
    body = re.split(r'Still need help\?|We.re available to assist you|Submit a Request',text[m.end():],maxsplit=1,flags=re.I)[0].strip()
    if len(body)<40:
        raise ValueError('Support article content missing')
    # Store no story or mission text, only a stable digest of visible content.
    return {'date':date,'digest':hashlib.sha256((' '.join(text[:m.start()].split())+' '+date+' '+body).encode()).hexdigest()}

def reason(id, current, old):
    if old and old.get('digest') == current['digest']:
        return None
    if old:
        return 'Updated article date' if old.get('date') != current['date'] else 'Article content changed (same displayed date)'
    if id in KNOWN and current['date'] == KNOWN[id][1]:
        return None  # first observation of already-reviewed article establishes baseline
    return 'New or newly dated official Support article'

def issue_markers():
    seen = set()
    for page in range(1,101):
        items = gh.request(gh.API+f'/repos/{gh.REPO}/issues?state=all&labels={LABEL}&per_page=100&page={page}',auth=True)
        for item in items:
            if 'pull_request' not in item:
                seen.update(MARKER.findall(item.get('body') or ''))
        if len(items)<100:
            return seen
    raise ValueError('Patch review issue inventory exceeded limit')

def ensure_label():
    try:
        gh.request(gh.API+f'/repos/{gh.REPO}/labels/{LABEL}',auth=True)
    except gh.urllib.error.HTTPError as exc:
        if exc.code != 404:
            raise
        gh.request(gh.API+f'/repos/{gh.REPO}/labels',method='POST',auth=True,payload={'name':LABEL,'color':'38bdb0','description':'Official GTA VI Support article awaiting manual patch review'})

def run():
    if not gh.TOKEN or not gh.REPO:
        raise ValueError('Requires GITHUB_TOKEN and GITHUB_REPOSITORY')
    state = json.loads(STATE.read_text()) if STATE.exists() else {}
    if not isinstance(state,dict):
        raise ValueError('Invalid cached Support fingerprints')
    links = {id:SUPPORT+path for id,(path,_) in KNOWN.items()}
    discovered = discover(fetch(INDEX))
    if not discovered:
        raise ValueError('No GTA VI update links found on official Support index')
    links.update(discovered)
    # Retain previously discovered articles even if the featured link changes.
    for id,entry in state.items():
        item=article_url(entry.get('url',''))
        if item and item[0]==id:
            links.setdefault(id,item[1])
    seen = issue_markers()
    next_state = dict(state)
    failures = []
    for id,url in sorted(links.items()):
        try:
            current = fingerprint(fetch(url))
            why = reason(id,current,state.get(id))
            marker=(id,current['digest'])
            if why and marker not in seen:
                ensure_label()
                body=(f'<!-- rockstar-support:{id}:{current["digest"]} -->\n\n'
                      f'Official source: {url}\n\nDisplayed Last Updated date: {current["date"]}\n\n'
                      f'Review trigger: {why}.\n\n'
                      'Review the original article manually and compare the dated sections and platform versions with the existing archive. '
                      'An amended Support article is not necessarily a new downloadable game update. '
                      'Do not copy mission or story spoilers. Nothing has been published.')
                gh.request(gh.API+f'/repos/{gh.REPO}/issues',method='POST',auth=True,payload={'title':'Official GTA VI Support change awaiting review','body':body,'labels':[LABEL]})
                seen.add(marker)
                print('Queued official Support review:',id,current['date'])
            next_state[id]={**current,'url':url}
        except Exception as exc:
            failures.append(id)
            print('::warning::Support article could not be checked:',id,type(exc).__name__)
    if failures:
        raise RuntimeError('Incomplete Support check; previous cache retained')
    STATE.parent.mkdir(parents=True,exist_ok=True)
    tmp=STATE.with_suffix('.tmp')
    tmp.write_text(json.dumps(next_state,indent=2,sort_keys=True)+'\n')
    tmp.replace(STATE)
    print('Checked',len(next_state),'official Support articles; no website content modified.')

if __name__=='__main__':
    try:
        run()
    except Exception as exc:
        print('Support review failed without publishing:',exc,file=sys.stderr)
        sys.exit(1)
