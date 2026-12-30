from contextlib import contextmanager
import hashlib
import json
from pathlib import Path
import tempfile
from uuid import uuid4

from fastapi import File, HTTPException, Query, Request, UploadFile
from fastapi.responses import FileResponse, JSONResponse

from app.access import actor_context
from app.revit65_contract import MAX_JSON_BYTES
from app.revit_runtime import RevitStore, RevitAssignmentCreate, RevitSubmissionCreate, RevitGradeCreate, RevitAnalysisCreate, RevitRuleFeedbackCreate, safe_name


@contextmanager
def authenticated(store,request):
    actor=store.access.authenticate(request.headers.get('x-bim-session',''))
    if actor.get('must_change_password'):raise HTTPException(403,'password_change_required')
    token=actor_context.set(actor)
    try:yield
    finally:actor_context.reset(token)


def attach_revit_routes(app,projects,ai):
    store=RevitStore(projects,ai)
    app.state.revit=store

    @app.get('/api/revit/status')
    def status():return store.status()

    @app.get('/api/revit/profile')
    def profile():return store.profile()

    @app.get('/api/revit/native/status')
    def native_status():
        from app.revit_native import native_status
        return native_status()

    @app.get('/api/revit/reviews')
    def reviews(offset:int=Query(0,ge=0,le=100000),limit:int=Query(20,ge=1,le=100)):
        return store.reviews(offset,limit)

    @app.post('/api/revit/reviews/validate')
    async def validate_review(report:UploadFile=File(...)):
        safe_name(report.filename,'json')
        raw=await report.read(MAX_JSON_BYTES+1)
        if not raw or len(raw)>MAX_JSON_BYTES:raise HTTPException(413,'revit_report_too_large')
        _,validated=store.validate_upload(raw)
        return {'valid':True,'file_name':validated['source']['file_name'],'sha256':validated['source']['sha256']}

    @app.post('/api/revit/reviews/import',status_code=201)
    async def import_review(request:Request,report:UploadFile=File(...),source:UploadFile|None=File(None),pdfs:list[UploadFile]=File(default=[])):
        import asyncio
        if len(pdfs)>12:raise HTTPException(413,'revit_too_many_pdfs')
        safe_name(report.filename,'json')
        raw=await report.read(MAX_JSON_BYTES+1)
        if not raw or len(raw)>MAX_JSON_BYTES:raise HTTPException(413,'revit_report_too_large')
        store.validate_upload(raw)
        store.require_cloud()
        temp_root=store.directory/'tmp';temp_root.mkdir(parents=True,exist_ok=True)
        with tempfile.TemporaryDirectory(prefix='revit-import-',dir=temp_root) as work_dir:
            work=Path(work_dir);files=[];seen=set()
            for upload,kind,limit in [(report,'json',MAX_JSON_BYTES)]+([(source,'rvt',512*1024*1024)] if source else [])+[(p,'pdf',100*1024*1024) for p in pdfs]:
                name=safe_name(upload.filename,kind)
                identifier=uuid4().hex;size=0;digest=hashlib.sha256()
                with (work/identifier).open('wb') as handle:
                    if kind=='json':handle.write(raw);digest.update(raw);size=len(raw)
                    else:
                        while chunk:=await upload.read(1024*1024):
                            size+=len(chunk)
                            if size>limit:raise HTTPException(413,'revit_file_too_large')
                            if await request.is_disconnected():raise HTTPException(499,'inspection_cancelled')
                            digest.update(chunk);handle.write(chunk)
                if size<=0:raise HTTPException(422,'revit_file_invalid')
                key=(kind,digest.hexdigest())
                if key in seen:continue
                seen.add(key)
                files.append({'id':digest.hexdigest()[:32],'name':name,'kind':kind,'sha256':digest.hexdigest(),'size_bytes':size})
                (work/identifier).rename(work/digest.hexdigest()[:32])
            def finish():
                with authenticated(store,request):return store.ingest(raw,files,work,session=request.headers.get('x-bim-session',''))
            return await asyncio.to_thread(finish)

    @app.post('/api/revit/reviews/extract',status_code=201)
    async def extract_review(request:Request,source:UploadFile=File(...),pdfs:list[UploadFile]=File(default=[])):
        import asyncio
        import shutil
        from app.revit_native import capture_uploaded_rvt
        from app.revit65_contract import fingerprint
        name=safe_name(source.filename,'rvt')
        if len(pdfs)>12:raise HTTPException(413,'revit_too_many_pdfs')
        store.require_cloud()
        temp_root=store.directory/'tmp';temp_root.mkdir(parents=True,exist_ok=True)
        with tempfile.TemporaryDirectory(prefix='revit-native-',dir=temp_root) as work_dir:
            work=Path(work_dir);files=[]
            upload=work/'source.rvt'
            async def stage(stream,path,limit):
                size=0
                with path.open('xb') as handle:
                    while chunk:=await stream.read(1024*1024):
                        size+=len(chunk)
                        if size>limit:raise HTTPException(413,'revit_file_too_large')
                        if await request.is_disconnected():raise HTTPException(499,'inspection_cancelled')
                        handle.write(chunk)
                if not size:raise HTTPException(422,'revit_file_invalid')
            await stage(source,upload,512*1024*1024)
            for pdf in pdfs:
                pdf_name=safe_name(pdf.filename,'pdf')
                path=work/uuid4().hex
                await stage(pdf,path,100*1024*1024)
                digest=await asyncio.to_thread(fingerprint,path)
                identifier=digest[:32]
                if any(f['id']==identifier for f in files):path.unlink();continue
                path.rename(work/identifier)
                files.append({'id':identifier,'name':pdf_name,'kind':'pdf','sha256':digest,'size_bytes':(work/identifier).stat().st_size})
            async with ai.inspections.slot:
                receipt=await capture_uploaded_rvt(request,ai.inspections,upload,work/'capture')
            report_path,snapshot=receipt['report_path'].resolve(),receipt['source_path'].resolve()
            if any(not p.is_relative_to(work.resolve()) or not p.is_file() for p in (report_path,snapshot)):
                raise HTTPException(502,'revit_native_invalid_receipt')
            if report_path.stat().st_size>MAX_JSON_BYTES:raise HTTPException(413,'revit_report_too_large')
            raw=await asyncio.to_thread(report_path.read_bytes)
            store.validate_upload(raw)
            for path,kind,file_name in [(report_path,'json','revit65-report.json'),(snapshot,'rvt',Path(name).stem[:190]+'-Revit2027.rvt')]:
                digest=await asyncio.to_thread(fingerprint,path);identifier=digest[:32]
                await asyncio.to_thread(shutil.copyfile,path,work/identifier)
                files.append({'id':identifier,'name':file_name,'kind':kind,'sha256':digest,'size_bytes':path.stat().st_size})
            if receipt['origin_sha256']!=await asyncio.to_thread(fingerprint,upload):
                raise HTTPException(422,'revit_native_source_mismatch')
            if await request.is_disconnected():raise HTTPException(499,'inspection_cancelled')
            def finish():
                with authenticated(store,request):
                    return store.ingest(raw,files,work,session=request.headers.get('x-bim-session',''),native_capture={'origin_sha256':receipt['origin_sha256'],'origin_file_name':name,'revit_version':'2027'})
            return await asyncio.to_thread(finish)

    @app.get('/api/revit/reviews/{identifier}')
    def review(identifier:str):return store.public_review(store.own_review(identifier))

    @app.get('/api/revit/reviews/{identifier}/export')
    def export_review(identifier:str):
        record=store.own_review(identifier)
        return JSONResponse({'review':store.public_review(record),'source_report':record['raw_report']},headers={'Content-Disposition':f'attachment; filename="revit-{identifier}.json"','Cache-Control':'no-store'})

    @app.get('/api/revit/reviews/{identifier}/export-report')
    def export_report(identifier:str,version:str=Query('2.1.0',pattern=r'^2\.[12]\.0$')):
        import copy
        record=store.own_review(identifier)
        report=copy.deepcopy(record['raw_report']);report['schema_version']=version
        # Round-trip through the complete source/65-criterion validator before delivering interchange.
        store.validate_upload(json.dumps(report,ensure_ascii=False,allow_nan=False).encode())
        return JSONResponse(report,headers={'Content-Disposition':f'attachment; filename="revit65-{version}-{identifier}.json"','Cache-Control':'no-store'})

    @app.get('/api/revit/reviews/{identifier}/files/{file_id}')
    def file(identifier:str,file_id:str):
        path,name=store.file(store.own_review(identifier),file_id)
        return FileResponse(path,filename=name,media_type='application/octet-stream',headers={'Cache-Control':'no-store','X-Content-Type-Options':'nosniff'})

    @app.post('/api/revit/reviews/{identifier}/sync')
    def sync(identifier:str,request:Request):
        with authenticated(store,request):return store.sync(identifier)

    @app.get('/api/revit/reviews/{identifier}/analysis')
    def analyses(identifier:str,offset:int=Query(0,ge=0,le=100000),limit:int=Query(20,ge=1,le=100)):
        return store.analyses(identifier,offset,limit)

    @app.post('/api/revit/reviews/{identifier}/analysis')
    async def analyze(identifier:str,request:Request,payload:RevitAnalysisCreate):
        return await store.analyze(request,identifier,payload)

    @app.post('/api/revit/reviews/{identifier}/rule-feedback')
    def rule_feedback(identifier:str,payload:RevitRuleFeedbackCreate):
        return store.rule_feedback(identifier,payload)

    @app.get('/api/revit/assignments')
    def assignments(offset:int=Query(0,ge=0,le=100000),limit:int=Query(20,ge=1,le=100),class_id:str|None=None):
        return store.assignments(offset,limit,class_id)

    @app.post('/api/revit/assignments',status_code=201)
    def assign(payload:RevitAssignmentCreate,request:Request):
        with authenticated(store,request):return store.create_assignment(payload)

    @app.get('/api/revit/assignments/{identifier}')
    def assignment(identifier:str):
        row,room=store.assignment(identifier)
        return store.public_assignment(row,room)

    @app.post('/api/revit/assignments/{identifier}/submissions',status_code=201)
    def submit(identifier:str,payload:RevitSubmissionCreate,request:Request):
        with authenticated(store,request):return store.submit(identifier,payload)

    @app.get('/api/revit/submissions')
    def submissions(offset:int=Query(0,ge=0,le=100000),limit:int=Query(20,ge=1,le=100),assignment_id:str|None=None,class_id:str|None=None,published:bool|None=None):
        return store.submissions(offset,limit,assignment_id,class_id,published)

    @app.get('/api/revit/submissions/{identifier}')
    def submission(identifier:str):return store.submission_detail(identifier)

    @app.get('/api/revit/submissions/{identifier}/export')
    def export_submission(identifier:str):
        return JSONResponse(store.submission_detail(identifier),headers={'Content-Disposition':f'attachment; filename="revit-submission-{identifier}.json"','Cache-Control':'no-store'})

    @app.get('/api/revit/submissions/{identifier}/files/{file_id}')
    def submission_file(identifier:str,file_id:str):
        row=store.submission(identifier)
        record=store.rpc('review_get',id=row['review_id'],owner_key=row['owner_key'])
        if record is None:raise HTTPException(404,'revit_review_not_found')
        path,name=store.file(record,file_id)
        return FileResponse(path,filename=name,media_type='application/octet-stream',headers={'Cache-Control':'no-store','X-Content-Type-Options':'nosniff'})

    @app.post('/api/revit/submissions/{identifier}/grade')
    def grade(identifier:str,payload:RevitGradeCreate,request:Request):
        with authenticated(store,request):return store.grade(identifier,payload,request.headers.get('x-bim-session',''))

    @app.get('/api/revit/submissions/{identifier}/analysis')
    def submission_analyses(identifier:str,offset:int=Query(0,ge=0,le=100000),limit:int=Query(20,ge=1,le=100)):
        return store.analyses(identifier,offset,limit,submission=True)

    @app.post('/api/revit/submissions/{identifier}/analysis')
    async def analyze_submission(identifier:str,payload:RevitAnalysisCreate,request:Request):
        return await store.analyze(request,identifier,payload,submission=True)

    @app.post('/api/revit/submissions/{identifier}/rule-feedback')
    def submission_rule_feedback(identifier:str,payload:RevitRuleFeedbackCreate):
        return store.rule_feedback(identifier,payload,submission=True)

    return store
