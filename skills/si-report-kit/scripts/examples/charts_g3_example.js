// 예시: G3 스타일 막대·이중축 그래프(공개 통계 예시 2장). 실제 폭 4.7in. 실행: node charts_g3_example.js out.pptx
const pptxgen = require('pptxgenjs');
const path = require('path');
const pres = new pptxgen();
const W = 4.7, H = 2.0;
pres.defineLayout({ name: 'CH', width: W, height: H });
pres.layout = 'CH';
const G = require(path.join(__dirname, '../../../g3-seoulplan-design/scripts/g3_theme.js'))(pres);
const { C, F, tint, text, hline } = G;
pres.theme = { headFontFace: F.reg, bodyFontFace: F.reg };
const SOFT = tint(C.INDIGO, 0.3);      // 비교 막대
const GRAYBAR = 'BFC3CC';               // 취업지원 막대

// 막대그래프: plot = 그림틀 안 그림영역(인치) {l,t,r,b}. 값 라벨은 직접 그림(강조 막대만 굵게·강조색)
function bars(s, o) {
  const { x, y, w, h, cats, vals, colors, min = 0, max, major, plot, fmt, hi = [], gap = 90 } = o;
  const pw = w - plot.l - plot.r, ph = h - plot.t - plot.b;
  s.addChart(pres.charts.BAR, [{ name: o.name || '값', labels: cats, values: vals }], {
    x, y, w, h, barDir: 'col', barGapWidthPct: gap, chartColors: colors,
    layout: { x: plot.l / w, y: plot.t / h, w: pw / w, h: ph / h },
    valAxisMinVal: min, valAxisMaxVal: max, valAxisMajorUnit: major, valAxisHidden: !!o.hideVal,
    valAxisLabelFontFace: F.reg, valAxisLabelFontSize: 8, valAxisLabelColor: C.TEXT, valAxisLineShow: false,
    valAxisLabelFormatCode: o.valFmt || '0',
    valGridLine: o.hideVal ? { style: 'none' } : { color: C.LINE, size: 0.5 }, catGridLine: { style: 'none' },
    catAxisHidden: true, valAxisMajorTickMark: 'none',
    showLegend: false, showValue: false, showTitle: false,
  });
  // 가로축 선과 항목 이름은 직접 그림(두 줄 이름이 잘리지 않게)
  hline(s, x + plot.l, y + plot.t + ph, pw, 'B8BDC7', 0.75);
  const slot = pw / cats.length, bw = slot / (1 + gap / 100);
  const pos = vals.map((v, i) => ({
    cx: x + plot.l + slot * (i + 0.5), top: y + plot.t + ph * (1 - (v - min) / (max - min)), bw,
  }));
  cats.forEach((c, i) => text(s, G.lines(c.split('\n')), pos[i].cx - slot / 2, y + plot.t + ph + 0.03, slot, 0.3,
    { size: 8, color: C.TEXT, valign: 'top', ls: 1.1 }));
  if (fmt) vals.forEach((v, i) => {
    const on = hi.includes(i);
    text(s, fmt(v, i), pos[i].cx - 0.45, pos[i].top - 0.21, 0.9, 0.17,
      { size: o.lsize || 8, weight: on ? 'xbold' : 'reg', color: on ? (o.hiColor || C.INDIGO) : C.INK, valign: 'bottom' });
  });
  return pos;
}
const unit = (s, t, x, y) => text(s, t, x, y, 0.6, 0.14, { size: 8, color: C.TEXT, align: 'left' });

