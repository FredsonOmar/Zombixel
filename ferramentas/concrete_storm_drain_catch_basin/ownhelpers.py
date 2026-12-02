from pathlib import Path
import hashlib,json
ROOT=Path('C:/Projects/jogo godot 2')
OUT=ROOT/'output/concrete-storm-drain-catch-basin'
def sha(p):return hashlib.sha256(p.read_bytes()).hexdigest()
def guard():
 p=ROOT/'ferramentas/concrete_storm_drain_catch_basin/ownership.json';d=json.loads(p.read_text(encoding='utf8'))
 assert d['id']=='concrete_storm_drain_catch_basin' and d['owner']=='fountain-follow-on-storm-drain'
 assert not OUT.is_symlink() and OUT.resolve().parent==(ROOT/'output').resolve()
 return p
def safe_file(n):
 guard();p=OUT/n
 assert not p.is_symlink() and p.resolve().parent==OUT.resolve()
 return p
