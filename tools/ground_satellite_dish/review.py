"""Launch only this asset's owned review window."""
from pathlib import Path
import sys
sys.path.insert(0,str(Path(__file__).resolve().parents[1]/'court_followon_sequence'))
import importlib.util
spec=importlib.util.spec_from_file_location('sequence_review',Path(__file__).resolve().parents[1]/'court_followon_sequence/review.py')
module=importlib.util.module_from_spec(spec);spec.loader.exec_module(module)
run=module.run
if __name__=='__main__':run('ground_satellite_dish')
