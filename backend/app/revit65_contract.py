"""Validate local Revit exports and prepare private development imports, never official grades."""
from collections import Counter
from datetime import datetime
from decimal import Decimal
import hashlib
import json
import math
from pathlib import Path
import re
import sys
from uuid import UUID

ROOT = Path(__file__).resolve().parents[2]
PROFILE = Path(__file__).with_name('revit65-profile.json') if getattr(sys, 'frozen', False) else ROOT/'revit-addin/rubric/bim-insight-arch-65-v1.json'
PROFILE_SHA256 = '81e23e778541b2f0023c1303e99e2b4cc3823c11ff2921b49d3b23fca6c8727c'
MAX_JSON_BYTES = 16*1024*1024


class ReportValidationError(ValueError):
    def __init__(self,code,message):
        super().__init__(message)
        self.code=code


def fingerprint(path):
    with Path(path).open('rb') as stream:
        return hashlib.file_digest(stream,'sha256').hexdigest()


def read_json(path):
    data=Path(path).read_bytes()
    if len(data)>MAX_JSON_BYTES:raise ValueError('JSON exceeds the development import limit')
    def reject(value):raise ValueError('Non-finite JSON number: '+value)
    return json.loads(data,parse_constant=reject)


def load_profile():
    data=PROFILE.read_bytes()
    sha=hashlib.sha256(data).hexdigest()
    if sha!=PROFILE_SHA256:raise ValueError('The adopted V1 profile changed; use a new version and validator')
    return json.loads(data),sha


def number(value):
    if type(value) not in (int,float):raise ValueError('A finite JSON number is required')
    try:finite=math.isfinite(value)
    except OverflowError:raise ValueError('A finite JSON number is required') from None
    if not finite:raise ValueError('A finite JSON number is required')
    return Decimal(str(value))


def require(condition,message):
    if not condition:raise ValueError(message)


