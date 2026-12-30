"""Additional app checks for explicit contradictions in a feedback summary.

This deterministic guard follows schema/grounding validation. It is not a proof
of every natural-language statement and does not assign Revit points.
"""
import re
import unicodedata

from fastapi import HTTPException

VERSION='1.0.0'
_COUNTS=re.compile(r'(\d+)\s+đạt\s*[,;]\s*(\d+)\s+chưa\s+đạt\s*[,;]\s*(\d+)\s+chưa\s+đủ\s+căn\s+cứ')
_DIRECT=re.compile(r'^(?:kết\s+quả\s*[:—-]?\s*)?(?:(?:tiêu\s+chí\s+)?[dm]\d+\s*[:—-]?\s*)?(?:đã\s+)?((?:không|chưa)\s+đạt|đạt)(?:\s+yêu\s+cầu|\s+điều\s+kiện)?\b')

def _plain(text):return ' '.join(unicodedata.normalize('NFC',text).casefold().split())
def _reject():raise HTTPException(422,'ai_output_invalid',headers={'X-BIM-AI-Reason':'unsupported_claim'})

def validate_summary(proposal,detail):
    """Reject explicit count/state/score contradictions; retain grounded paraphrases."""
    summary=_plain(proposal['summary']);rows=detail['criteria']
    if proposal['summary'] in detail.get('summary_options',[]):return proposal
    passed=sum(r['status']=='passed' for r in rows)
    failed=sum(r['status']=='failed' for r in rows)
    unknown=sum(r['status'] in ('manual_pending','not_assessable') for r in rows)
    for match in _COUNTS.finditer(summary):
        if tuple(map(int,match.groups()))!=(passed,failed,unknown):_reject()
    if not detail.get('overall'):
        for match in re.finditer(r'\bđạt\s+(\d+)\s*/\s*(\d+)',summary):
            nearby=summary[max(0,match.start()-35):match.end()+30]
            if not re.search(r'\btiêu\s+chí\b',nearby) or tuple(map(int,match.groups()))!=(passed,len(rows)):_reject()
    if len(rows)==1:
        row=rows[0];state=row['status']
        for clause in re.split(r'[,;:.—]',summary):
            direct=_DIRECT.search(clause.strip())
            if not direct:continue
            assertion=direct.group(1)=='đạt'
            if state in ('manual_pending','not_assessable'):_reject()
            if state in ('passed','failed') and assertion!=(state=='passed'):_reject()
        if row['mode']=='automatic' and row.get('measured') is not None and row.get('unit'):
            unit=re.escape(_plain(row['unit']))
            for match in re.finditer(r'(?:ghi\s+nhận|đã\s+(?:có|đạt|ghi\s+nhận|tìm\s+thấy))\s+(\d+(?:[.,]\d+)?)\s+'+unit,summary):
                if float(match.group(1).replace(',','.'))!=float(row['measured']):_reject()
    return proposal
