import sys, base64, zlib
import xml.etree.ElementTree as ET
root = ET.parse(sys.argv[1]).getroot()
for b in root.iter('BINDATA'):
    if b.attrib['Id'] in sys.argv[3:]:
        t = b.text
        raw = base64.b64decode(t)
        print(b.attrib, 'textlen', len(t), 'newlines', t.count('\n'), 'raw', len(raw), raw[:8])
        if b.attrib.get('Compress') == 'true':
            try:
                raw = zlib.decompress(raw, -15)
            except Exception as e:
                print('decomp fail', e)
        open(f"{sys.argv[2]}/bin{b.attrib['Id']}.png", 'wb').write(raw)
