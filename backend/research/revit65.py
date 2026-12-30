"""Validate Revit exports and prepare private development imports, never official grades."""
import argparse
import json
from pathlib import Path

from backend.app.revit65_contract import (
    MAX_JSON_BYTES, PROFILE, PROFILE_SHA256, fingerprint, load_profile,
    number, read_json, require, sql_literal, validate_report,
)


def main():
    parser=argparse.ArgumentParser(description=__doc__)
    for name in ('report','original-model','evaluated-model','inventory','output'):parser.add_argument('--'+name,type=Path,required=True)
    parser.add_argument('--source-format',required=True)
    args=parser.parse_args()
    require(not args.output.exists(),'Output already exists; choose a new version')
    report=read_json(args.report);validated=validate_report(report)
    require(fingerprint(args.evaluated_model)==report['source']['sha256'],'Evaluated RVT bytes do not match report')
    original_hash=fingerprint(args.original_model)
    profile,sha=load_profile()
    bundle={'schema':'bim_insight_revit_ingest_v1','profile':profile,'profile_sha256':sha,
            'model_source':{'original_sha256':original_hash,'file_name':args.original_model.name,'size_bytes':args.original_model.stat().st_size,
                            'source_revit_format':args.source_format,'usage_scope':'development_candidate','rights_status':'user_provided_not_independently_verified'},
            'report_sha256':fingerprint(args.report),'report':report,'validated':validated,'inventory':read_json(args.inventory)}
    args.output.mkdir(parents=True)
    (args.output/'import.json').write_text(json.dumps(bundle,ensure_ascii=False,indent=2,allow_nan=False)+'\n',encoding='utf-8')
    (args.output/'import.sql').write_text('select bim_insight.import_development_review('+sql_literal(bundle)+');\n',encoding='utf-8')
    print(json.dumps({'output':str(args.output),'states':validated['states'],'automatic_earned':validated['automatic_earned'],'automatic_assessed_max':validated['automatic_assessed_max'],'total_points':None,'original_sha256':original_hash}))


if __name__=='__main__':main()
