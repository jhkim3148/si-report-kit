import sys, xml.etree.ElementTree as ET
src, dst = sys.argv[1], sys.argv[2]
m = dict(a.split('=') for a in sys.argv[3:])  # bin=TAG
tree = ET.parse(src); root = tree.getroot()
done = []
for tx in root.iter('TEXT'):
    pic = tx.find('PICTURE')
    if pic is None: continue
    b = pic.find('.//IMAGE').get('BinItem')
    if b in m:
        for ch in list(tx): tx.remove(ch)
        ET.SubElement(tx, 'CHAR').text = f'[[{m[b]}]]'; done.append(b)
print('swapped', done); assert sorted(done) == sorted(m)
tree.write(dst, encoding='UTF-8', xml_declaration=True)
