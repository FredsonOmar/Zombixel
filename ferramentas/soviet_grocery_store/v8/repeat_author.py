"""Reauthor final raw-c recipe into a fresh repeat-only destination."""
from pathlib import Path
SOURCE=Path(__file__).with_name('author_entrance_c.py')
text=SOURCE.read_text(encoding='utf-8')
a="OUT=ROOT/'output/soviet-grocery-store/v8-entrance/raw-c'"
b="OUT=ROOT/'output/soviet-grocery-store/v8-entrance/raw-repeat-c'"
if text.count(a)!=1:raise RuntimeError('Repeat output anchor drift')
text=text.replace(a,b)
exec(compile(text,str(SOURCE),'exec'),globals())
