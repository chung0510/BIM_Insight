"""Guard the migration scope; executable PostgreSQL cases are emitted for live rollback verification."""
from pathlib import Path
import copy
import json


ROOT = Path(__file__).resolve().parents[2]
MIGRATION = ROOT / 'backend/migrations/20261124133333_revit65_automatic_overrides.sql'
PREVIOUS = ROOT / 'backend/migrations/20261123211420_revit65_feedback_adapter.sql'
PENDING_SHAPE = ROOT / 'backend/migrations/20261124134645_revit65_pending_manual_shape.sql'


def rpc(text):
    return text[text.index('create or replace function public.bim_insight_revit65'):]


def test_override_migration_changes_only_the_grade_row_validation_clause():
    previous = rpc(PREVIOUS.read_text(encoding='utf-8'))
    old_clause = """    if (select count(*) from jsonb_array_elements(r->'criteria') c join jsonb_array_elements(rv.payload->'validated'->'criteria') b on c->>'id'=b->>'id'
        where c->>'mode'='automatic' and c=b)<>52 then raise exception 'automatic scores changed' using errcode='22023'; end if;"""
    replacement = """    if not bim_insight.valid_revit_grade_rows(r,rv.payload->'validated') then
      raise exception 'grade rows differ from source or justified overrides' using errcode='22023';
    end if;"""
    assert old_clause in previous
    assert rpc(MIGRATION.read_text(encoding='utf-8')) == previous.replace(old_clause, replacement)


def test_override_validator_is_private_invoker_fail_closed_and_drift_guarded():
    text = MIGRATION.read_text(encoding='utf-8')
    assert "is distinct from '7c1a4a9ce9f4973ba980c53dd3d5a919'" in text
    assert 'create function bim_insight.valid_revit_grade_rows' in text
    assert 'immutable security invoker set search_path=pg_catalog' in text
    assert 'exception when others then\n  return false;' in text
    assert 'revoke all on function bim_insight.valid_revit_grade_rows(jsonb,jsonb) from public,anon,authenticated;' in text
    assert 'grant execute on function bim_insight.valid_revit_grade_rows(jsonb,jsonb) to service_role;' in text
    assert "c is distinct from expected_row" in text
    assert "jsonb_typeof(o->'points') is distinct from 'number'" in text
    assert "jsonb_typeof(s->'points') is distinct from 'number'" in text


def test_pending_manual_shape_fix_preserves_historical_rows_and_other_validation():
    original=MIGRATION.read_text(encoding='utf-8').split('as $rows$\n',1)[1].split('\n$rows$;',1)[0]
    fixed=PENDING_SHAPE.read_text(encoding='utf-8').split('as $rows$\n',1)[1].split('\n$rows$;',1)[0]
    clause="""      expected_row:=b||jsonb_build_object('review_note',note);"""
    replacement="""      if s->'points'='null'::jsonb and note='' and not (c ? 'review_note') then
        expected_row:=b;
      else
        expected_row:=b||jsonb_build_object('review_note',note);
      end if;"""
    assert fixed==original.replace(clause,replacement)