def validate_report(report):
    """Check source binding and recompute machine scores; local manual notes remain unverified."""
    profile,sha=load_profile()
    require(isinstance(report,dict),'Report must be an object')
    require(report.get('schema_version')=='2.2.0' and report.get('format')=='bim_insight_revit_review_v1','Unsupported Revit contract')
    require(re.fullmatch(r'[a-f0-9]{32}',report.get('id','')),'Invalid report ID')
    require(report.get('is_official') is False,'Local reports cannot claim official grading')
    require(all(report.get('rubric_'+key)==profile[key] for key in ('id','version','status')) and report.get('rubric_sha256')==sha,'Rubric identity/version/hash mismatch')
    try:created=datetime.fromisoformat(report['created_at'].replace('Z','+00:00'))
    except (KeyError,ValueError,TypeError,AttributeError):raise ValueError('Invalid report creation timestamp') from None
    require(created.tzinfo is not None,'Report timestamp must include timezone')
    source=report.get('source',{})
    require(isinstance(source,dict),'Invalid source')
    name=source.get('file_name','')
    require(isinstance(name,str) and bool(re.fullmatch(r'[^/\\:\x00-\x1f]+\.rvt',name,re.I)),'Source must be an RVT base filename')
    if source.get('revit_version')!='2027':
        raise ReportValidationError('revit_source_revit_version','Save a working copy in Revit 2027 and export again')
    if source.get('is_saved') is not True or source.get('is_modified') is not False:
        raise ReportValidationError('revit_source_unsaved','Save a copy, rerun the Add-in and export a fresh JSON for that exact RVT')
    if source.get('version_matched') is not True:
        raise ReportValidationError('revit_source_version_mismatch','Open the saved RVT, rerun the Add-in and export again')
    require(isinstance(source.get('sha256'),str) and bool(re.fullmatch(r'[a-f0-9]{64}',source['sha256'])),'Invalid saved-source SHA-256')
    require(source.get('revit_version')=='2027' and source.get('is_saved') is True
            and source.get('is_modified') is False and source.get('is_family_document') is False
            and source.get('version_matched') is True,'Source is not bound to a saved Revit 2027 project')
    try:document_guid=UUID(source['document_version_guid']);disk_guid=UUID(source['disk_version_guid'])
    except (KeyError,ValueError,TypeError,AttributeError):raise ValueError('Missing source version GUIDs') from None
    require(document_guid==disk_guid and document_guid.int!=0,'Source version GUID mismatch')
    saves=source.get('document_save_number')
    require(type(saves) is int and saves>=0 and type(source.get('disk_save_number')) is int and saves==source['disk_save_number'],'Source save numbers mismatch')
    rows=report.get('results')
    expected={x['id']:x for x in profile['criteria']}
    require(isinstance(rows,list) and len(rows)==65 and all(isinstance(x,dict) and isinstance(x.get('id'),str) for x in rows),'Expected 65 criterion rows')
    by_id={x['id']:x for x in rows}
    require(len(by_id)==65 and set(by_id)==set(expected),'Missing, duplicate or foreign criterion IDs')
    facts=report.get('facts')
    require(isinstance(facts,dict),'Missing measured facts')
    normalized=[];local_reviews=[];earned=Decimal(0);assessed=Decimal(0)
    for definition in profile['criteria']:
        row=by_id[definition['id']]
        require(all(row.get(k)==definition[k] for k in ('title','group','mode')) and number(row.get('max_points'))==number(definition['max_points']),'Criterion definition changed: '+definition['id'])
        evidence=row.get('evidence',[])
        require(isinstance(evidence,list) and len(evidence)<=200,'Invalid evidence list')
        require(all(isinstance(x,dict) and isinstance(x.get('element_id'),str) and bool(re.fullmatch(r'[1-9][0-9]{0,18}',x['element_id'])) and x.get('kind') in ('element','view') and isinstance(x.get('name'),str) for x in evidence),'Invalid evidence reference')
        assessment_reason=None;assessment_note=None
        if definition['mode']=='automatic':
            fact=facts.get(definition['metric'])
            usable=False;measured=None
            if fact is not None:
                require(isinstance(fact,dict) and type(fact.get('complete')) is bool and type(fact.get('population')) is int and fact['population']>=0,'Invalid measured fact')
                value=fact.get('value')
                if value is not None:
                    measured=number(value)
                    require(measured>=0 and measured==measured.to_integral_value(),'Count/flag metrics must be nonnegative integers')
                usable=fact['complete'] and measured is not None and fact['population']>=definition['minimum_population']
            if not usable:
                if fact is None:
                    assessment_reason='missing_fact';assessment_note='Không có dữ kiện cho tiêu chí này. Cần trích xuất lại đúng mô hình nguồn.'
                elif not fact['complete']:
                    assessment_reason='incomplete_fact';assessment_note='Quần thể chưa được đọc đầy đủ. Kiểm tra lỗi nguồn và trích xuất lại trước khi chấm.'
                elif measured is None:
                    assessment_reason='missing_measurement';assessment_note='Có dữ kiện nhưng chưa có số đo hợp lệ để chấm. Cần kiểm tra đối tượng trong mô hình.'
                else:
                    assessment_reason='below_minimum_population'
                    assessment_note=f"Quần thể hiện có {fact['population']} đối tượng; cần ít nhất {definition['minimum_population']} để đánh giá tiêu chí này. Bổ sung đối tượng theo đề rồi kiểm tra lại; chưa tự quy thành đạt hoặc 0 điểm."
                status='not_assessable';points=None;measured=None
            else:
                threshold=number(definition['threshold'])
                passed={'minimum':measured>=threshold,'maximum':measured<=threshold,'equal':measured==threshold}[definition['comparison']]
                status='passed' if passed else 'failed';points=number(definition['max_points']) if passed else Decimal(0)
                earned+=points;assessed+=number(definition['max_points'])
            actual_points=None if row.get('points') is None else number(row['points'])
            actual_measured=None if row.get('measured') is None else number(row['measured'])
            require(row.get('status')==status and actual_points==points and actual_measured==measured,'Machine result does not match facts: '+definition['id'])
        else:
            require(row.get('status') in ('manual_pending','manual_reviewed'),'Invalid local manual status')
            if row['status']=='manual_pending':
                require(row.get('points') is None,'Pending manual score must be null')
                if row.get('review_note'):
                    require(isinstance(row.get('reviewer'),str) and 0<len(row['reviewer'].strip())<=120 and isinstance(row['review_note'],str) and 0<len(row['review_note'].strip())<=2000,'Invalid pending review note')
                    local_reviews.append({'id':row['id'],'points':None,'reviewer':row['reviewer'],'note':row['review_note'],'trust':'local_unverified'})
            else:
                local=number(row.get('points'))
                allowed={number(x['fraction'])*number(definition['max_points']) for x in definition['scoring_levels']}
                require(local in allowed and isinstance(row.get('reviewer'),str) and 0<len(row['reviewer'].strip())<=120 and isinstance(row.get('review_note'),str) and 0<len(row['review_note'].strip())<=2000,'Invalid local manual note')
                local_reviews.append({'id':row['id'],'points':float(local),'reviewer':row['reviewer'],'note':row['review_note'],'trust':'local_unverified'})
            status='manual_pending';points=None;measured=None
        normalized.append({'id':definition['id'],'title':definition['title'],'group':definition['group'],'mode':definition['mode'],
                           'max_points':definition['max_points'],'status':status,'points':None if points is None else float(points),
                           'measured':None if measured is None else float(measured),'evidence':evidence,
                           **({'assessment_reason':assessment_reason,'assessment_note':assessment_note} if assessment_reason else {})})
    require(number(report.get('automatic_earned'))==earned and number(report.get('automatic_assessed_max'))==assessed
            and number(report.get('automatic_max'))==Decimal('76.5'),'Automatic summary does not match criterion scores')
    original_points=[x.get('points') for x in rows]
    expected_total=sum((number(x) for x in original_points),Decimal(0)) if all(x is not None for x in original_points) else None
    actual_total=None if report.get('total_points') is None else number(report['total_points'])
    require(actual_total==expected_total,'A partial report cannot claim a complete total')
    from .revit_evidence import sanitize_manual_evidence
    manual_evidence=sanitize_manual_evidence(report.get('manual_evidence'))
    return {'report_id':report['id'],'rubric_id':profile['id'],'rubric_version':profile['version'],'rubric_sha256':sha,
            'created_at':created.isoformat(),'source':source,'criteria':normalized,'automatic_earned':float(earned),
            'automatic_assessed_max':float(assessed),'automatic_assessed':sum(x['mode']=='automatic' and x['points'] is not None for x in normalized),
            'states':dict(Counter(x['status'] for x in normalized)),'manual_pending':13,'total_points':None,'local_manual_reviews':local_reviews,
            'is_official':False,'expert_accepted':False,'trust':'client_report_validated_not_expert_approved',
            **({'manual_evidence':manual_evidence} if manual_evidence is not None else {})}


def sql_literal(value):
    text=json.dumps(value,ensure_ascii=False,separators=(',',':'),allow_nan=False)
    tag='$bim_'+hashlib.sha256(text.encode()).hexdigest()[:20]+'$'
    while tag in text:tag=tag[:-1]+'x$'
    return tag+text+tag+'::jsonb'
