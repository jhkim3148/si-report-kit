import sys, xml.etree.ElementTree as ET
sys.stdout.reconfigure(encoding='utf-8')
root=ET.parse(sys.argv[1]).getroot()
def ptext(p): return ''.join((ch.text or '') for t in p.findall('./TEXT') for ch in t if ch.tag=='CHAR')
def walk(p,d):
    t=ptext(p)
    tbs=[tb for tx in p.findall('TEXT') for tb in tx.findall('TABLE')]
    pics=[x.find('.//IMAGE').get('BinItem') for tx in p.findall('TEXT') for x in tx.findall('PICTURE')]
    fn=len([1 for tx in p.findall('TEXT') for x in tx.findall('FOOTNOTE')])
    print('  '*d+f'S{p.get("Style")} PS{p.get("ParaShape")}: {t[:100]}'+(f' PIC{pics}' if pics else '')+(f' FN{fn}' if fn else ''))
    for tb in tbs:
        print('  '*d+f' <TABLE {tb.get("RowCount")}x{tb.get("ColCount")} BF{tb.get("BorderFill")}>')
        for row in tb.findall('ROW'):
            for c in row.findall('CELL'):
                for q in c.find('PARALIST').findall('P'):
                    walk(q,d+1)
secs=list(root.iter('SECTION'))
for si,sec in enumerate(secs):
  for i,pg in enumerate(sec.findall('P')):
    print(f'##### SEC{si} TOP {i}')
    walk(pg,0)
