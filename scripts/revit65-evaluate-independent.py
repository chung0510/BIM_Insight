"""Evaluate actual blinded reviews offline; blank or AI-only sheets never become expert truth."""
from collections import Counter, defaultdict
from datetime import datetime, timezone
from pathlib import Path
import argparse
import hashlib
import json
import random
import statistics
import sys

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
from backend.research.revit65_acceptance import _human, _records, evaluate_records

DIMENSIONS = ('factual_grounding_0_2', 'citation_fidelity_0_2', 'action_specificity_0_2',
              'uncertainty_handling_0_2', 'Vietnamese_clarity_0_2')


def require(condition, message):
    if not condition:
        raise ValueError(message)


def read(path):
    return json.loads(Path(path).read_text(encoding='utf-8-sig'))


def sha(path):
    with Path(path).open('rb') as handle:
        return hashlib.file_digest(handle, 'sha256').hexdigest()


def write(path, value):
    with Path(path).open('x', encoding='utf-8') as handle:
        json.dump(value, handle, ensure_ascii=False, indent=2, allow_nan=False)
        handle.write('\n')


def attested_rater(folder, rows, source_bundle_hash):
    accepted = [row for row in rows if _human(row)]
    if not accepted:
        return None
    names = {row['rater_id'] for row in accepted}
    require(len(names)==1, 'A review slot must belong to one actual person.')
    record_path = folder/'verification-record.json'
    require(record_path.is_file(), 'Actual verification-record.json is required for human ratings.')
    record = read(record_path)
    require(record.get('rater_id')==next(iter(names)), 'Rater identity differs from verification record.')
    require(record.get('source_bundle_hash')==source_bundle_hash, 'Verification refers to another source bundle.')
    require(record.get('status')=='actual_external_review_verified', 'External review is not verified.')
    require(isinstance(record.get('verified_by'),str) and bool(record['verified_by'].strip()), 'An actual accountable verifier is required.')
    required = ('human_identity_verified', 'independent_of_model_development', 'independent_of_other_rater',
                'blinded_to_model_identity', 'blinded_to_engine_and_prior_AI_grades')
    require(all(record.get(key) is True for key in required), 'Actual independent, blinded human review is required.')
    require(all(row['verification_record_sha256']==sha(record_path) for row in accepted), 'Verification record hash mismatch.')
    return next(iter(names))


