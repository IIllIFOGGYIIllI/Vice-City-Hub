"""Reviewed game identities, not a claim of gameplay coordinate verification."""
import math

def apply_operations(items,reference,secondary):
    records=reference['records']
    required=[r for r in records if r['required']]
    if sorted(r['number'] for r in required)!=list(range(1,40)) or len(records)!=40 or len({r['key'] for r in records})!=40:
        raise ValueError('Expected 39 required operations and one bonus')
    by_key={r['key']:r for r in items}
    secondary_by_id={r['id']:r for r in secondary}
    restored=0
    for ref in records:
        p=by_key.get(ref['key'])
        if p is None:
            p={k:ref[k] for k in ('key','name','category','categoryName','group','x','y','area','near','source','verification','lastChecked')}
            p['restoredFromReference']=reference['referenceSnapshot']
            items.append(p)
            by_key[p['key']]=p
            restored+=1
        if p['category'] not in ('illegal-operations','criminal-compounds'):
            raise ValueError('Operation key has changed category: '+p['key'])
        p['operationNumber']=ref['number']
        p['operationGroup']=ref['gang']
        p['operationRequired']=ref['required']
        p['operationName']=ref['displayName']
        p['operationGuideUrl']=reference['source']
        if not ref['required']:
            p['edition']='Ultimate Edition'
        s=secondary_by_id.get(ref['secondaryId'])
        if s:
            d=round(math.hypot(p['x']-s['x'],p['y']-s['y']))
            if d<=60:
                comparison={'id':s['id'],'x':s['x'],'y':s['y'],'distance':d,'description':s['note'],'edition':s['edition'],'hasReferenceScreenshot':s['screenshot'],'source':'Open GTA 6 Map','matchMethod':'Reviewed Alias'}
                refs=p.setdefault('sourceComparisons',[])
                if not any(r.get('id')==s['id'] for r in refs):
                    refs.append(comparison)
                p['comparison']=comparison
                alias=by_key.get('community-report:'+s['id'])
                if alias:
                    alias['operationAliasFor']=p['key']
                    alias['possibleDuplicate']=True
                    alias['identityReview']={'kind':'reviewed_alias','candidates':[{'key':p['key'],'name':p['name'],'category':p['category'],'distance':d,'nameMatch':False}]}
    for r in items:
        if r.get('communityCandidate') and r.get('comparisonCategory')=='illegal-operations':
            r['operationListed']=False
    return {'required':len(required),'bonus':len(records)-len(required),'restored':restored,'source':reference['source'],'coordinateVerification':'source-derived'}


# Source-reviewed site grouping. This is navigation metadata, not a new pin
# or a confirmation of the exact pickup coordinates.
MEERWUNDER_IDS = {
    'collectible-card-003','waink-curiosity-001','weapon-spawn-040',
    'meteorite-035','yellow-loot-box-020','magazine-073',
    'hidden-package-110','hidden-package-143','scoop-container-022',
    'scoop-container-023','scoop-container-045','cocaine-flamingo-007',
    'clothing-pickups-9076','yellow-loot-box-735','magazine-143',
    'cocaine-flamingo-064','cocaine-flamingo-066','hidden-package-378',
    'yellow-loot-box-909','cocaine-flamingo-069',
}
def apply_site_guidance(items):
    count=0
    for p in items:
        # Do not attach site instructions to distant or unresolved name matches.
        ids={r.get('id') for r in p.get('sourceComparisons',[]) if isinstance(r.get('distance'),(int,float)) and 0<=r['distance']<=35}
        c=p.get('comparison') or {}
        if isinstance(c.get('distance'),(int,float)) and 0<=c['distance']<=35:
            ids.add(c.get('id'))
        if p.get('communityCandidate'):
            ids.add(p.get('sourceId'))
        matched=ids & MEERWUNDER_IDS
        if not matched or math.hypot(p['x']+5282,p['y']-8118)>180:
            continue
        p['siteGuide']={
            'name':'Wreck of the Meerwunder',
            'area':'Featherstone Islands',
            'access':'Reach the island by boat or helicopter. Use the grounded cargo ship and scattered freight containers on the north beach as your reference.',
            'note':'The wreck is visible in the in-game pause map but not drawn in the current base tiles. Pins refer to individual items, not the centre of the ship.',
            'source':'https://gtadb.net/locations/meerwunder-wreck-beach/',
            'evidence':'Source-backed site context; individual pickup coordinates remain unverified.',
        }
        if 'waink-curiosity-001' in matched:
            p['siteGuide']['itemNote']='Use WAiNK to scan the ship itself.'
        count+=1
    return count
