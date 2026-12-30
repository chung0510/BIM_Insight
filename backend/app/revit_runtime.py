"""Revit65 workflow: Mongo owns accounts/classes, Supabase owns assessment history."""
import asyncio
import copy
from contextlib import contextmanager
from datetime import datetime, timezone
from decimal import Decimal
import hashlib
import json
from typing import Literal
from pathlib import Path
import re
import shutil
from threading import Event
from uuid import uuid4

from fastapi import HTTPException
from pydantic import AwareDatetime, BaseModel, ConfigDict, Field, model_validator
from pymongo.errors import DuplicateKeyError

from app.access import actor_context
from app.ai import MODEL
from app.practice import PracticeStore
from app.projects import utc_now
from app.project_cleanup import project_data_lock
from app.revit65_contract import load_profile, number, validate_report, fingerprint, MAX_JSON_BYTES, ReportValidationError
from app.revit_cloud import configured_revit_cloud


HEX32=r'^[a-f0-9]{32}$'
UNSET=object()
REVIEW_AUTHORITY='user_delegated_review_v1'
REVIEW_DISCLAIMER='Bộ 65 tiêu chí được duyệt theo ủy quyền của người dùng. AI rà soát và duyệt dựa trên minh chứng; không cần chờ giảng viên. Mục thiếu minh chứng giữ chưa đánh giá. Điểm tự kiểm cá nhân và kết quả đã công bố của lớp được ghi riêng.'
REVIEW_SCORING_POLICY='52 mục tính bằng dữ kiện; 13 mục rà soát theo ủy quyền với mốc 0%, 50% hoặc 100% và căn cứ riêng. Chỉ có tổng /100 khi đủ 65 điểm thành phần.'


class RevitAssignmentCreate(BaseModel):
    model_config=ConfigDict(extra='forbid',str_strip_whitespace=True)
    title:str=Field(min_length=2,max_length=160)
    instructions:str=Field(min_length=2,max_length=10000)
    class_id:str=Field(pattern=HEX32)
    due_at:AwareDatetime|None=None
    require_template:bool=True


class RevitSubmissionCreate(BaseModel):
    model_config=ConfigDict(extra='forbid')
    id:str=Field(pattern=HEX32)
    review_id:str=Field(pattern=HEX32)


class RevitGradeCreate(BaseModel):
    model_config=ConfigDict(extra='forbid',str_strip_whitespace=True)
    id:str=Field(pattern=HEX32)
    expected_revision:int=Field(ge=0,le=1000000)
    published:bool=False
    feedback:str=Field(default='',max_length=4000)
    # Keep raw numeric types until number() rejects booleans/non-finite values.
    manual_scores:list[dict]=Field(default_factory=list,max_length=13)
    automatic_overrides:list[dict]=Field(default_factory=list,max_length=52)


class RevitAnalysisCreate(BaseModel):
    model_config=ConfigDict(extra='forbid')
    criterion_ids:list[str]|None=Field(default=None,min_length=1,max_length=8)
    # Scope agreed with the supervisor (2026-12-27): the rule grades, Qwen only explains, and the
    # LoRA adapter is an experiment. Base Qwen is the default; 'auto' from older clients means base.
    model_mode:Literal['base','auto','experimental_adapter']='base'
    analysis_type:Literal['criteria','overall']='criteria'

    @model_validator(mode='after')
    def whole_report_has_no_selection(self):
        if self.analysis_type=='overall' and self.criterion_ids is not None:
            raise ValueError('overall uses all 65 criteria')
        return self


class RevitRuleFeedbackCreate(BaseModel):
    model_config=ConfigDict(extra='forbid')
    criterion_ids:list[str]=Field(min_length=1,max_length=8)


