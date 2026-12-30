"""Classify coordinate evidence separately from completion and source coverage."""
from collections import Counter
import math
from datetime import date
from urllib.parse import urlparse

STATUSES=('confirmed','cross_referenced','conflicting','needs_verification','reported_incorrect')

def validate_record(record):
    if not isinstance(record,dict) or record.get('status') not in ('confirmed','reported_incorrect'):
        raise ValueError('Invalid reviewed verification status')
    if record.get('method')!='gameplay_evidence':
        raise ValueError('Reviewed status requires gameplay evidence')
    if not isinstance(record.get('note'),str) or not record['note'].strip():
        raise ValueError('Reviewed status requires evidence explanation')
    parsed=urlparse(record.get('evidenceUrl',''))
    if parsed.scheme!='https' or not parsed.netloc:
        raise ValueError('Reviewed status requires HTTPS evidence URL')
    date.fromisoformat(record['reviewedAt'])
    coords=record.get('coordinates')
    if not isinstance(coords,list) or len(coords)!=2 or not all(isinstance(v,(int,float)) and not isinstance(v,bool) and math.isfinite(v) and abs(v)<=16384 for v in coords):
        raise ValueError('Reviewed status requires original coordinates')

def review(pin,record=None):
    refs=pin.get('sourceComparisons') or ([pin['comparison']] if pin.get('comparison') else [])
    distances=[r['distance'] for r in refs if isinstance(r.get('distance'),(int,float)) and not isinstance(r['distance'],bool) and math.isfinite(r['distance']) and r['distance']>=0]
    name_agreement=any(r.get('matchMethod') in ('Name','Reviewed Alias') and isinstance(r.get('distance'),(int,float)) and not isinstance(r['distance'],bool) and 0<=r['distance']<=15 for r in refs)
    conflict=any(d>50 for d in distances)
    result={'status':'needs_verification','sourceCount':1+int(bool(refs)), 'maxDisagreement':max(distances,default=None),'sourceEvidence':pin.get('verification') or 'unknown','referenceScreenshot':bool(pin.get('photoUrl') or pin.get('hasReferenceScreenshot'))}
    if conflict:
        result['status']='conflicting'
    elif name_agreement and not pin.get('communityCandidate'):
        result['status']='cross_referenced'
    if record:
        validate_record(record)
        if record['coordinates']==[pin['x'],pin['y']]:
            result.update({k:record[k] for k in ('status','reviewedAt','evidenceUrl','note','method')})
        else:
            result['staleEvidence']=True
    return result

def apply_reviews(items,ledger):
    if ledger.get('schema')!=1 or not isinstance(ledger.get('records'),dict):
        raise ValueError('Invalid verification ledger')
    records=ledger['records']
    for record in records.values():
        validate_record(record)
    counts=Counter()
    for pin in items:
        pin['verificationReview']=review(pin,records.get(pin['key']))
        counts[pin['verificationReview']['status']]+=1
    if sum(counts.values())!=len(items):
        raise ValueError('Incomplete verification accounting')
    return {status:counts[status] for status in STATUSES}


def conflict_queue(items):
    """Machine-readable review worklist, never a coordinate correction."""
    out=[]
    for pin in items:
        review=pin.get('verificationReview',{})
        if review.get('status') not in ('conflicting','reported_incorrect'):
            continue
        refs=pin.get('sourceComparisons') or ([pin['comparison']] if pin.get('comparison') else [])
        comparisons=[{k:r.get(k) for k in ('id','x','y','distance','source','matchMethod','description','hasReferenceScreenshot')} for r in refs]
        out.append({'key':pin['key'],'name':pin['name'],'category':pin['category'],'coordinates':[pin['x'],pin['y']],'source':pin.get('source'),'status':review['status'],'maxDisagreement':review.get('maxDisagreement'),'comparisons':comparisons})
    return sorted(out,key=lambda r:(-(r['maxDisagreement'] or 0),r['key']))


def integrity_audit(items, ledger):
    """Measure unresolved identity/evidence gaps without changing any pin."""
    by_key = {p['key']: p for p in items}
    records = ledger['records']
    refs = {}
    duplicate_coordinates = Counter()
    broken_candidates = []
    for p in items:
        if not p.get('communityCandidate'):
            duplicate_coordinates[(p['category'], p['x'], p['y'])] += 1
        if p.get('communityCandidate') and p.get('sourceId'):
            refs.setdefault(p['sourceId'], set()).add(p['key'])
        for ref in p.get('sourceComparisons') or ([p['comparison']] if p.get('comparison') else []):
            if ref.get('id'):
                refs.setdefault(ref['id'], set()).add(p['key'])
        for candidate in p.get('identityReview', {}).get('candidates', []):
            target = by_key.get(candidate.get('key'))
            if not target or target['key'] == p['key'] or abs(candidate['distance'] - math.hypot(p['x']-target['x'], p['y']-target['y'])) > 0.51:
                broken_candidates.append({'key': p['key'], 'candidate': candidate.get('key')})
    stale = sorted(k for k, r in records.items() if k in by_key and r['coordinates'] != [by_key[k]['x'], by_key[k]['y']])
    orphaned = sorted(set(records) - set(by_key))
    return {
        'sourceIdentities': len(refs),
        'multipleSourceIdentityLinks': sum(len(keys)>1 for keys in refs.values()),
        'overlappingPrimaryPins': sum(n-1 for n in duplicate_coordinates.values() if n>1),
        'invalidIdentityCandidates': broken_candidates,
        'reviewedEvidenceRecords': len(records),
        'staleEvidenceKeys': stale,
        'orphanedEvidenceKeys': orphaned,
        'note': 'Overlapping coordinates and multiple source links require review; they are not proven duplicates.'
    }