// ---------- 5. p.5 미국 1인(비고용) 사업체 수와 매출 추이 ----------
{
  const s = pres.addSlide();
  s.addNotes('p.5 「미국 1인(비고용) 사업체 수와 매출 추이(2015~2024)」 막대: 사업체 수(백만 개, 왼쪽 축), 선: 연간 매출(조 달러, 오른쪽 축). 자료: U.S. Census Bureau, Nonemployer Statistics');
  const yrs = ['2015', '2016', '2017', '2018', '2019', '2020', '2021', '2022', '2023', '2024'];
  const cnt = [24.3, 24.8, 25.7, 26.5, 27.1, 27.2, 28.5, 29.8, 30.4, 32.0];
  const rev = [1.15, 1.17, 1.23, 1.29, 1.34, 1.33, 1.50, 1.73, 1.75, 1.86];
  const x = 0, y = 0.08, w = W, h = 1.32, plot = { l: 0.26, t: 0.2, r: 0.3, b: 0.18 };
  const pw = w - plot.l - plot.r, ph = h - plot.t - plot.b;
  text(s, '백만 개', 0.02, 0.0, 0.6, 0.14, { size: 8, align: 'left' });
  text(s, '조 달러', W - 0.62, 0.0, 0.6, 0.14, { size: 8, align: 'right' });
  const axisCommon = { valAxisLabelFontFace: F.reg, valAxisLabelFontSize: 8, valAxisLabelColor: C.TEXT, valAxisLineShow: false, valAxisMajorTickMark: 'none' };
  s.addChart([
    { type: pres.charts.BAR, data: [{ name: '1인(비고용) 사업체 수', labels: yrs, values: cnt }],
      options: { barDir: 'col', barGapWidthPct: 70, chartColors: [SOFT, SOFT, SOFT, SOFT, SOFT, SOFT, SOFT, SOFT, SOFT, C.INDIGO] } },
    { type: pres.charts.LINE, data: [{ name: '연간 매출', labels: yrs, values: rev }],
      options: { chartColors: [C.NAVY], lineSize: 1.5, lineDataSymbol: 'circle', lineDataSymbolSize: 4, secondaryValAxis: true, secondaryCatAxis: true } },
  ], {
    x, y, w, h, layout: { x: plot.l / w, y: plot.t / h, w: pw / w, h: ph / h },
    valAxes: [
      Object.assign({ showValAxisTitle: false, valAxisMinVal: 0, valAxisMaxVal: 40, valAxisMajorUnit: 10, valGridLine: { color: C.LINE, size: 0.5 } }, axisCommon),
      Object.assign({ showValAxisTitle: false, valAxisMinVal: 0, valAxisMaxVal: 2.0, valAxisMajorUnit: 0.5, valAxisLabelFormatCode: '0.0', valGridLine: { style: 'none' } }, axisCommon),
    ],
    catAxes: [
      { catAxisTitle: '', catAxisLabelFontFace: F.reg, catAxisLabelFontSize: 8, catAxisLabelColor: C.TEXT, catAxisLineColor: 'B8BDC7', catAxisMajorTickMark: 'none' },
      { catAxisHidden: true },
    ],
    catGridLine: { style: 'none' }, showLegend: false,
  });
  const slot = pw / 10, by = (v) => y + plot.t + ph * (1 - v / 40), ly = (v) => y + plot.t + ph * (1 - v / 2.0);
  const cx = (i) => x + plot.l + slot * (i + 0.5);
  text(s, '24.3', cx(0) - 0.3, by(24.3) - 0.18, 0.6, 0.15, { size: 8, color: C.INK, valign: 'bottom' });
  text(s, '32.0', cx(9) - 0.3, by(32.0) + 0.03, 0.6, 0.15, { size: 8, weight: 'xbold', color: C.WHITE, valign: 'top' });
  text(s, '1.15', cx(0) - 0.3, ly(1.15) + 0.05, 0.6, 0.15, { size: 8, weight: 'bold', color: C.NAVY, valign: 'top' });
  text(s, '매출 1.86조 달러', cx(9) - 1.15, ly(1.86) - 0.2, 1.05, 0.15, { size: 8, weight: 'xbold', color: C.NAVY, align: 'right' });
  // 범례
  const lx = x + plot.l + 0.08, lyy = y + plot.t + 0.02;
  G.rect(s, lx, lyy + 0.03, 0.16, 0.08, SOFT);
  text(s, '1인(비고용) 사업체 수', lx + 0.2, lyy, 1.2, 0.14, { size: 8, align: 'left' });
  hline(s, lx + 1.35, lyy + 0.07, 0.18, C.NAVY, 1.5);
  text(s, '연간 매출', lx + 1.57, lyy, 0.6, 0.14, { size: 8, align: 'left' });
}

// ---------- 6. p.5 미국 신규 스타트업 중 1인 창업 비중 ----------
{
  const s = pres.addSlide();
  s.addNotes('p.5 「미국 신규 스타트업 중 1인 창업 비중(2019~2025년 상반기)」 단위: %. 자료: Carta, Solo Founders Report 2025');
  unit(s, '%', 0.02, 0.0);
  bars(s, {
    x: 0, y: 0.08, w: W, h: 1.32, cats: ['2019', '2020', '2021', '2022', '2023', '2024', '2025\n상반기'],
    vals: [23.7, 24.5, 26.0, 27.2, 27.8, 30.5, 36.3], colors: [SOFT, SOFT, SOFT, SOFT, SOFT, SOFT, C.INDIGO],
    max: 40, major: 10, gap: 90, plot: { l: 0.26, t: 0.12, r: 0.05, b: 0.3 }, hi: [6], fmt: (v) => v.toFixed(1) + '%',
  });
}


pres.writeFile({ fileName: process.argv[2] || 'charts_g3.pptx' }).then((f) => console.log('wrote', f));
