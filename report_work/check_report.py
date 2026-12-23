from pathlib import Path
from docx import Document
import hashlib, json, re
from zipfile import ZipFile
root=Path(__file__).resolve().parents[1]
path=root/'DeCuong_V4_BanThamKhao_ChinhSua.docx'
d=Document(path)
text='\n'.join(''.join(t.text or '' for t in p.iter('{http://schemas.openxmlformats.org/wordprocessingml/2006/main}t')) for p in d.element.body.iter('{http://schemas.openxmlformats.org/wordprocessingml/2006/main}p'))
original=Document(root/'DeCuong_V4.docx')
sourcehash=hashlib.sha256((root/'DeCuong_V4.docx').read_bytes()).hexdigest()
stored=(root/'report_work/source.sha256').read_text().strip()
with ZipFile(path) as z:bad=z.testzip();media=[n for n in z.namelist() if n.startswith('word/media/')]
print(json.dumps({'original_unchanged':sourcehash==stored,'source_images':len(original.inline_shapes),'copy_images':len(d.inline_shapes),'media_files':len(media),'zip_error':bad,'words_approx':len(text.split()),'tables':len(d.tables),'placeholder_x':text.count('[x]'),'missing_figure':text.count('Hình 2.x'),'chapter_titles':re.findall(r'CHƯƠNG [123][^\n]*',text),'sections':[(s.page_width.cm,s.page_height.cm,s.left_margin.cm,s.right_margin.cm) for s in d.sections]},ensure_ascii=False,indent=2))
(root/'report_work/copy_text.txt').write_text(text,encoding='utf-8')
