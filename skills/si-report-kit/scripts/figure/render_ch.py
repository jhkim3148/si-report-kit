import sys, fitz
from PIL import Image, ImageOps
pdf, prefix = sys.argv[1], sys.argv[2]
half = {int(x) for x in sys.argv[3].split(',')} if len(sys.argv) > 3 and sys.argv[3] else set()  # 반폭(2.3in)으로 자를 슬라이드 번호, 예: 2,3
doc = fitz.open(pdf)
for i, page in enumerate(doc, 1):
    pix = page.get_pixmap(dpi=300)
    im = Image.frombytes('RGB', (pix.width, pix.height), pix.samples)
    if i in half:
        im = im.crop((0, 0, int(2.3 * 300), im.height))
    bbox = ImageOps.invert(im.convert('L')).point(lambda v: 255 if v > 8 else 0).getbbox()
    top = max(0, bbox[1] - 6); bot = min(im.height, bbox[3] + 6)
    im = im.crop((0, top, im.width, bot))
    out = f'{prefix}{i}.png'
    im.save(out, dpi=(300, 300))
    print(out, im.size, 'mm', round(im.width / 300 * 25.4, 1), 'x', round(im.height / 300 * 25.4, 1))
