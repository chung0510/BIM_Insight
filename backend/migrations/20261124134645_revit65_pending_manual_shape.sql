-- Preserve immutable historical grades whose untouched pending rows omit review_note.
-- Migration slot generated with supabase migration new revit65_pending_manual_shape.
do $guard$
begin
  if (select md5(prosrc) from pg_proc where oid='bim_insight.valid_revit_grade_rows(jsonb,jsonb)'::regprocedure)
      is distinct from '59ea5337e7ff223c8d777742bb1a22de' then
    raise exception 'Revit grade validator changed; review migration against its current definition';
  end if;
end;
$guard$;

create or replace function bim_insight.valid_revit_grade_rows(r jsonb,v jsonb) returns boolean
language plpgsql immutable security invoker set search_path=pg_catalog as $rows$
declare
  overrides jsonb:=coalesce(r->'automatic_overrides','[]'::jsonb);
  b jsonb; c jsonb; o jsonb; s jsonb; ref jsonb; expected_row jsonb;
  code text; note text; source_sha text:=v#>>'{source,sha256}';
begin
  if jsonb_typeof(r) is distinct from 'object' or jsonb_typeof(v) is distinct from 'object'
    or jsonb_typeof(v->'criteria') is distinct from 'array' or jsonb_array_length(v->'criteria')<>65
    or jsonb_typeof(r->'criteria') is distinct from 'array' or jsonb_array_length(r->'criteria')<>65
    or jsonb_typeof(r->'manual_scores') is distinct from 'array' or jsonb_array_length(r->'manual_scores')<>13
    or jsonb_typeof(overrides) is distinct from 'array' or jsonb_array_length(overrides)>52
    or jsonb_typeof(v#>'{source,sha256}') is distinct from 'string'
    or source_sha !~ '^[a-f0-9]{64}$' then return false; end if;

  if (select count(distinct x->>'id') from jsonb_array_elements(v->'criteria')x)<>65
    or (select count(distinct x->>'id') from jsonb_array_elements(r->'criteria')x)<>65
    or (select count(*) from jsonb_array_elements(v->'criteria')x where x->>'mode'='automatic')<>52
    or (select count(*) from jsonb_array_elements(v->'criteria')x where x->>'mode'='manual')<>13
    or (select count(distinct x->>'id') from jsonb_array_elements(overrides)x)<>jsonb_array_length(overrides)
    or (select count(distinct x->>'id') from jsonb_array_elements(r->'manual_scores')x)<>13 then return false; end if;

  -- Every declared override must target one automatic source row, and nothing else.
  for o in select value from jsonb_array_elements(overrides) loop
    if jsonb_typeof(o) is distinct from 'object'
      or (select count(*) from jsonb_object_keys(o))<>4
      or not o ?& array['id','points','note','evidence_ids']
      or jsonb_typeof(o->'id') is distinct from 'string'
      or not exists(select 1 from jsonb_array_elements(v->'criteria')x where x->>'id'=o->>'id' and x->>'mode'='automatic')
      or jsonb_typeof(o->'points') is distinct from 'number'
      or jsonb_typeof(o->'note') is distinct from 'string'
      or jsonb_typeof(o->'evidence_ids') is distinct from 'array'
      or jsonb_array_length(o->'evidence_ids') not between 1 and 9 then return false; end if;
    note:=o->>'note';
    if length(note) not between 12 and 2000 or note is distinct from btrim(note,E' \t\r\n\f'||chr(11))
      or (select count(distinct x) from jsonb_array_elements(o->'evidence_ids')x)<>jsonb_array_length(o->'evidence_ids') then return false; end if;
    select value into b from jsonb_array_elements(v->'criteria') where value->>'id'=o->>'id';
    if (o->>'points')::numeric not in (0,(b->>'max_points')::numeric) then return false; end if;
    for ref in select value from jsonb_array_elements(o->'evidence_ids') loop
      if jsonb_typeof(ref) is distinct from 'string' then return false; end if;
      if (ref#>>'{}') is distinct from 'source:'||source_sha and not exists(
        select 1 from jsonb_array_elements(b->'evidence')e
        where (ref#>>'{}')=(b->>'id')||':'||(e->>'kind')||':'||(e->>'element_id')
      ) then return false; end if;
    end loop;
  end loop;

  for b in select value from jsonb_array_elements(v->'criteria') loop
    code:=b->>'id';
    select value into c from jsonb_array_elements(r->'criteria') where value->>'id'=code;
    if c is null then return false; end if;
    expected_row:=b;
    if b->>'mode'='automatic' then
      select value into o from jsonb_array_elements(overrides) where value->>'id'=code;
      if o is not null then
        expected_row:=b||jsonb_build_object('status','automatic_overridden','points',o->'points','override',
          jsonb_build_object('original_points',b->'points','original_status',b->'status',
                             'note',o->'note','evidence_ids',o->'evidence_ids'));
      end if;
    else
      select value into s from jsonb_array_elements(r->'manual_scores') where value->>'id'=code;
      if jsonb_typeof(s) is distinct from 'object' or (select count(*) from jsonb_object_keys(s))<>3
        or not s ?& array['id','points','note'] or jsonb_typeof(s->'id') is distinct from 'string'
        or jsonb_typeof(s->'note') is distinct from 'string' then return false; end if;
      note:=s->>'note';
      if length(note)>2000 or note is distinct from btrim(note,E' \t\r\n\f'||chr(11)) then return false; end if;
      if s->'points'='null'::jsonb and note='' and not (c ? 'review_note') then
        expected_row:=b;
      else
        expected_row:=b||jsonb_build_object('review_note',note);
      end if;
      if s->'points' is distinct from 'null'::jsonb then
        if jsonb_typeof(s->'points') is distinct from 'number' or length(note)=0
          or (s->>'points')::numeric not in (0,(b->>'max_points')::numeric/2,(b->>'max_points')::numeric) then return false; end if;
        expected_row:=expected_row||jsonb_build_object('points',s->'points','status','manual_reviewed');
      end if;
    end if;
    -- Exact equality retains titles, weights, native measurements, evidence and original score provenance.
    if c is distinct from expected_row then return false; end if;
  end loop;
  return true;
exception when others then
  return false;
end;
$rows$;
revoke all on function bim_insight.valid_revit_grade_rows(jsonb,jsonb) from public,anon,authenticated;
grant execute on function bim_insight.valid_revit_grade_rows(jsonb,jsonb) to service_role;
