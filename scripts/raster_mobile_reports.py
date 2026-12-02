"""Rasterize Word-exported QA PDFs with the bundled Poppler."""
from pathlib import Path
from pdf2image import convert_from_path
from PIL import Image, ImageDraw

ROOT=Path(__file__).resolve().parents[1]
POPPLER=Path.home()/'.cache/codex-runtimes/codex-primary-runtime/dependencies/native/poppler/Library/bin'
for lab in [9,10,11]:
    directory=ROOT/f'.test-artifacts/docx-qa/lab{lab}'
    pages=convert_from_path(directory/f'Lab_{lab}.pdf',dpi=120,poppler_path=str(POPPLER))
    width=250;height=370
    sheet=Image.new('RGB',(width*3, height*((len(pages)+2)//3)), '#dddddd')
    draw=ImageDraw.Draw(sheet)
    for i,page in enumerate(pages):
        page.save(directory/f'page-{i+1}.png')
        page.thumbnail((width-12,height-28))
        x=(i%3)*width+6;y=(i//3)*height+22
        sheet.paste(page,(x,y))
        draw.text((x,y-17),f'Lab {lab} / {i+1}',fill='black')
    sheet.save(directory/'contact.png')
    print(f'Lab {lab}: {len(pages)} PNG pages')