def grade_record(validated,scores,automatic_overrides=None):
    profile,_=load_profile()
    definitions={d['id']:d for d in profile['criteria'] if d['mode']=='manual'}
    criteria=copy.deepcopy(validated['criteria'])
    by_id={r['id']:r for r in criteria}
    seen=set()
    try:
        for score in scores:
            if not isinstance(score,dict) or set(score)-{'id','points','note'}:raise ValueError
            code=score.get('id')
            if code not in definitions or code in seen:raise ValueError
            seen.add(code)
            points=score.get('points')
            note=score.get('note','')
            if not isinstance(note,str) or len(note)>2000:raise ValueError
            by_id[code]['review_note']=note.strip()
            if points is None:continue
            value=number(points)
            allowed={number(level['fraction'])*number(definitions[code]['max_points']) for level in definitions[code]['scoring_levels']}
            if value not in allowed or not note.strip():raise ValueError
            by_id[code].update(points=float(value),status='manual_reviewed',review_note=note.strip())
    except (ValueError,TypeError,KeyError):raise HTTPException(422,'revit_manual_score_invalid') from None
    from app.revit_grading import apply_automatic_overrides
    overrides=apply_automatic_overrides(criteria,automatic_overrides if automatic_overrides is not None else [],validated['source']['sha256'])
    assessed=[r for r in criteria if r['points'] is not None]
    earned=sum((number(r['points']) for r in assessed),Decimal(0))
    maximum=sum((number(r['max_points']) for r in assessed),Decimal(0))
    complete=len(assessed)==65
    normalized=[{'id':code,'points':by_id[code]['points'],'note':by_id[code].get('review_note','')} for code in definitions]
    return {'manual_scores':normalized,'automatic_overrides':overrides,'criteria':criteria,'summary':{'earned':float(earned),'assessed_max':float(maximum),
            'assessed_count':len(assessed),'complete':complete,'total_points':float(earned) if complete else None}}


def safe_name(value,extension):
    name=Path((value or '').replace('\\','/')).name
    if not name or len(name)>220 or name.lower().rsplit('.',1)[-1]!=extension or any(ord(c)<32 for c in name):
        raise HTTPException(422,'revit_file_invalid')
    return name


