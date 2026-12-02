"""Current upper-wall seam repair capture, using fixed established entry cameras."""
from pathlib import Path
import hashlib, os
ROOT = Path(__file__).resolve().parents[3]
ADAPTER = ROOT / 'ferramentas/soviet_housing/video_exterior/render_entry_scratch_cleanup120.py'
EXPECTED_ADAPTER = '3c69541e6f448604fe94d7e63be6fb721d460f289307b1602893ec6af170ca51'
sha = lambda p: hashlib.sha256(Path(p).read_bytes()).hexdigest()
assert sha(ADAPTER) == EXPECTED_ADAPTER
os.environ.setdefault('ENTRY_SCRATCH_CASE', 'after')
os.environ.setdefault('ENTRY_SCRATCH_AFTER_SHA256', '83d95e93114c29568827efc38b3ba1f6f2b529550c88f9332c1dc94a5dbb9253')
code = ADAPTER.read_text(encoding='utf-8')
replacements = {
    "BASE=ROOT/'output/soviet-housing-video-exterior/review-65/entry-scratch-cleanup120'": "BASE=ROOT/'output/soviet-housing-video-exterior/review-65/entry-scratch-cleanup120/corrected'",
    "BASE/'candidate/model.glb'": "BASE/'candidate/bloco_baixo_video_envelhecido_entrada_sem_riscos.glb'",
    '(2000,2000),4.3': '(1280,1280),4.3',
    '(2400,1200),2.35': '(1600,800),2.35',
    "'protected_model_count':len(claim['protected_models'])": "'protected_model_count':len(claim['protected_models']),'entry_capture_dependency_sha256':sha(ADAPTER)",
}
for before, after in replacements.items():
    assert code.count(before) == 1, before
    code = code.replace(before, after)
exec(compile(code, str(ADAPTER), 'exec'), globals())
