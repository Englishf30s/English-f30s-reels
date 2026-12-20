const { chromium } = require('playwright');
const path = require('path');
const fs = require('fs');
const F0 = path.join(process.cwd(), 'node_modules/@fontsource');
const d = p => 'data:font/woff2;base64,' + fs.readFileSync(path.join(F0, p)).toString('base64');
const P = JSON.parse(fs.readFileSync(process.argv[2], 'utf8'));
const OUT = process.argv[3];
const TITLE = process.argv[4] || '20 جملة كل نهار';
const ENDQ = process.argv[5] || 'شحال من وحدة كنتي كتعرف؟';
fs.mkdirSync(OUT, { recursive: true });

const css = `
@font-face{font-family:NA;font-weight:700;src:url(${d('noto-sans-arabic/files/noto-sans-arabic-arabic-700-normal.woff2')})}
@font-face{font-family:NA;font-weight:900;src:url(${d('noto-sans-arabic/files/noto-sans-arabic-arabic-900-normal.woff2')})}
@font-face{font-family:Pop;font-weight:600;src:url(${d('poppins/files/poppins-latin-600-normal.woff2')})}
@font-face{font-family:Pop;font-weight:900;src:url(${d('poppins/files/poppins-latin-900-normal.woff2')})}
html,body{margin:0;width:1080px;height:1920px;background:transparent;overflow:hidden}
.c{position:absolute;left:0;right:0;display:flex;justify-content:center}
.pill{border-radius:999px;padding:12px 36px}
.badge{top:60px}.badge .pill{background:#07536B;color:#fff;font:900 38px Pop}
.head{top:140px}.head .pill{background:rgba(255,255,255,.94);color:#123F59;font:900 42px NA,Pop;direction:rtl;box-shadow:0 4px 14px rgba(0,0,0,.18)}
.head .n{color:#E8513A;font-family:Pop;unicode-bidi:isolate;direction:ltr}
.card{position:absolute;top:1100px;left:50%;transform:translateX(-50%);min-width:560px;max-width:900px;box-sizing:border-box;background:#fff;border:6px solid #123F59;border-radius:34px;padding:22px 54px 18px;text-align:center;box-shadow:0 10px 28px rgba(0,0,0,.28)}
.card .lat{font:600 64px/1.15 Pop;color:#123F59;white-space:nowrap}
.card .ar{font:900 70px/1.35 NA,Pop;color:#123F59;direction:rtl;white-space:nowrap}
.dot{position:absolute;top:-22px;left:50%;transform:translateX(-50%);width:40px;height:40px;border-radius:50%;background:#F3A43B;border:5px solid #123F59;box-sizing:border-box}
.en{top:1370px}.en .pill{font:900 58px Pop;color:#fff;padding:14px 46px;box-shadow:0 8px 20px rgba(0,0,0,.25);white-space:nowrap}
.endq{top:1040px}.endq .box{background:#fff;border:6px solid #123F59;border-radius:36px;padding:26px 40px;font:900 60px/1.45 NA,Pop;color:#123F59;direction:rtl;text-align:center;max-width:900px}
.endq .box .r{color:#E8513A}
.fol{top:1400px}.fol .pill{background:#F3A43B;color:#123F59;font:900 58px Pop;padding:20px 52px}
`;
const colors = ['#F3A43B', '#2E9E5B', '#E8513A', '#07536B', '#7B4FB5'];
const layers = {
  badge: `<div class="c badge"><div class="pill">@english.f30s</div></div>`,
  end: `<div class="c endq"><div class="box">${ENDQ}<br><span class="r">كتب الرقم فالكومونطير 👇</span></div></div><div class="c fol"><div class="pill">Follow @english.f30s</div></div>`,
};
P.forEach((p, i) => {
  const n = i + 1;
  layers[`head${String(n).padStart(2, '0')}`] = `<div class="c head"><div class="pill">${TITLE} · <span class="n">${n}/20</span></div></div>`;
  layers[`card${String(n).padStart(2, '0')}`] = `<div class="card"><div class="dot"></div><div class="lat">${p.latin}</div><div class="ar">${p.ar}</div></div>`;
  layers[`en${String(n).padStart(2, '0')}`] = `<div class="c en"><div class="pill" style="background:${colors[i % colors.length]}">${p.en}</div></div>`;
});
(async () => {
  const b = await chromium.launch();
  const pg = await b.newPage({ viewport: { width: 1080, height: 1920 } });
  for (const [k, h] of Object.entries(layers)) {
    await pg.setContent(`<html><head><style>${css}</style></head><body>${h}</body></html>`);
    await pg.evaluate(async () => { await Promise.all(['900 40px NA', '700 40px NA', '900 40px Pop', '600 40px Pop'].map(f => document.fonts.load(f))); await document.fonts.ready; });
    await pg.waitForTimeout(80);
    await pg.screenshot({ path: path.join(OUT, `${k}.png`), omitBackground: true });
  }
  await b.close();
})();
