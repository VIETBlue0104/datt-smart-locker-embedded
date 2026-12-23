from pathlib import Path
from docx import Document
import json, hashlib

root = Path(__file__).resolve().parents[1]
source = root / 'DeCuong_V4.docx'
doc = Document(source)
rows = []
for i, p in enumerate(doc.element.body.iter('{http://schemas.openxmlformats.org/wordprocessingml/2006/main}p')):
    text = ''.join(p.itertext()) if False else ''.join(t.text or '' for t in p.iter('{http://schemas.openxmlformats.org/wordprocessingml/2006/main}t'))
    rows.append({'i':i,'text':text})
(root/'report_work/source.json').write_text(json.dumps(rows, ensure_ascii=False, indent=2),encoding='utf-8')
(root/'report_work/source.sha256').write_text(hashlib.sha256(source.read_bytes()).hexdigest())
for row in rows:
    if row['text'].strip(): print(f"{row['i']:04d} {row['text']}")
