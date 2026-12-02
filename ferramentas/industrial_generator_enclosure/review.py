"""Use the existing configured viewer for this claimed generator only."""
from pathlib import Path
import importlib.util,sys
ROOT=Path(__file__).resolve().parents[2]

def load(name,path):
    spec=importlib.util.spec_from_file_location(name,path);module=importlib.util.module_from_spec(spec);spec.loader.exec_module(module);return module

def checked_claim(asset):
    if asset!='industrial_generator_enclosure':raise ValueError('Unexpected asset')
    return load('rack_claim_guard',Path(__file__).parent/'build_checked.py').claim()

if __name__=='__main__':
    sys.path.insert(0,str(ROOT/'ferramentas/court_followon_sequence'))
    viewer=load('rack_configured_review',ROOT/'ferramentas/court_followon_sequence/review.py');viewer.claim_for=checked_claim;viewer.run('industrial_generator_enclosure')
