import sys, warnings
warnings.filterwarnings('ignore')
import pymupdf as fitz
sys.stdout.reconfigure(encoding='utf-8')
d = fitz.open(sys.argv[1])
print('pages', len(d))
for i in range(len(d)):
    print(i + 1, d[i].get_text()[:90].replace('\n', ' | '))
if len(sys.argv) > 3:
    a, b = int(sys.argv[3]), int(sys.argv[4])
    for i in range(a - 1, b):
        d[i].get_pixmap(dpi=int(sys.argv[5]) if len(sys.argv) > 5 else 70).save(f'{sys.argv[2]}/pg{i + 1}.png')