class RevitStore:
    def __init__(self,projects,ai):
        self.projects,self.ai,self.db,self.access=projects,ai,projects.database,projects.access
        self.directory=projects.directory
        self.practice=PracticeStore(projects,ai)
        self.error=None
        try:self.cloud=configured_revit_cloud(self.directory)
        except ValueError:self.cloud=None;self.error='revit_cloud_configuration_invalid'

    @property
    def owner_key(self):
        actor=self.access.actor
        if not actor.get('realm_id'):raise HTTPException(409,'account_realm_missing')
        return actor['realm_id']+':'+actor['id']

    def require_cloud(self):
        if self.cloud is None:raise HTTPException(409,self.error or 'revit_cloud_not_configured')
        return self.cloud

    def profile(self):
        profile,sha=load_profile()
        from app.revit_plan import PLAN_PROFILE_ALIAS,TEMPLATE_ID,load_template_profile
        template={'id':TEMPLATE_ID,'version':'1.0.0','available':False}
        try:
            definition,digest=load_template_profile()
            template.update(available=True,sha256=digest,title=definition.get('title','Bài kiến trúc nhà hai tầng'))
        except (OSError,ValueError):pass
        return {**profile,'sha256':sha,'disclaimer':REVIEW_DISCLAIMER,'scoring_policy':REVIEW_SCORING_POLICY,'review_authority':REVIEW_AUTHORITY,'awaiting_instructor':False,
                'plan_profile_alias':PLAN_PROFILE_ALIAS,'interchange_versions':['2.1.0','2.2.0'],'assignment_template':template}

    def status(self):
        import sys
        from app.revit_feedback import INPUT_TOKENS,OUTPUT_TOKENS
        error=self.error
        available=False
        if self.cloud:
            try:available=self.cloud.rpc('ping').get('ready') is True
            except HTTPException as e:error=e.detail
        return {'configured':self.cloud is not None,'available':available,'mode':'desktop_gateway_required' if getattr(sys,'frozen',False) else 'backend_service' if self.cloud else 'unconfigured',
                'error':error if self.cloud else error or 'revit_cloud_not_configured','profile_id':self.profile()['id'],'profile_version':'1.0.0',
                'ai':{**self.ai.status(),'fine_tuned':bool(self.ai.config and self.ai.config.revit_adapter),
                      'adapter_scope':'revit65_feedback_v1' if self.ai.config and self.ai.config.revit_adapter else None,
                      'adapter_status':'experimental' if self.ai.config and self.ai.config.revit_adapter else None,
                      'adapter_default':False,'adapter_criterion_limit':1,'input_token_limit':INPUT_TOKENS,'output_token_limit':OUTPUT_TOKENS}}

    def rpc(self,operation,**payload):return self.require_cloud().rpc(operation,payload)

    def own_review(self,identifier):
        if not re.fullmatch(HEX32,identifier):raise HTTPException(404,'revit_review_not_found')
        row=self.rpc('review_get',id=identifier,owner_key=self.owner_key)
        if row is None:raise HTTPException(404,'revit_review_not_found')
        return row

    @staticmethod
    def public_review(row,full=True):
        value={k:v for k,v in row.items() if k not in {'owner_key','raw_report','validated','files'}}
        value['files']=[{k:v for k,v in f.items() if k!='relative'} for f in row.get('files',[])]
        v=row['validated']
        value.update(input_schema_version=v.get('input_schema_version','2.2.0'),assignment_conformance=v.get('assignment_conformance'))
        if full:
            value.update(criteria=v['criteria'],local_manual_reviews=v['local_manual_reviews'],
                         summary={k:v[k] for k in ['automatic_earned','automatic_assessed_max','automatic_assessed','manual_pending','total_points']})
            # Personal use is authorized; the canonical import and classroom grade remain separate.
            scores=[{k:r[k] for k in ['id','points']}|{'note':r['note']} for r in v['local_manual_reviews']]
            value['delegated_assessment']={**grade_record(v,scores),'authority':REVIEW_AUTHORITY,
                'reviewers':sorted({r['reviewer'] for r in v['local_manual_reviews']}),'expert_accepted':False,'awaiting_instructor':False}
        return value

    def reviews(self,offset,limit):
        result=self.rpc('reviews_list',owner_key=self.owner_key,offset=offset,limit=limit)
        return {**result,'items':[self.public_review(r,False) for r in result['items']]}

    @staticmethod
    def validate_upload(raw):
        from app.revit_plan import normalize_plan_report,assignment_conformance
        try:
            if len(raw)>MAX_JSON_BYTES:raise ValueError
            report=json.loads(raw,parse_constant=lambda _:(_ for _ in ()).throw(ValueError('nonfinite')))
            validated=validate_report(normalize_plan_report(report))
            validated['input_schema_version']=report.get('schema_version')
            validated['assignment_conformance']=assignment_conformance(report,validated)
        except ReportValidationError as error:raise HTTPException(422,error.code) from None
        except (ValueError,TypeError,KeyError):raise HTTPException(422,'revit_report_invalid') from None
        return report,validated

    def ingest(self,raw,files,work,*,session,native_capture=None):
        owner=self.owner_key
        def authorize():
            with self.fresh_actor(session):
                if self.owner_key!=owner:raise HTTPException(403,'revit_owner_changed')
        report,validated=self.validate_upload(raw)
        source=next((f for f in files if f['kind']=='rvt'),None)
        if source and source['sha256']!=validated['source']['sha256']:raise HTTPException(422,'revit_source_mismatch')
        digest=hashlib.sha256(raw).hexdigest()
        intent=json.dumps({'report':digest,'files':sorted((f['kind'],f['sha256']) for f in files)},sort_keys=True)
        identifier=hashlib.sha256((self.owner_key+':'+intent).encode()).hexdigest()[:32]
        existing=self.rpc('review_get',id=identifier,owner_key=self.owner_key)
        authorize()
        if existing:return self.public_review(existing)
        prefix='revit/'+hashlib.sha256(self.owner_key.encode()).hexdigest()[:32]+'/'+identifier
        references=[]
        for f in files:
            authorize()
            relative=prefix+'/'+f['id']+'.'+f['kind']
            path=(self.directory/relative).resolve()
            if not path.is_relative_to(self.directory.resolve()):raise HTTPException(422,'storage_path_invalid')
            path.parent.mkdir(parents=True,exist_ok=True)
            if path.exists():
                if fingerprint(path)!=f['sha256']:raise HTTPException(409,'revit_file_conflict')
            else:shutil.copy2(work/f['id'],path)
            references.append({**f,'relative':relative})
        row={'id':identifier,'owner_key':self.owner_key,'owner_id':self.access.actor['id'],'created_at':validated['created_at'],
             'file_name':validated['source']['file_name'],'source_sha256':validated['source']['sha256'],'source_matched':bool(source),
             'native_report_id':report['id'],'report_sha256':digest,'rubric_id':validated['rubric_id'],'rubric_version':validated['rubric_version'],
             'rubric_sha256':validated['rubric_sha256'],'trust':validated['trust'],'expert_accepted':False,'raw_report':report,'validated':validated,'files':references}
        if native_capture is not None:row['native_capture']=native_capture
        authorize()
        saved=self.rpc('review_put',record=row)
        self.access.audit(self.access.actor['id'],'revit_review_imported',identifier)
        return self.public_review(saved)

    def assignment(self,identifier,edit=False):
        role=self.practice.role('teacher' if edit else None)
        row=self.db.revit_assignments.find_one({'_id':identifier})
        if row is None:
            legacy=self.db.practice_assignments.find_one({'_id':identifier})
            if legacy is not None and legacy.get('class_id'):
                # Reuse the original assignment ID and recipient checks. Never rewrite its
                # historical project rubric or move submissions between storage systems.
                self.practice.assignment(identifier)
                row=self.class_assignment(legacy)
        if row is None:raise HTTPException(404,'revit_assignment_not_found')
        room=self.practice.classes.require(row['class_id'],edit)
        if role=='teacher' and row['teacher_id']!=self.access.actor['id']:raise HTTPException(404,'revit_assignment_not_found')
        return row,room

    def class_assignment(self,row):
        profile=self.profile()
        return {key:row.get(key) for key in ['_id','title','instructions','class_id','teacher_id','teacher_name','due_at','created_at']}|{
            'origin':'practice','require_template':False,'rubric_id':profile['id'],
            'rubric_version':profile['version'],'rubric_sha256':profile['sha256']}

    def public_assignment(self,row,room=None):
        room=room or self.practice.classes.require(row['class_id'])
        return {**{k:v for k,v in row.items() if k!='_id'},'id':row['_id'],'class_context':self.practice.classes.context(room)}

    def assignments(self,offset,limit,class_id=None):
        role=self.practice.role()
        query={'teacher_id':self.access.actor['id']} if role=='teacher' else {'class_id':{'$in':self.practice.classes.student_class_ids()}}
        if class_id:
            self.practice.classes.require(class_id)
            query['class_id']=class_id
        legacy_query=self.practice.assignment_filter(class_id)
        if not class_id:legacy_query['class_id']={'$in':self.practice.classes.student_class_ids()} if role=='student' else {'$ne':None}
        # At most offset+limit from each ordered collection is needed for a stable union.
        size=offset+limit
        rows=list(self.db.revit_assignments.find(query).sort([('created_at',-1),('_id',1)]).limit(size))
        rows += [self.class_assignment(r) for r in self.db.practice_assignments.find(legacy_query).sort([('created_at',-1),('_id',1)]).limit(size)]
        rows.sort(key=lambda r:r['_id']);rows.sort(key=lambda r:r['created_at'],reverse=True)
        total=self.db.revit_assignments.count_documents(query)+self.db.practice_assignments.count_documents(legacy_query)
        return {'items':[self.public_assignment(r) for r in rows[offset:offset+limit]],'total':total,'offset':offset,'limit':limit}

    def create_assignment(self,payload):
        self.practice.role('teacher');self.require_cloud()
        with project_data_lock(self.db) as check:
            room=self.practice.classes.require(payload.class_id,True)
            if not self.practice.classes.active_ids(room['_id']):raise HTTPException(422,'practice_students_invalid')
            row={'_id':uuid4().hex,**payload.model_dump(mode='json'),'teacher_id':self.access.actor['id'],'teacher_name':self.access.actor['display_name'],
                 'created_at':utc_now(),'rubric_id':self.profile()['id'],'rubric_version':'1.0.0','rubric_sha256':self.profile()['sha256']}
            check();self.db.revit_assignments.create_index([('class_id',1),('created_at',-1)]);self.db.revit_assignments.insert_one(row)
            self.access.audit(self.access.actor['id'],'revit_assigned',row['_id'])
            for uid in self.practice.classes.active_ids(room['_id']):
                self.practice.classes.notify(uid,'revit_assignment_created',row['_id'],'Bài Revit mới',row['title'],assignment_id=row['_id'],class_id=room['_id'])
            return self.public_assignment(row,room)

    def submit(self,assignment_id,payload):
        self.practice.role('student')
        with project_data_lock(self.db) as check:
            task,room=self.assignment(assignment_id)
            if room['archived']:raise HTTPException(409,'class_archived')
            review=self.own_review(payload.review_id)
            if not review['source_matched']:raise HTTPException(422,'revit_source_required')
            if task.get('require_template',False):
                from app.revit_plan import assignment_conformance
                state=assignment_conformance(review['raw_report'],review['validated'])
                if not state['template_verified']:raise HTTPException(422,'revit_template_required')
            old=self.db.revit_submissions.find_one({'_id':payload.id})
            if old:
                if any(old[k]!=v for k,v in {'student_id':self.access.actor['id'],'assignment_id':assignment_id,'review_id':payload.review_id}.items()):raise HTTPException(409,'revit_submission_conflict')
                return self.public_submission(old)
            moment=utc_now();due=task.get('due_at')
            row={'_id':payload.id,'assignment_id':assignment_id,'assignment_title':task['title'],'class_id':task['class_id'],'teacher_id':task['teacher_id'],
                 'student_id':self.access.actor['id'],'student_name':self.access.actor['display_name'],'owner_key':self.owner_key,
                 'review_id':payload.review_id,'file_name':review['file_name'],'attempt':self.db.revit_submissions.count_documents({'assignment_id':assignment_id,'student_id':self.access.actor['id']})+1,
                 'late':bool(due and datetime.fromisoformat(moment)>datetime.fromisoformat(due)),'created_at':moment}
            check();self.db.revit_submissions.create_index([('assignment_id',1),('student_id',1),('created_at',-1)])
            self.db.revit_submissions.insert_one(row)
            self.access.audit(self.access.actor['id'],'revit_submitted',row['_id'])
            self.practice.classes.notify(row['teacher_id'],'revit_submitted',row['_id'],'Bài Revit mới nộp',row['assignment_title'],assignment_id=assignment_id,class_id=row['class_id'],submission_id=row['_id'])
            return self.public_submission(row)

    def submission(self,identifier,edit=False):
        role=self.practice.role('teacher' if edit else None)
        row=self.db.revit_submissions.find_one({'_id':identifier})
        if row is None or row['teacher_id' if role=='teacher' else 'student_id']!=self.access.actor['id']:
            raise HTTPException(404,'revit_submission_not_found')
        self.assignment(row['assignment_id'],edit)
        return row

    def grade_for(self,row):
        return self.rpc('grade_get',submission_id=row['_id'],owner_key=row['owner_key'],published_only=self.access.actor['role']!='teacher')

    def public_submission(self,row,grade=UNSET):
        return {**{k:v for k,v in row.items() if k not in {'_id','owner_key'}},'id':row['_id'],'grade':self.grade_for(row) if grade is UNSET else grade}

    def submissions(self,offset,limit,assignment_id=None,class_id=None,published=None):
        role=self.practice.role()
        query={'teacher_id' if role=='teacher' else 'student_id':self.access.actor['id']}
        if role=='student':query['class_id']={'$in':self.practice.classes.student_class_ids()}
        if class_id:
            self.practice.classes.require(class_id);query['class_id']=class_id
        if assignment_id:
            task,_=self.assignment(assignment_id)
            if class_id and task['class_id']!=class_id:raise HTTPException(404,'revit_assignment_not_found')
            query['assignment_id']=assignment_id
        if published is not None:
            # Existing submissions may predate Mongo lifecycle flags. Resolve the
            # published view from canonical grades so old feedback is still visible.
            found=[];total=0;batch=[]
            def collect(rows):
                nonlocal total
                grades=self.rpc('grades_latest',submission_ids=[r['_id'] for r in rows],published_only=role!='teacher')
                for row in rows:
                    grade=grades.get(row['_id'])
                    if bool(grade and grade.get('published'))==published:
                        if offset<=total<offset+limit:found.append(self.public_submission(row,grade))
                        total+=1
            for row in self.db.revit_submissions.find(query).sort([('created_at',-1),('_id',1)]):
                batch.append(row)
                if len(batch)==100:collect(batch);batch=[]
            if batch:collect(batch)
            return {'items':found,'total':total,'offset':offset,'limit':limit}
        rows=list(self.db.revit_submissions.find(query).sort([('created_at',-1),('_id',1)]).skip(offset).limit(limit))
        grades=self.rpc('grades_latest',submission_ids=[r['_id'] for r in rows],published_only=role!='teacher') if rows else {}
        return {'items':[self.public_submission(r,grades.get(r['_id'])) for r in rows],'total':self.db.revit_submissions.count_documents(query),'offset':offset,'limit':limit}

    def submission_detail(self,identifier):
        row=self.submission(identifier)
        review=self.rpc('review_get',id=row['review_id'],owner_key=row['owner_key'])
        if review is None:raise HTTPException(409,'revit_review_missing')
        grade=self.grade_for(row)
        return {'submission':self.public_submission(row,grade),'review':self.public_review(review),'grade':grade}

    @contextmanager
    def fresh_actor(self,session):
        actor=self.access.authenticate(session)
        if actor.get('must_change_password'):raise HTTPException(403,'password_change_required')
        context=actor_context.set(actor)
        try:yield
        finally:actor_context.reset(context)

    def grade(self,identifier,payload,session):
        with project_data_lock(self.db) as check:
            row=self.submission(identifier,True)
            review=self.rpc('review_get',id=row['review_id'],owner_key=row['owner_key'])
            if review is None:raise HTTPException(409,'revit_review_missing')
            result=grade_record(review['validated'],payload.manual_scores,payload.automatic_overrides)
            current=self.grade_for(row)
            if current and current.get('published') and not payload.published:raise HTTPException(409,'revit_published_draft_forbidden')
            record={'id':payload.id,'submission_id':identifier,'review_id':row['review_id'],'owner_key':row['owner_key'],
                    'revision':payload.expected_revision+1,'published':payload.published,'feedback':payload.feedback,**result,
                    'reviewer_id':self.access.actor['id'],'reviewer_name':self.access.actor['display_name'],'created_at':utc_now(),'expert_accepted':False}
            with self.fresh_actor(session):
                self.submission(identifier,True)
                check();saved=self.rpc('grade_put',record=record,expected_revision=payload.expected_revision)
                # The score stays canonical in Supabase. Mongo stores only the lifecycle
                # flags needed for classroom counters and inbox filtering.
                self.db.revit_submissions.update_one({'_id':identifier},{'$set':{'grade_published':bool(saved['published']),'grade_revision':saved['revision']}})
                self.access.audit(self.access.actor['id'],'revit_grade_published' if payload.published else 'revit_grade_saved',identifier)
                if saved['published']:
                    self.practice.classes.notify(row['student_id'],'revit_grade_published',identifier+':'+str(saved['revision']),
                        'Đã có phản hồi bài Revit',row['assignment_title'],assignment_id=row['assignment_id'],class_id=row['class_id'],submission_id=identifier)
                return saved

    def file(self,review,file_id):
        record=next((r for r in review['files'] if r['id']==file_id),None)
        if record is None:raise HTTPException(404,'revit_file_not_found')
        expected='revit/'+hashlib.sha256(review['owner_key'].encode()).hexdigest()[:32]+'/'+review['id']+'/'+record['id']+'.'+record['kind']
        if record['relative']!=expected:raise HTTPException(409,'revit_file_invalid')
        path=self.projects.ensure_local(record['relative'])
        if not path.is_file() or fingerprint(path)!=record['sha256']:raise HTTPException(409,'revit_file_missing')
        return path,record['name']

    def sync(self,identifier):
        review=self.own_review(identifier)
        if self.projects.storage is None:raise HTTPException(409,'storage_not_configured')
        with project_data_lock(self.db) as check:
            files=[]
            for record in review['files']:
                check();self.own_review(identifier)
                receipt=self.projects.storage.backup_file('revit:'+identifier,record['relative'],Event())
                files.append({k:v for k,v in receipt.items() if k!='relative'})
            return {'files':files,'synced':len(files)}

    def analyses(self,identifier,offset=0,limit=20,*,submission=False):
        if submission:
            row=self.submission(identifier,True)
            review_id,scope=row['review_id'],'submission:'+identifier
        else:
            self.own_review(identifier)
            review_id,scope=identifier,'personal'
        return self.rpc('analyses_list',review_id=review_id,reviewer_key=self.owner_key,scope=scope,offset=offset,limit=limit)

    def rule_feedback(self,identifier,payload,submission=False):
        """Instant deterministic feedback; recomputed on demand and never stored as a Qwen analysis."""
        from app.revit_feedback import build_evidence
        from app.revit_guidance import RULE_ENGINE,build_guidance,public_guidance,rule_feedback
        if submission:
            task=self.submission(identifier,True)
            review=self.rpc('review_get',id=task['review_id'],owner_key=task['owner_key'])
        else:review=self.own_review(identifier)
        if review is None:raise HTTPException(404,'revit_review_not_found')
        guidance=build_guidance(build_evidence(review['validated'],payload.criterion_ids))
        return {'proposal':rule_feedback(guidance),'guidance':public_guidance(guidance),'model':dict(RULE_ENGINE),
                'analysis_type':'criteria','persisted':False,'requires_review':True,'expert_accepted':False,'created_at':utc_now()}

    async def analyze(self,request,identifier,payload,submission=False):
        from app.revit_feedback import build_evidence,retry_messages,INPUT_TOKENS,OUTPUT_TOKENS
        from app.revit_overall import build_overall_evidence
        from app.revit_guidance import build_guidance,prompt_messages,validate_feedback,public_guidance
        from app.revit_feedback_quality import validate_summary,VERSION as summary_policy_version
        self.ai.require_runtime()
        async with self.ai.inspections.slot:
            task=await asyncio.to_thread(self.submission,identifier,True) if submission else None
            review=await asyncio.to_thread(self.rpc,'review_get',id=task['review_id'],owner_key=task['owner_key']) if task else await asyncio.to_thread(self.own_review,identifier)
            if review is None:raise HTTPException(404,'revit_review_not_found')
            overall=payload.analysis_type=='overall'
            if overall:
                current=await asyncio.to_thread(self.grade_for,task) if task else None
                scores=current['manual_scores'] if current else [] if task else [
                    {'id':r['id'],'points':r['points'],'note':r['note']} for r in review['validated']['local_manual_reviews']]
                context={'kind':('class_published' if current['published'] else 'class_draft') if current else 'class_ungraded' if task else 'personal',
                         'grade_id':current['id'] if current else None}
                evidence=build_overall_evidence(review['validated'],grade_record(review['validated'],scores,current.get('automatic_overrides',[]) if current else []),context)
            else:
                evidence=build_evidence(review['validated'],payload.criterion_ids)
            adapter_mode=False
            if payload.model_mode=='experimental_adapter':
                if overall or len(evidence['criteria'])!=1 or not (self.ai.config and self.ai.config.revit_adapter):
                    raise HTTPException(422,'revit_adapter_unavailable')
                adapter_mode='revit65'
            guidance=build_guidance(evidence)
            messages=prompt_messages(guidance,compact=bool(adapter_mode))
            knowledge=None
            if not adapter_mode:
                from app.revit_knowledge import retrieve_knowledge,augment_messages,knowledge_snapshot
                cards=retrieve_knowledge([r['id'] for r in evidence['criteria']])
                messages=augment_messages(messages,cards)
                knowledge=knowledge_snapshot(cards)
            for attempt in range(2):
                result=await self.ai.infer(request,messages,INPUT_TOKENS,OUTPUT_TOKENS,use_adapter=adapter_mode)
                try:
                    proposal=validate_feedback(result.get('text',''),guidance)
                    validate_summary(proposal,guidance)
                except HTTPException as error:
                    if attempt:raise
                    reason=(error.headers or {}).get('X-BIM-AI-Reason','schema')
                    messages=retry_messages(messages,reason,compact=bool(adapter_mode))
                    if reason=='grounding':
                        messages[0]['content']+=' Copy the supplied criterion observation including its measured value and threshold; use its concrete suggestion. Do not swap values or infer missing geometry.'
                    continue
                self.ai.validate_metrics(result,INPUT_TOKENS,OUTPUT_TOKENS)
                model=self.ai.model_provenance(result,use_adapter=adapter_mode)
                result={**result,'feedback_validation':{'summary_policy':summary_policy_version,'attempts':attempt+1}}
                if await request.is_disconnected():raise HTTPException(499,'inspection_cancelled')
                return await asyncio.to_thread(self.save_analysis,request.headers.get('x-bim-session',''),identifier,review,evidence,proposal,result,submission,model,payload.analysis_type,knowledge,public_guidance(guidance))

    def save_analysis(self,session,identifier,review,evidence,proposal,result,submission,model,analysis_type='criteria',knowledge=None,guidance=None):
        with project_data_lock(self.db) as check:
            context=None
            try:
                actor=self.access.authenticate(session)
                if actor.get('must_change_password'):raise HTTPException(403,'password_change_required')
                context=actor_context.set(actor)
                if submission:
                    row=self.submission(identifier,True)
                    if row['review_id']!=review['id']:raise HTTPException(409,'revit_review_changed')
                else:self.own_review(identifier)
                # The cloud read above can outlive logout/revocation; check again at the write boundary.
                fresh=self.access.authenticate(session)
                if fresh.get('must_change_password'):raise HTTPException(403,'password_change_required')
                actor_context.set(fresh)
                if submission:
                    row=self.submission(identifier,True)
                    if analysis_type=='overall':
                        current=self.grade_for(row)
                        if (current['id'] if current else None)!=evidence['overview']['assessment']['grade_id']:
                            raise HTTPException(409,'revit_review_changed')
                        # Recheck auth after the extra cloud read as well.
                        fresh=self.access.authenticate(session)
                        if fresh.get('must_change_password'):raise HTTPException(403,'password_change_required')
                        actor_context.set(fresh);self.submission(identifier,True)
                saved={'id':uuid4().hex,'review_id':review['id'],'reviewer_key':self.owner_key,'scope':'submission:'+identifier if submission else 'personal',
                       'proposal':proposal,'evidence_signature':evidence['signature'],'model':model,
                       'metrics':result['metrics'],'created_at':utc_now(),'requires_review':True,'expert_accepted':False,'analysis_type':analysis_type}
                if analysis_type=='overall':saved['overview']=evidence['overview']
                if knowledge is not None:saved['knowledge']=knowledge
                if guidance is not None:saved['guidance']=guidance
                if result.get('feedback_validation') is not None:saved['validation']=copy.deepcopy(result['feedback_validation'])
                check();return self.rpc('analysis_put',record=saved)
            finally:
                if context is not None:actor_context.reset(context)
