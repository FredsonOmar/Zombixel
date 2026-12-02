"""151: height restoration only; frozen150small radii/centers and149macro."""
from pathlib import Path
import copy,json,runpy


def recipes(children,c):
    parents=json.loads(Path(c['parent_records']).read_text());rows=copy.deepcopy(children)
    for row in rows:row['height']=parents[row['parent150']]['height']
    return rows


def compose(original,substrate,macro,rows,c,profile):
    # Frozen composition150 already traces the exact profile144/substrate path.
    return runpy.run_path(str(Path(__file__).with_name('surface_scale150.py')))['compose'](original,substrate,macro,rows,c,profile)
