import sys, xml.etree.ElementTree as ET
sys.stdout.reconfigure(encoding='utf-8')
root = ET.parse(sys.argv[1]).getroot()
parent = {c: p for p in root.iter() for c in p}
for pic in root.iter('PICTURE'):
    img = pic.find('.//IMAGE'); sz = pic.find('SHAPEOBJECT/SIZE')
    # nearest enclosing TABLE and CELL
    n = pic; cell = None; tbl = None
    while n in parent:
        n = parent[n]
        if n.tag == 'CELL' and cell is None: cell = n
        if n.tag == 'TABLE': tbl = n; break
    txt = ''.join((c.text or '') for c in tbl.iter('CHAR'))[:70] if tbl is not None else ''
    print(img.get('BinItem') if img is not None else '?', 'w', round(int(sz.get('Width'))/7200*25.4,1), 'h', round(int(sz.get('Height'))/7200*25.4,1),
          'cellW', round(int(cell.get('Width'))/7200*25.4,1) if cell is not None else '-', '|', txt)
