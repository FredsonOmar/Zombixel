"""Explicit-candidate resource CLI with hash-bound machine-readable pass/fail."""
import argparse
import importlib.util
import json
from pathlib import Path

R=Path(__file__).resolve().parents[2]

def main():
    parser=argparse.ArgumentParser()
    parser.add_argument('model',type=Path)
    parser.add_argument('--report',required=True,type=Path)
    args=parser.parse_args()
    spec=importlib.util.spec_from_file_location('halfpipe_explicit_resource_audit',R/'ferramentas/roadside_return_point/audit.py')
    mod=importlib.util.module_from_spec(spec);spec.loader.exec_module(mod)
    result=mod.RoadAudit(args.model).run()
    result['passed']=result['status']=='PASS' and not result['errors'] and not result['warnings']
    args.report.write_text(json.dumps(result,indent=2)+'\n',encoding='utf-8')
    print(result['status'],result['sha256'],'passed',result['passed'])
    return 0 if result['passed'] else 1

if __name__=='__main__':raise SystemExit(main())
