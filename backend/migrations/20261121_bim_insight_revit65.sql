-- Private development evidence. MongoDB remains the account/permission authority.
create schema if not exists bim_insight;
revoke all on schema bim_insight from public, anon, authenticated;
grant usage on schema bim_insight to service_role;

create table bim_insight.rubric_profiles (
  profile_id text not null,
  version text not null,
  sha256 text not null check (sha256 ~ '^[a-f0-9]{64}$'),
  status text not null check (status = 'project_baseline'),
  payload jsonb not null check (jsonb_array_length(payload->'criteria') = 65),
  created_at timestamptz not null default now(),
  primary key (profile_id, version)
);

create table bim_insight.model_sources (
  original_sha256 text primary key check (original_sha256 ~ '^[a-f0-9]{64}$'),
  file_name text not null,
  size_bytes bigint not null check (size_bytes > 0),
  source_revit_format text not null,
  usage_scope text not null check (usage_scope = 'development_candidate'),
  rights_status text not null check (rights_status = 'user_provided_not_independently_verified'),
  created_at timestamptz not null default now()
);

create table bim_insight.review_runs (
  id text primary key check (id ~ '^[a-f0-9]{32}$'),
  original_sha256 text not null references bim_insight.model_sources(original_sha256),
  evaluated_sha256 text not null check (evaluated_sha256 ~ '^[a-f0-9]{64}$'),
  report_sha256 text not null check (report_sha256 ~ '^[a-f0-9]{64}$'),
  profile_id text not null,
  profile_version text not null,
  automatic_earned numeric not null check (automatic_earned between 0 and 76.5),
  automatic_assessed_max numeric not null check (automatic_assessed_max between 0 and 76.5 and automatic_assessed_max >= automatic_earned),
  automatic_assessed integer not null check (automatic_assessed between 0 and 52),
  manual_pending integer not null default 13 check (manual_pending = 13),
  total_points numeric check (total_points is null),
  is_official boolean not null default false check (not is_official),
  expert_accepted boolean not null default false check (not expert_accepted),
  trust text not null check (trust = 'client_report_validated_not_expert_approved'),
  report_payload jsonb not null,
  inventory jsonb not null,
  local_manual_reviews jsonb not null default '[]'::jsonb,
  reported_at timestamptz not null,
  created_at timestamptz not null default now(),
  foreign key (profile_id, profile_version) references bim_insight.rubric_profiles(profile_id,version)
);

create table bim_insight.criterion_results (
  review_id text not null references bim_insight.review_runs(id),
  criterion_id text not null check (criterion_id ~ '^(D(0[1-9]|[12][0-9]|3[01])|M(0[1-9]|[12][0-9]|3[0-4]))$'),
  group_name text not null check (group_name in ('drawing','model')),
  mode text not null check (mode in ('automatic','manual')),
  title text not null,
  max_points numeric not null check (max_points > 0),
  status text not null,
  points numeric check (points between 0 and max_points),
  measured numeric,
  evidence jsonb not null check (jsonb_typeof(evidence) = 'array' and jsonb_array_length(evidence) <= 200),
  primary key (review_id,criterion_id),
  check ((mode = 'automatic' and ((status='passed' and points is not null and points=max_points) or (status='failed' and points is not null and points=0) or (status='not_assessable' and points is null)))
    or (mode='manual' and status='manual_pending' and points is null))
);

alter table bim_insight.rubric_profiles enable row level security;
alter table bim_insight.model_sources enable row level security;
alter table bim_insight.review_runs enable row level security;
alter table bim_insight.criterion_results enable row level security;
revoke all on all tables in schema bim_insight from public, anon, authenticated, service_role;
grant select, insert on all tables in schema bim_insight to service_role;

