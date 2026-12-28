"""Decode files in memory. No uploads written to a shared filename."""
import base64, io, shutil, subprocess, threading
from pathlib import Path
from PIL import Image,ImageOps,UnidentifiedImageError
import pypdfium2 as pdf

PDF_LOCK=threading.Lock()  # PDFium is not thread-safe
LIMIT=8*1024*1024
MAX_PIXELS=16_000_000
DEFAULT_WINDOWS=Path('C:/Program Files/Tesseract-OCR/tesseract.exe')

def tesseract_path():
    return shutil.which('tesseract') or (str(DEFAULT_WINDOWS) if DEFAULT_WINDOWS.is_file() else None)

def png(image):
    b=io.BytesIO()
    image.save(b,format='PNG')
    return b.getvalue()

def preview(image):
    copy=image.copy()
    copy.thumbnail((1200,1550))
    return 'data:image/png;base64,'+base64.b64encode(png(copy)).decode('ascii')

def recognize(image):
    engine=tesseract_path()
    if not engine:
        raise ValueError('To read photos, install Tesseract with English data. You can paste text or use a selectable-text PDF now.')
    photo=ImageOps.autocontrast(image.convert('L'))
    photo.thumbnail((2200,2800))
    try:
        run=subprocess.run([engine,'stdin','stdout','-l','eng','--psm','6','tsv'],input=png(photo),
                           stdout=subprocess.PIPE,stderr=subprocess.DEVNULL,check=True,timeout=22)
    except (OSError,subprocess.SubprocessError):
        raise ValueError('Image recognition failed. Check Tesseract and its English language data, or paste the text.') from None
    return decode_tsv(run.stdout.decode("utf-8","replace"))


def decode_tsv(text):
    """Group Tesseract word boxes. Keep the minimum word score on each line."""
    groups={}
    for row in text.splitlines()[1:]:
        fields=row.split("\t",11)
        if len(fields)!=12 or fields[0]!="5" or not fields[-1].strip():
            continue
        key=tuple(fields[1:5])
        groups.setdefault(key,[]).append((fields[-1].strip(),float(fields[-2])))
    lines=[" ".join(word for word,_ in words) for words in groups.values()]
    scores=[round(min(score for _,score in words)) for words in groups.values()]
    return "\n".join(lines),scores

def pdf_pages(data):
    rendered=[]
    with PDF_LOCK:
        document=pdf.PdfDocument(data)
        try:
            if not 1<=len(document)<=4:
                raise ValueError('Choose a PDF with 1 to 4 pages.')
            for ix in range(len(document)):
                page=document[ix]
                try:
                    w,h=page.get_size()
                    if min(w,h)<20 or max(w,h)>5000:
                        raise ValueError('Unsupported page size.')
                    txtpage=page.get_textpage()
                    try: text=txtpage.get_text_bounded().strip()
                    finally: txtpage.close()
                    bitmap=page.render(scale=min(3.0,1900/max(w,h)))
                    try: image=bitmap.to_pil().convert('RGB').copy()
                    finally: bitmap.close()
                    rendered.append((text,image))
                finally: page.close()
        finally: document.close()
    return rendered

def read_file(data,quality=None):
    if not data or len(data)>LIMIT: raise ValueError('Choose a non-empty document up to 8 MB.')
    pdf_input=data.startswith(b'%PDF-')
    try:
        if pdf_input:
            rendered=pdf_pages(data)
        else:
            with Image.open(io.BytesIO(data),formats=['JPEG','PNG']) as image:
                if image.width*image.height>MAX_PIXELS or max(image.size)>8000:
                    raise ValueError('Choose an image under 16 megapixels and 8,000 px per side.')
                rendered=[('',ImageOps.exif_transpose(image).convert('RGB'))]
    except ValueError: raise
    except Exception:
        raise ValueError('Use a readable PNG, JPEG or unlocked PDF.') from None
    pages=[]; images=[]; sources=[]
    for embedded,image in rendered:
        if embedded:
            pages.append(embedded)
        else:
            text,scores=recognize(image)
            pages.append(text)
            if quality is not None:
                quality.update({(len(pages),i):s for i,s in enumerate(scores,1)})
        images.append(preview(image))
        sources.append('PDF text' if embedded else 'Tesseract OCR')
    if not any(pages): raise ValueError('No readable text. Try a clearer printed sample or paste its text.')
    if sum(map(len,pages))>24_000: raise ValueError('Use a document under 24,000 characters.')
    return pages, images, ' + '.join(dict.fromkeys(sources))
