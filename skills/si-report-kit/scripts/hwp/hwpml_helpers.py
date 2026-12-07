"""HWPML(한글 XML) 편집 도우미 — si-hwp-builder용

사용 예:
    import sys; sys.path.insert(0, r'<키트>/scripts/hwp')
    from hwpml_helpers import Doc
    d = Doc('작업.xml')
    p = d.find_p('바꿀 문장 일부')
    d.set_text(p, '새 문장')
    new = d.make_para(d.find_p('복제할 ∙ 문단 일부'), '∙새 불릿 문장')
    d.insert_after(p, new)
    d.save('작업_v2.xml')

원칙: 새 서식을 만들지 말고 같은 문서의 기존 문단·표·행을 복제해 서식을 그대로 쓴다.
스타일 번호는 d.style_id('++각주')처럼 이름으로 찾는다(양식마다 번호가 다름).
SI리포트 양식의 본문 쪽 구조: 최상위 P 하나 = [옆 탭 표] + [본문 표(셀 PARALIST 안에 문단)].
"""
import copy
import sys
import xml.etree.ElementTree as ET

sys.stdout.reconfigure(encoding='utf-8')


class Doc:
    def __init__(self, path):
        self.tree = ET.parse(path)
        self.root = self.tree.getroot()
        self._inst = [1900500000]
        self.refresh()

    # ---------- 기본 ----------
    def refresh(self):
        """구조를 바꾼 뒤에는 부모 지도를 다시 만든다."""
        self.parent = {c: p for p in self.root.iter() for c in p}

    def save(self, path):
        self.tree.write(path, encoding='utf-8', xml_declaration=True)

    @staticmethod
    def ptext(p):
        return ''.join((ch.text or '') for t in p.findall('./TEXT') for ch in t if ch.tag == 'CHAR')

    def find_p(self, key, exact=False, start=False, idx=None):
        """문장으로 문단 찾기. 하나만 맞아야 한다(여럿이면 idx로 고름)."""
        hits = [p for p in self.root.iter('P')
                if (self.ptext(p) == key if exact else (self.ptext(p).startswith(key) if start else key in self.ptext(p)))]
        if idx is not None:
            return hits[idx]
        assert len(hits) == 1, (key, len(hits))
        return hits[0]

    def style_id(self, name):
        """스타일 이름(예: '++각주')으로 Id 찾기."""
        for s in self.root.iter('STYLE'):
            if s.get('Name') == name:
                return s.get('Id'), s.get('ParaShape'), s.get('CharShape')
        raise KeyError(name)

    # ---------- 문단 ----------
    def set_text(self, p, txt):
        """문단 글자만 바꾸고 서식(첫 글자 모양)은 유지."""
        chars = [c for t in p.findall('TEXT') for c in t if c.tag == 'CHAR']
        chars[0].text = txt
        for c in chars[1:]:
            if c.text:
                c.text = ''

    def make_para(self, template, txt):
        """template 문단을 복제해 글자만 txt로 바꾼 새 문단."""
        p = copy.deepcopy(template)
        ts = p.findall('TEXT')
        for extra in ts[1:]:
            p.remove(extra)
        t = ts[0]
        for c in list(t):
            t.remove(c)
        ET.SubElement(t, 'CHAR').text = txt
        return p

    def insert_after(self, ref, new):
        par = self.parent[ref]
        par.insert(list(par).index(ref) + 1, new)
        self.new_ids(new)
        self.refresh()

    def remove(self, el):
        self.parent[el].remove(el)
        self.refresh()

    def new_ids(self, el):
        """복제한 그림·표의 InstId 중복을 피한다."""
        for so in el.iter('SHAPEOBJECT'):
            self._inst[0] += 1
            so.attrib['InstId'] = str(self._inst[0])

    # ---------- 쪽 ----------
    def page_of(self, p):
        e = p
        while True:
            q = self.parent[e]
            if q.tag == 'SECTION':
                return e
            e = q

    @staticmethod
    def body_list(page):
        """본문 쪽 P에서 본문 표 셀의 PARALIST."""
        return page.findall('TEXT/TABLE')[-1].find('ROW/CELL/PARALIST')

    def redistribute(self, pages, paras, starts):
        """paras(본문 문단 목록)를 starts 문단에서 쪽을 나눠 pages에 다시 배치. 쪽이 모자라면 마지막 쪽을 복제."""
        segs, cur = [], []
        for p in paras:
            if p in starts and cur:
                segs.append(cur)
                cur = []
            cur.append(p)
        segs.append(cur)
        sec = self.parent[pages[0]]
        while len(pages) < len(segs):
            np_ = copy.deepcopy(pages[-1])
            self.new_ids(np_)
            np_.attrib['PageBreak'] = 'true'
            sec.insert(list(sec).index(pages[-1]) + 1, np_)
            pages.append(np_)
        for pg, seg in zip(pages, segs):
            bl = self.body_list(pg)
            for e in list(bl):
                bl.remove(e)
            for e in seg:
                bl.append(e)
        self.refresh()
        return pages

    # ---------- 표 ----------
    def table_of(self, p):
        e = p
        while e.tag != 'TABLE':
            e = self.parent[e]
        return e

    def cell_paras(self, cell, texts, template=None):
        pl = cell.find('PARALIST')
        q = pl.findall('P')
        base = template if template is not None else q[0]
        for e in q:
            pl.remove(e)
        for s in texts:
            pl.append(self.make_para(base, s))

    def build_table(self, model_table_p, header, body, widths, content_template=None):
        """같은 문서의 표(model_table_p: 표를 담은 문단)를 본떠 새 표 문단을 만든다.
        행 서식은 모델 표의 머리행/첫 행/중간 행/마지막 행을 순서대로 빌려 쓴다.
        widths 합은 모델 표 폭과 같게(HWPUNIT)."""
        newp = copy.deepcopy(model_table_p)
        mt = model_table_p.find('.//TABLE')
        rows_m = mt.findall('ROW')
        nt = newp.find('.//TABLE')
        for r in nt.findall('ROW'):
            nt.remove(r)
        n = len(widths)
        allrows = [header] + body
        nt.attrib.update(ColCount=str(n), RowCount=str(len(allrows)))
        total = 0
        for ri, vals in enumerate(allrows):
            tr = rows_m[0] if ri == 0 else (rows_m[-1] if ri == len(allrows) - 1 else rows_m[min(ri, len(rows_m) - 2)])
            tc = tr.findall('CELL')
            row = ET.SubElement(nt, 'ROW')
            for ci, v in enumerate(vals):
                src = tc[0] if ci == 0 else (tc[-1] if ci == n - 1 else tc[min(1, len(tc) - 1)])
                c = copy.deepcopy(src)
                c.attrib.update(ColAddr=str(ci), RowAddr=str(ri), Width=str(widths[ci]))
                self.cell_paras(c, [v] if isinstance(v, str) else v,
                                None if (ri == 0 or ci == 0) else content_template)
                row.append(c)
            total += int(tc[0].attrib['Height'])
        nt.find('SHAPEOBJECT/SIZE').attrib['Height'] = str(total)
        self.new_ids(newp)
        return newp


if __name__ == '__main__':
    d = Doc(sys.argv[1])
    for s in d.root.iter('STYLE'):
        print(s.get('Id'), s.get('Name'), 'PS', s.get('ParaShape'), 'CS', s.get('CharShape'))
