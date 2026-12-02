"""Keep b construction but seat notices against glass as thin applied sheets."""
from pathlib import Path
SOURCE=Path(__file__).with_name('author_entrance_b.py')
text=SOURCE.read_text(encoding='utf-8')
a="OUT=ROOT/'output/soviet-grocery-store/v8-entrance/raw-b'"
b="OUT=ROOT/'output/soviet-grocery-store/v8-entrance/raw-c'"
if text.count(a)!=1:raise RuntimeError('Raw output anchor drift')
text=text.replace(a,b)
anchor='for a,b in changes.items():'
if text.count(anchor)!=1:raise RuntimeError('Recipe anchor drift')
extra={
 " box(name,(x-w/2,-3.348,z-h/2),(x+w/2,-3.338,z+h/2),m)":" box(name,(x-w/2,-3.3165,z-h/2),(x+w/2,-3.3151,z+h/2),m)",
 "    box(name+' abstract line '+str(k),(x-w*.32,-3.350,zz),(x-w*.32+width,-3.348,zz+.004),ink)":"    box(name+' abstract line '+str(k),(x-w*.32,-3.3168,zz),(x-w*.32+width,-3.3165,zz+.004),ink)",
}
text=text.replace(anchor,'changes.update('+repr(extra)+')\n'+anchor)
exec(compile(text,str(SOURCE),'exec'),globals())