def clustered_ci(rows, seed=20261223, repetitions=10000):
    groups = defaultdict(list)
    for row in rows:
        groups[row['building_id']].append(row['adapter_minus_base'])
    if len(groups)<2:
        return {'interval':None, 'reason':'fewer_than_two_original_building_groups'}
    values, rng = list(groups.values()), random.Random(seed)
    draws = []
    for _ in range(repetitions):
        sample = [value for _ in values for value in rng.choice(values)]
        draws.append(statistics.mean(sample))
    draws.sort()
    def percentile(fraction):
        index=(len(draws)-1)*fraction
        low=int(index)
        return draws[low]+(draws[min(low+1,len(draws)-1)]-draws[low])*(index-low)
    return {'interval':[percentile(.025),percentile(.975)], 'method':'paired_building_cluster_percentile_bootstrap',
            'confidence_level':.95, 'repetitions':repetitions, 'seed':seed, 'building_groups':len(groups),
            'small_sample_warning':len(groups)<20, 'does_not_authenticate_raters':True}


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--bundle',type=Path,required=True)
    parser.add_argument('--output',type=Path,required=True)
    args=parser.parse_args()
    bundle,output=args.bundle.resolve(),args.output.resolve()
    require(bundle.is_relative_to(ROOT), 'Review bundle must stay inside the workspace.')
    require(output.is_relative_to(ROOT), 'Results must stay inside the workspace.')
    require(not output.exists(), 'Keep previous results; choose a new output directory.')
    manifest=read(bundle/'REVIEW_KIT_MANIFEST.json')
    for name,expected in manifest['immutable_files'].items():
        path=(bundle/name).resolve()
        require(path.is_relative_to(bundle) and sha(path)==expected, 'Immutable review material changed: '+name)
    kit=bundle/'expert-kit'
    source_hash=sha(kit/'HO_SO_NGUON.json')
    for source in read(kit/'HO_SO_NGUON.json')['sources']:
        for field,expected in [('native_RVT','source_sha256'),
                               ('raw_observations_without_predictions','raw_sha256'),
                               ('scope_evidence','scope_sha256')]:
            require(sha(source[field])==source[expected], 'Source evidence changed: '+source['building_id'])
    predictions=read(kit/'admin/grade-predictions.json')['records']
    bindings={(row['building_id'],row['criterion_id']):row for row in predictions}
    require(len(bindings)==1300, 'Expected twenty original buildings and 65 criteria.')
    reference_outputs=read(ROOT/'data/exports/revit65_work4_benchmark_2026-12-15/case-results.json')
    output_map={(row['case_id'],row['variant']):row for row in reference_outputs}
    blind=read(kit/'admin/BLINDING_KEY_DO_NOT_SHARE_WITH_REVIEWERS.json')['slots']
    require(len(blind)==58, 'Expected 29 pairs for each reviewer.')
    ratings,feedback_by_rater,rater_names=[],{},{}
    files={}
    excluded=Counter()
    for number in [1,2]:
        slot=f'rater-{number}'
        folder=kit/slot
        grades,feedback=_records(folder/'grades.csv'),_records(folder/'feedback.csv')
        files[slot+'/grades.csv']=sha(folder/'grades.csv')
        files[slot+'/feedback.csv']=sha(folder/'feedback.csv')
        require(len(grades)==1300 and len(feedback)==58, 'Keep all original grading and feedback slots.')
        seen=set()
        for row in grades:
            key=(row.get('building_id'),row.get('criterion_id'))
            require(key in bindings and key not in seen, 'Foreign or duplicate grade row.')
            seen.add(key)
            require(row.get('rater_slot')==slot, 'Review slot mismatch.')
            for field in ('origin_sha256','source_sha256','report_sha256','rubric_id','rubric_version','rubric_sha256','mode','max_points'):
                require(row.get(field)==bindings[key].get(field), 'Source/rubric binding changed: '+field)
            if row.get('rater_id') is None and row.get('points') is None:
                excluded['blank_grade_templates']+=1
            else:
                ratings.append(row)
        keys={row['pair_id']:row for row in blind if row['rater_slot']==slot}
        seen_feedback=set()
        for row in feedback:
            identifier,position=row.get('pair_id'),row.get('position')
            require(identifier in keys and position in ('A','B'), 'Unknown blinded pair or position.')
            require((identifier,position) not in seen_feedback, 'Duplicate feedback response.')
            seen_feedback.add((identifier,position))
            require(row.get('rater_slot')==slot and row.get('cohort')==keys[identifier]['cohort'], 'Feedback binding changed.')
            original=output_map[(keys[identifier]['case_id'],keys[identifier][position])]['final_text']
            expected=hashlib.sha256(original.encode()).hexdigest()
            require(row.get('answer_JSON')==original and row.get('output_sha256')==expected, 'The blinded model answer changed.')
        names=attested_rater(folder,grades+feedback,source_hash)
        rater_names[slot]=names
        feedback_by_rater[slot]={(row['pair_id'],row['position']):row for row in feedback}
    actual_names=[name for name in rater_names.values() if name]
    require(len(actual_names)==len(set(actual_names)), 'The same person cannot count as two independent reviewers.')
    domain=evaluate_records(predictions,ratings,expected_building_ids=sorted({key[0] for key in bindings}))
    domain['blank_grade_templates_excluded']=excluded['blank_grade_templates']
    require(domain['independent_human_rater_count']<=len(actual_names), 'Human attestation count mismatch.')
    pairs=[]
    rejected_feedback=Counter()
    for primary in [row for row in blind if row['rater_slot']=='rater-1']:
        pair_id=primary['pair_id']
        scores={}
        for slot in ['rater-1','rater-2']:
            key=next(row for row in blind if row['pair_id']==pair_id and row['rater_slot']==slot)
            for position in ['A','B']:
                row=feedback_by_rater[slot][pair_id,position]
                if not _human(row):
                    rejected_feedback['not_attested_human']+=1
                    continue
                values=[]
                for dimension in DIMENSIONS:
                    value=row.get(dimension)
                    require(value is None or value in ('0','1','2',0,1,2), 'Feedback dimension must be 0, 1 or 2.')
                    if value is not None:
                        values.append(int(value))
                if len(values)!=5:
                    rejected_feedback['missing_quality_dimensions']+=1
                    continue
                require(bool(row.get('note')), 'A grounded expert note is required.')
                scores[slot,key[position]]=sum(values)
        if len(scores)==4 and len(actual_names)==2:
            base=statistics.mean(scores[slot,'qwen3_base'] for slot in ['rater-1','rater-2'])
            adapter=statistics.mean(scores[slot,'qwen3_adapter500'] for slot in ['rater-1','rater-2'])
            pairs.append({'pair_id':pair_id,'building_id':primary['building_id'],'cohort':primary['cohort'],
                          'base_mean_quality_out_of_10':base,'adapter_mean_quality_out_of_10':adapter,
                          'adapter_minus_base':adapter-base})
    feedback_summary={}
    for cohort,expected in [('frozen_TEST20_technical',17),('regression_weak12',12)]:
        rows=[row for row in pairs if row['cohort']==cohort]
        complete=len(rows)==expected
        feedback_summary[cohort]={'expected_unique_inputs':expected,'fully_double_reviewed_inputs':len(rows),
            'coverage':len(rows)/expected, 'base_mean_quality_out_of_10':statistics.mean(row['base_mean_quality_out_of_10'] for row in rows) if rows else None,
            'adapter_mean_quality_out_of_10':statistics.mean(row['adapter_mean_quality_out_of_10'] for row in rows) if rows else None,
            'adapter_minus_base_mean':statistics.mean(row['adapter_minus_base'] for row in rows) if rows else None,
            'positive_CI_claim_allowed':False,
            'paired_cluster_CI':clustered_ci(rows) if complete and len(actual_names)==2 else {'interval':None,'reason':'complete_independent_double_reviews_unavailable'}}
    output.mkdir(parents=True)
    write(output/'domain-metrics.json',domain)
    write(output/'feedback-metrics.json',{'schema':'bim_insight_independent_feedback_metrics_v1',
        'scope':'source_bound_attestations_require_actual_external_identity_verification',
        'independent_rater_ids':actual_names,'quality_scale':10,'cohorts':feedback_summary,
        'complete_pair_details':pairs,'excluded_feedback':dict(rejected_feedback),
        'metrics_not_professional_acceptance_automatically':True})
    write(output/'verification.json',{'created_at_utc':datetime.now(timezone.utc).isoformat(),
        'source_bundle_sha256':source_hash,'review_files_sha256':files,
        'manifest_sha256':sha(bundle/'REVIEW_KIT_MANIFEST.json'),
        'evaluator_sha256':sha(__file__),'actual_attested_raters':len(actual_names),
        'external_identity_authentication_performed_by_this_script':False,
        'human_scores_fabricated':False,'new_training_or_inference':False})
    print(json.dumps({'attested_human_raters':len(actual_names),'grade_MAE':domain['mae_points'],
        'grade_F1_macro':domain['f1_macro'],'grade_ICC':domain['icc_2_1']['value'],
        'double_reviewed_feedback_inputs':len(pairs),'results':str(output)},ensure_ascii=False))


if __name__=='__main__':
    main()
