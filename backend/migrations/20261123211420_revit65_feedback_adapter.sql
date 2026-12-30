-- Keep the existing server-only RPC and classroom/personal ownership checks.
do $guard$
begin
  if (select md5(prosrc) from pg_proc where oid='public.bim_insight_revit65(text,jsonb)'::regprocedure)
      is distinct from '460775606b2601d708bf4520fe0f3a93' then
    raise exception 'Revit RPC changed; review migration against its current definition';
  end if;
end;
$guard$;

create function bim_insight.valid_revit_feedback_model(m jsonb) returns boolean
language sql immutable security invoker set search_path=pg_catalog as $model$
  select coalesce(
    jsonb_typeof(m)='object' and m->>'id'='Qwen/Qwen3-4B'
    and m->>'revision'='1cfa9a7208912126459214e8b04321603b3df60c'
    and (
      (m->'fine_tuned'='false'::jsonb and (m->'adapter' is null or m->'adapter'='null'::jsonb))
      or (m->'fine_tuned'='true'::jsonb and m#>>'{adapter,scope}'='revit65_feedback_v1'
          and jsonb_typeof(m#>'{adapter,files}')='object'
          and m#>>'{adapter,files,adapter_config.json}' ~ '^[a-f0-9]{64}$'
          and m#>>'{adapter,files,adapter_model.safetensors}' ~ '^[a-f0-9]{64}$')
    ),false);
$model$;
revoke all on function bim_insight.valid_revit_feedback_model(jsonb) from public,anon,authenticated;
grant execute on function bim_insight.valid_revit_feedback_model(jsonb) to service_role;

alter table bim_insight.app_feedback drop constraint app_feedback_payload_check1;
alter table bim_insight.app_feedback add constraint app_feedback_model_provenance
  check(bim_insight.valid_revit_feedback_model(payload->'model') is true);

create or replace function public.bim_insight_revit65(operation text,p jsonb default '{}'::jsonb) returns jsonb
language plpgsql security invoker set search_path=pg_catalog,bim_insight as $fn$
declare r jsonb:=p->'record'; old jsonb; current_revision integer; n integer;
        rv bim_insight.app_reviews; record_grade bim_insight.app_grades;
begin
  if operation='ping' then
    return jsonb_build_object('ready',true,'schema','bim_insight_revit65_runtime_v1');
  elsif operation='review_put' then
    if jsonb_typeof(r) is distinct from 'object'
      or r->>'id' is null or r->>'owner_key' is null
      or r->>'rubric_id' is distinct from 'BIM_INSIGHT_ARCH_RVT2027_65_V1'
      or r->>'rubric_version' is distinct from '1.0.0'
      or r->>'rubric_sha256' is distinct from '81e23e778541b2f0023c1303e99e2b4cc3823c11ff2921b49d3b23fca6c8727c'
      or r->>'expert_accepted' is distinct from 'false'
      or r->'validated'->>'is_official' is distinct from 'false'
      or r->'validated'->>'expert_accepted' is distinct from 'false'
      or r->'validated'->>'trust' is distinct from 'client_report_validated_not_expert_approved'
      or jsonb_typeof(r->'validated'->'criteria') is distinct from 'array'
      or jsonb_array_length(r->'validated'->'criteria')<>65
      or jsonb_typeof(r->'files') is distinct from 'array' then
      raise exception 'invalid runtime review' using errcode='22023';
    end if;
    select count(distinct c->>'id') into n from jsonb_array_elements(r->'validated'->'criteria') c;
    if n<>65 or (select count(*) from jsonb_array_elements(r->'validated'->'criteria') c where c->>'mode'='manual' and c->>'status'='manual_pending' and c->>'points' is null)<>13 then
      raise exception 'invalid criteria' using errcode='22023';
    end if;
    insert into bim_insight.app_reviews(id,owner_key,payload) values(r->>'id',r->>'owner_key',r) on conflict do nothing;
    select payload into old from bim_insight.app_reviews where id=r->>'id';
    if old is distinct from r then raise exception 'immutable review conflict' using errcode='40001'; end if;
    return old;
  elsif operation='review_get' then
    select payload into old from bim_insight.app_reviews where id=p->>'id' and owner_key=p->>'owner_key';
    return old;
  elsif operation='reviews_list' then
    return jsonb_build_object('items',coalesce((select jsonb_agg(x.payload order by x.imported_at desc,x.id) from
       (select id,payload,imported_at from bim_insight.app_reviews where owner_key=p->>'owner_key' order by imported_at desc,id
        offset greatest(0,least(coalesce((p->>'offset')::int,0),100000)) limit greatest(1,least(coalesce((p->>'limit')::int,20),100)))x),'[]'::jsonb),
       'total',(select count(*) from bim_insight.app_reviews where owner_key=p->>'owner_key'),'offset',coalesce((p->>'offset')::int,0),'limit',coalesce((p->>'limit')::int,20));
  elsif operation='grade_put' then
    if jsonb_typeof(r) is distinct from 'object' or r->>'id' is null or r->>'submission_id' is null then
      raise exception 'invalid grade' using errcode='22023';
    end if;
    perform pg_advisory_xact_lock(hashtextextended('revit65-grade:'||(r->>'submission_id'),0));
    select payload into old from bim_insight.app_grades where id=r->>'id';
    if found then
      if (old-'created_at') is distinct from (r-'created_at') then raise exception 'grade intent conflict' using errcode='40001'; end if;
      return old;
    end if;
    select * into rv from bim_insight.app_reviews where id=r->>'review_id' and owner_key=r->>'owner_key';
    if not found then raise exception 'review missing' using errcode='22023'; end if;
    select coalesce(max(revision),0) into current_revision from bim_insight.app_grades where submission_id=r->>'submission_id';
    if current_revision is distinct from (p->>'expected_revision')::int or (r->>'revision')::int is distinct from current_revision+1 then
      raise exception 'grade revision conflict' using errcode='40001';
    end if;
    if exists(select 1 from bim_insight.app_grades where submission_id=r->>'submission_id' and published) and r->>'published' is distinct from 'true' then
      raise exception 'cannot unpublish' using errcode='40001';
    end if;
    if r->>'expert_accepted' is distinct from 'false' or jsonb_typeof(r->'criteria') is distinct from 'array'
       or jsonb_array_length(r->'criteria')<>65 or jsonb_array_length(r->'manual_scores')<>13 then
      raise exception 'invalid grade criteria' using errcode='22023';
    end if;
    if (select count(*) from jsonb_array_elements(r->'criteria') c join jsonb_array_elements(rv.payload->'validated'->'criteria') b on c->>'id'=b->>'id'
        where c->>'mode'='automatic' and c=b)<>52 then raise exception 'automatic scores changed' using errcode='22023'; end if;
    if exists(select 1 from jsonb_array_elements(r->'manual_scores') s
      left join jsonb_array_elements(rv.payload->'validated'->'criteria') b on s->>'id'=b->>'id' and b->>'mode'='manual'
      where b is null or (s->>'points' is not null and ((s->>'points')::numeric not in (0,(b->>'max_points')::numeric/2,(b->>'max_points')::numeric) or length(trim(s->>'note'))=0)))
      or (select count(distinct s->>'id') from jsonb_array_elements(r->'manual_scores')s)<>13 then
      raise exception 'invalid manual anchors' using errcode='22023';
    end if;
    if (select coalesce(sum((c->>'points')::numeric),0) from jsonb_array_elements(r->'criteria')c) is distinct from (r->'summary'->>'earned')::numeric
      or (select coalesce(sum((c->>'max_points')::numeric),0) from jsonb_array_elements(r->'criteria')c where c->>'points' is not null) is distinct from (r->'summary'->>'assessed_max')::numeric
      or (select count(*) from jsonb_array_elements(r->'criteria')c where c->>'points' is not null) is distinct from (r->'summary'->>'assessed_count')::int
      or ((r->'summary'->>'assessed_count')::int<65 and r->'summary'->>'total_points' is not null) then
      raise exception 'invalid grade summary' using errcode='22023';
    end if;
    insert into bim_insight.app_grades(id,review_id,submission_id,owner_key,revision,published,payload)
      values(r->>'id',r->>'review_id',r->>'submission_id',r->>'owner_key',(r->>'revision')::int,(r->>'published')::bool,r);
    return r;
  elsif operation='grade_get' then
    select payload into old from bim_insight.app_grades where submission_id=p->>'submission_id' and owner_key=p->>'owner_key'
       and (not coalesce((p->>'published_only')::bool,true) or published) order by revision desc limit 1;
    return old;
  elsif operation='grades_latest' then
    if jsonb_typeof(p->'submission_ids') is distinct from 'array' or jsonb_array_length(p->'submission_ids')>100 then
      raise exception 'too many submissions' using errcode='22023';
    end if;
    return coalesce((select jsonb_object_agg(x.submission_id,x.payload) from (select distinct on(submission_id) submission_id,payload
       from bim_insight.app_grades where submission_id in (select jsonb_array_elements_text(p->'submission_ids'))
       and (not coalesce((p->>'published_only')::bool,true) or published) order by submission_id,revision desc)x),'{}'::jsonb);
  elsif operation='analysis_put' then
    if r->>'expert_accepted' is distinct from 'false' or r->>'requires_review' is distinct from 'true'
      or not bim_insight.valid_revit_feedback_model(r->'model') or r->'proposal'->>'requires_review' is distinct from 'true' then
      raise exception 'invalid advisory feedback' using errcode='22023';
    end if;
    insert into bim_insight.app_feedback(id,review_id,reviewer_key,scope,payload) values(r->>'id',r->>'review_id',r->>'reviewer_key',r->>'scope',r);
    return r;
  elsif operation='analyses_list' then
    return jsonb_build_object('items',coalesce((select jsonb_agg(x.payload order by x.created_at desc,x.id) from (select id,payload,created_at
      from bim_insight.app_feedback where review_id=p->>'review_id' and reviewer_key=p->>'reviewer_key' and scope=p->>'scope'
      order by created_at desc,id offset greatest(0,least(coalesce((p->>'offset')::int,0),100000)) limit greatest(1,least(coalesce((p->>'limit')::int,20),100)))x),'[]'::jsonb),
      'total',(select count(*) from bim_insight.app_feedback where review_id=p->>'review_id' and reviewer_key=p->>'reviewer_key' and scope=p->>'scope'),
      'offset',coalesce((p->>'offset')::int,0),'limit',coalesce((p->>'limit')::int,20));
  end if;
  raise exception 'unsupported Revit operation' using errcode='22023';
end;
$fn$;
revoke all on function public.bim_insight_revit65(text,jsonb) from public,anon,authenticated;
grant execute on function public.bim_insight_revit65(text,jsonb) to service_role;
