// G3 서울플랜 디자인 도우미 (pptxgenjs)
// 사용: const G = require('<스킬경로>/scripts/g3_theme.js')(pres, { font: 'NanumSquare_ac' });
module.exports = function (pres, opt = {}) {
  const C = {
    NAVY: '303466', TEXT: '656C79', INK: '2B2F3A', LINE: 'D9DCE3', BG: 'F4F5F8', WHITE: 'FFFFFF',
    GREEN: '18BA7C', PINK: 'EE5C90', INDIGO: '5757DB', INDIGO2: '4343DD', SKY: '00B0F0',
    ORANGE: 'FA5C04', RED: 'FE3600', YELLOW: 'FFC305', BLUE: '126CF4',
  };
  const F = {
    light: opt.light || (opt.font ? opt.font + ' Light' : 'NanumSquare_ac Light'),
    reg: opt.font || 'NanumSquare_ac',
    bold: opt.bold || (opt.font ? opt.font + ' Bold' : 'NanumSquare_ac Bold'),
    xbold: opt.xbold || (opt.font ? opt.font + ' ExtraBold' : 'NanumSquare_ac ExtraBold'),
  };
  function tint(hex, a = 0.12) {
    const n = parseInt(hex, 16), r = n >> 16, g = (n >> 8) & 255, b = n & 255;
    const m = (c) => Math.round(255 - (255 - c) * a).toString(16).padStart(2, '0');
    return (m(r) + m(g) + m(b)).toUpperCase();
  }
  function rect(s, x, y, w, h, fill, o = {}) {
    s.addShape(pres.shapes.RECTANGLE, {
      x, y, w, h, fill: fill ? { color: fill } : { type: 'none' },
      line: o.line ? { color: o.line, width: o.lw ?? 0.75, dashType: o.dash } : { type: 'none' },
    });
  }
  function text(s, t, x, y, w, h, o = {}) {
    const face = o.face || (o.weight === 'light' ? F.light : o.weight === 'bold' ? F.bold : o.weight === 'xbold' ? F.xbold : F.reg);
    s.addText(t, {
      x, y, w, h, isTextBox: true, fontFace: face, fontSize: o.size ?? 8, bold: false,
      color: o.color ?? C.TEXT, align: o.align ?? 'center', valign: o.valign ?? 'middle', margin: o.margin ?? 0,
      lineSpacingMultiple: o.ls ?? 1.2, charSpacing: o.cs, fit: 'none',
    });
  }
  // runs: [['보통 ', null], ['강조', C.ORANGE]] → 한 줄 안에서 핵심어만 강조색
  function runs(arr, base = {}) {
    return arr.map(([t, color, extra], i) => ({ text: t, options: Object.assign({ color: color || base.color || C.TEXT }, extra || {}) }));
  }
  function lines(arr) {
    return arr.map((t, i) => ({ text: t, options: { breakLine: i < arr.length - 1 } }));
  }
  function hline(s, x, y, w, color = C.LINE, width = 0.75) {
    s.addShape(pres.shapes.LINE, { x, y, w, h: 0, line: { color, width } });
  }
  function arrow(s, x1, y1, x2, y2, color = C.TEXT, width = 1.25) {
    s.addShape(pres.shapes.LINE, {
      x: Math.min(x1, x2), y: Math.min(y1, y2), w: Math.abs(x2 - x1) || 0.001, h: Math.abs(y2 - y1) || 0.001,
      line: { color, width, endArrowType: 'triangle' }, flipH: x2 < x1, flipV: y2 < y1,
    });
  }
  // 1. 상단 색띠 카드
  function topbarCard(s, x, y, w, h, accent, o = {}) {
    rect(s, x, y, w, h, o.fill || C.WHITE, { line: C.LINE });
    rect(s, x + (o.inset ?? 0.06), y + (o.inset ?? 0.06), w - 2 * (o.inset ?? 0.06), o.bar ?? 0.05, accent);
  }
  // 2. 라벨 칩 (가로선 위에 얹힘)
  function chip(s, t, cx, y, w, h, accent, o = {}) {
    if (o.rule) hline(s, o.rule[0], y + h / 2, o.rule[1], accent, 1);
    rect(s, cx - w / 2, y, w, h, accent);
    text(s, t, cx - w / 2, y, w, h, { size: o.size ?? 8, weight: 'xbold', color: C.WHITE });
  }
  // 3. 연한 목록 상자
  function tintList(s, items, x, y, w, rowH, accent, o = {}) {
    items.forEach((t, i) => {
      const yy = y + i * (rowH + (o.gap ?? 0.04));
      rect(s, x, yy, w, rowH, tint(accent, o.a ?? 0.12));
      text(s, t, x + 0.04, yy, w - 0.08, rowH, { size: o.size ?? 8, color: o.color ?? C.INK, align: o.align ?? 'center' });
    });
  }
  // 5. 화살표 단계 바
  function chevronBar(s, labels, x, y, w, h, colors, o = {}) {
    const n = labels.length, ov = h * 0.32, sw = (w + ov * (n - 1)) / n;
    labels.forEach((t, i) => {
      const xx = x + i * (sw - ov);
      s.addShape(i === 0 ? 'homePlate' : 'chevron', { x: xx, y, w: sw, h, fill: { color: colors[i % colors.length] }, line: { type: 'none' } });
      text(s, t, xx + (i === 0 ? 0 : ov * 0.6), y, sw - ov * (i === 0 ? 0.9 : 1.5), h, { size: o.size ?? 8.5, weight: 'xbold', color: C.WHITE });
    });
  }
  // 6. 큰 숫자
  function bigNumber(s, num, unit, x, y, w, h, accent, o = {}) {
    s.addText([{ text: num, options: { fontFace: F.light, fontSize: o.size ?? 13, color: accent } },
      { text: unit ? ' ' + unit : '', options: { fontFace: F.reg, fontSize: o.usize ?? 8, color: C.TEXT } }],
    { x, y, w, h, isTextBox: true, align: o.align ?? 'center', valign: 'middle', margin: 0, fit: 'none' });
  }
  return { C, F, tint, rect, text, runs, lines, hline, arrow, topbarCard, chip, tintList, chevronBar, bigNumber };
};