def verification_sql():
    """Synthetic source/grades only; PostgreSQL writes are rolled back, including RPC smoke rows."""
    from app.revit65_contract import load_profile
    from app.revit_runtime import grade_record
    profile, rubric_sha = load_profile()
    rows = [{**{k: d[k] for k in ('id','title','group','mode','max_points')},
             'status': 'passed' if d['mode'] == 'automatic' else 'manual_pending',
             'points': d['max_points'] if d['mode'] == 'automatic' else None,
             'measured': 1 if d['mode'] == 'automatic' else None,
             'evidence': [{'element_id':'123','kind':'view','name':'Synthetic view'}] if d['id']=='D01' else []}
            for d in profile['criteria']]
    validated = {'criteria': rows, 'source': {'sha256':'b'*64}, 'is_official':False,
                 'expert_accepted':False,'trust':'client_report_validated_not_expert_approved'}
    baseline = grade_record(validated, [])
    override = {'id':'D01','points':0,'note':'Synthetic verification with saved source evidence.',
                'evidence_ids':['source:'+'b'*64]}
    changed = grade_record(validated, [], [override])
    metadata = {'id':'11111111111111111111111111111111','review_id':'22222222222222222222222222222222',
                'submission_id':'33333333333333333333333333333333','owner_key':'synthetic-override-verification',
                'revision':1,'published':False,'expert_accepted':False,'created_at':'2026-11-24T00:00:00Z'}
    review = {'id':metadata['review_id'],'owner_key':metadata['owner_key'],'rubric_id':profile['id'],
              'rubric_version':profile['version'],'rubric_sha256':rubric_sha,
              'expert_accepted':False,'validated':validated,'files':[]}
    manual_index = next(i for i,r in enumerate(rows) if r['mode']=='manual')
    manual_code = rows[manual_index]['id']
    manual_grade = grade_record(validated, [{'id':manual_code,'points':rows[manual_index]['max_points']/2,'note':'Synthetic manual evidence.'}])
    def j(value): return json.dumps(value,ensure_ascii=False,separators=(',',':'))
    def setj(base,path,value): return f"jsonb_set({base},'{{{path}}}',$json${j(value)}$json$::jsonb)"
    # Each failed case differs at the trust boundary; it is not a copy of the validator implementation.
    cases=[('legacy grade without overrides',True,"g-'automatic_overrides'"),
           ('empty override list',True,'g'),('justified source-bound override',True,'changed'),
           ('manual anchors match derived row',True,'manual_grade')]
    cases.append(('explicit empty pending manual note',True,setj('g',f'criteria,{manual_index},review_note','')))
    cases.append(('hidden pending manual note is rejected',False,setj('g',f'criteria,{manual_index},review_note','Hidden unrecorded note.')))
    good_physical=copy.deepcopy(changed)
    good_physical['automatic_overrides'][0]['evidence_ids']=['D01:view:123']
    good_physical['criteria'][0]['override']['evidence_ids']=['D01:view:123']
    cases.append(('physical criterion evidence accepted',True,f'$json${j(good_physical)}$json$::jsonb'))
    for name,path,value in [
        ('boolean points','automatic_overrides,0,points',True),
        ('partial automatic anchor','automatic_overrides,0,points',0.5),
        ('short reason','automatic_overrides,0,note','short'),
        ('untrimmed reason','automatic_overrides,0,note',' Synthetic reason is untrimmed. '),
        ('null reason','automatic_overrides,0,note',None),
        ('wrong source hash','automatic_overrides,0,evidence_ids',['source:'+'c'*64]),
        ('bare criterion is not evidence','automatic_overrides,0,evidence_ids',['D01']),
        ('foreign criterion evidence','automatic_overrides,0,evidence_ids',['D02:view:123']),
        ('invented element evidence','automatic_overrides,0,evidence_ids',['D01:element:456']),
        ('duplicate evidence','automatic_overrides,0,evidence_ids',['D01:view:123','D01:view:123']),
        ('empty evidence','automatic_overrides,0,evidence_ids',[]),
        ('boolean evidence','automatic_overrides,0,evidence_ids',[True]),
        ('manual criterion cannot override machine','automatic_overrides,0,id',manual_code),
        ('unknown override criterion','automatic_overrides,0,id','D99'),
        ('measured observation tampered','criteria,0,measured',123),
        ('title tampered','criteria,0,title','Forged title'),
        ('evidence tampered','criteria,0,evidence',[]),
        ('maximum tampered','criteria,0,max_points',100),
        ('original points tampered','criteria,0,override,original_points',0),
        ('original status tampered','criteria,0,override,original_status','failed'),
        ('status tampered','criteria,0,status','passed'),
    ]: cases.append((name,False,setj('changed',path,value)))
    cases.extend([
        ('undeclared machine score alteration',False,setj('g','criteria,0,points',0)),
        ('duplicate override',False,"jsonb_set(changed,'{automatic_overrides}',(changed->'automatic_overrides')||(changed->'automatic_overrides'))"),
        ('extra override property',False,"jsonb_set(changed,'{automatic_overrides,0}',(changed#>'{automatic_overrides,0}')||'{\"extra\":true}'::jsonb)"),
        ('null override array',False,setj('g','automatic_overrides',None)),
        ('missing manual points property',False,"jsonb_set(g,'{manual_scores,0}',(g#>'{manual_scores,0}')-'points')"),
        ('boolean manual points',False,setj('g','manual_scores,0,points',True)),
        ('null manual note',False,setj('g','manual_scores,0,note',None)),
        ('manual row altered independently of anchors',False,setj('manual_grade',f'criteria,{manual_index},points',0)),
        ('manual evidence changed',False,setj('manual_grade',f'criteria,{manual_index},evidence',[{'kind':'view','element_id':'999','name':'invented'}])),
        ('duplicate criterion',False,"jsonb_set(g,'{criteria,1}',g#>'{criteria,0}')"),
        ('missing source SHA',False,'g'),
    ])
    expressions=[]
    for name,expected,value in cases:
        source="v#-'{source,sha256}'" if name=='missing source SHA' else 'v'
        escaped=name.replace("'","''")
        expressions.append(f"  if bim_insight.valid_revit_grade_rows({value},{source}) is distinct from {str(expected).lower()} then\n    raise exception 'override validator case failed: {escaped}';\n  end if;")
    return f"""-- Execute AFTER the migration. All inserted synthetic records are rolled back.
begin;
do $verify$
declare
  v jsonb:=$json${j(validated)}$json$::jsonb;
  g jsonb:=$json${j(baseline)}$json$::jsonb;
  changed jsonb:=$json${j(changed)}$json$::jsonb;
  manual_grade jsonb:=$json${j(manual_grade)}$json$::jsonb;
  review jsonb:=$json${j(review)}$json$::jsonb;
  grade jsonb:=$json${j(metadata)}$json$::jsonb;
  saved jsonb; retry jsonb; rejected boolean:=false;
begin
{chr(10).join(expressions)}
  if exists(select 1 from bim_insight.app_reviews where id=review->>'id')
     or exists(select 1 from bim_insight.app_grades where id=grade->>'id' or submission_id=grade->>'submission_id') then
    raise exception 'synthetic verification identifiers already present; choose fresh IDs';
  end if;
  perform public.bim_insight_revit65('review_put',jsonb_build_object('record',review));
  grade:=grade||changed;
  saved:=public.bim_insight_revit65('grade_put',jsonb_build_object('record',grade,'expected_revision',0));
  retry:=public.bim_insight_revit65('grade_put',jsonb_build_object('record',grade,'expected_revision',0));
  if saved is distinct from grade or retry is distinct from saved then raise exception 'grade override save/retry mismatch'; end if;
  begin
    perform public.bim_insight_revit65('grade_put',jsonb_build_object('record',jsonb_set(grade,'{{criteria,0,measured}}','999'::jsonb),'expected_revision',0));
  exception when sqlstate '40001' then rejected:=true;
  end;
  if not rejected then raise exception 'grade immutable-intent conflict was accepted'; end if;
  rejected:=false;
  begin
    perform public.bim_insight_revit65('grade_put',jsonb_build_object('record',grade||'{{"id":"44444444444444444444444444444444","revision":2}}'::jsonb,'expected_revision',0));
  exception when sqlstate '40001' then rejected:=true;
  end;
  if not rejected then raise exception 'stale grade revision was accepted'; end if;
  rejected:=false;
  begin
    perform public.bim_insight_revit65('grade_put',jsonb_build_object('record',jsonb_set(grade||'{{"id":"55555555555555555555555555555555","revision":2}}'::jsonb,'{{criteria,0,measured}}','999'::jsonb),'expected_revision',1));
  exception when sqlstate '22023' then rejected:=true;
  end;
  if not rejected then raise exception 'tampered next grade revision was accepted'; end if;
end;
$verify$;
select jsonb_build_object('validator_cases',{len(cases)},'rpc_cases',5,'all_passed',true,'data_scope','synthetic_rollback_only') as verification;
rollback;
"""


def test_rollback_sql_fixture_is_synthetic_and_exercises_rejections():
    text=verification_sql()
    assert text.startswith('-- Execute AFTER the migration.') and text.rstrip().endswith('rollback;')
    assert text.count('override validator case failed:')>=35
    assert 'grade immutable-intent conflict' in text and 'stale grade revision' in text
    assert 'synthetic-override-verification' in text
    assert ':\\' not in text and 'service_role_key' not in text