-- Only a trusted importer may call this. Local manual notes do not become teacher grades.
create function bim_insight.import_development_review(p jsonb) returns jsonb
language plpgsql security invoker set search_path=pg_catalog,bim_insight as $$
declare v jsonb := p->'validated'; old bim_insight.review_runs; n integer;
begin
  if p->>'schema' is distinct from 'bim_insight_revit_ingest_v1'
    or p->'report'->>'schema_version' is distinct from '2.2.0'
    or p->'report'->>'format' is distinct from 'bim_insight_revit_review_v1'
    or p->'report'->>'is_official' is distinct from 'false'
    or v->>'is_official' is distinct from 'false' or v->>'expert_accepted' is distinct from 'false'
    or v->>'trust' is distinct from 'client_report_validated_not_expert_approved'
    or v->>'rubric_sha256' is distinct from p->>'profile_sha256'
    or v->>'rubric_id' is distinct from p->'profile'->>'id'
    or v->>'rubric_version' is distinct from p->'profile'->>'version'
    or v->>'report_id' is distinct from p->'report'->>'id'
    or v->'source'->>'sha256' is distinct from p->'report'->'source'->>'sha256'
    or v->>'total_points' is not null
    or jsonb_typeof(v->'criteria') is distinct from 'array' then
    raise exception 'invalid development import envelope' using errcode='22023';
  end if;
  if jsonb_array_length(v->'criteria') <> 65 then raise exception 'expected 65 criteria' using errcode='22023'; end if;
  select count(*) into n from jsonb_array_elements(v->'criteria') r
    join jsonb_array_elements(p->'profile'->'criteria') d on d->>'id'=r->>'id'
    where d->>'mode'=r->>'mode' and d->>'group'=r->>'group' and d->>'title'=r->>'title'
      and (d->>'max_points')::numeric=(r->>'max_points')::numeric;
  if n <> 65 or (select count(distinct r->>'id') from jsonb_array_elements(v->'criteria') r) <> 65
    or (select count(*) from jsonb_array_elements(v->'criteria') r where r->>'mode'='manual' and r->>'status'='manual_pending' and r->>'points' is null) <> 13
    or (select coalesce(sum((r->>'points')::numeric),0) from jsonb_array_elements(v->'criteria') r where r->>'mode'='automatic') <> (v->>'automatic_earned')::numeric
    or (select coalesce(sum((r->>'max_points')::numeric),0) from jsonb_array_elements(v->'criteria') r where r->>'mode'='automatic' and r->>'points' is not null) <> (v->>'automatic_assessed_max')::numeric
    or (select count(*) from jsonb_array_elements(v->'criteria') r where r->>'mode'='automatic' and r->>'points' is not null) <> (v->>'automatic_assessed')::integer then
    raise exception 'criterion definitions or score totals do not match' using errcode='22023';
  end if;
  insert into bim_insight.rubric_profiles(profile_id,version,sha256,status,payload)
    values(p->'profile'->>'id',p->'profile'->>'version',p->>'profile_sha256',p->'profile'->>'status',p->'profile')
    on conflict do nothing;
  if not exists(select 1 from bim_insight.rubric_profiles where profile_id=v->>'rubric_id' and version=v->>'rubric_version' and sha256=p->>'profile_sha256' and payload=p->'profile') then
    raise exception 'immutable rubric conflict' using errcode='22023';
  end if;
  insert into bim_insight.model_sources(original_sha256,file_name,size_bytes,source_revit_format,usage_scope,rights_status)
    values(p->'model_source'->>'original_sha256',p->'model_source'->>'file_name',(p->'model_source'->>'size_bytes')::bigint,
      p->'model_source'->>'source_revit_format',p->'model_source'->>'usage_scope',p->'model_source'->>'rights_status') on conflict do nothing;
  -- Serialize identical retry IDs before checking/inserting, preserving the first report.
  perform pg_advisory_xact_lock(hashtextextended(v->>'report_id',0));
  select * into old from bim_insight.review_runs where id=v->>'report_id';
  if found then
    if old.report_sha256 is distinct from p->>'report_sha256' or old.report_payload is distinct from p->'report'
      or old.original_sha256 is distinct from p->'model_source'->>'original_sha256'
      or old.inventory is distinct from p->'inventory' then
      raise exception 'existing report ID has different content' using errcode='22023';
    end if;
    return jsonb_build_object('review_id',old.id,'criteria',65,'reused',true);
  end if;
  insert into bim_insight.review_runs(id,original_sha256,evaluated_sha256,report_sha256,profile_id,profile_version,
    automatic_earned,automatic_assessed_max,automatic_assessed,trust,report_payload,inventory,local_manual_reviews,reported_at)
    values(v->>'report_id',p->'model_source'->>'original_sha256',v->'source'->>'sha256',p->>'report_sha256',v->>'rubric_id',v->>'rubric_version',
      (v->>'automatic_earned')::numeric,(v->>'automatic_assessed_max')::numeric,(v->>'automatic_assessed')::integer,
      v->>'trust',p->'report',p->'inventory',v->'local_manual_reviews',(v->>'created_at')::timestamptz);
  insert into bim_insight.criterion_results(review_id,criterion_id,group_name,mode,title,max_points,status,points,measured,evidence)
    select v->>'report_id',r.id,r."group",r.mode,r.title,r.max_points,r.status,r.points,r.measured,r.evidence
    from jsonb_to_recordset(v->'criteria') as r(id text,"group" text,mode text,title text,max_points numeric,status text,points numeric,measured numeric,evidence jsonb);
  return jsonb_build_object('review_id',v->>'report_id','criteria',65,'reused',false);
end;
$$;
revoke all on function bim_insight.import_development_review(jsonb) from public, anon, authenticated;
grant execute on function bim_insight.import_development_review(jsonb) to service_role;
