"""Browser checks of the site, in a real (headless) Chrome: do the answer cards fit at every width, do the screens look right (screenshots),
how fast does the map appear, and does the music behave (handoff 05, steps 3, 7, 8 and 10).

Needs the site running at http://localhost:8501 and the scratch environment of handoff 03 (choreographer and Chrome, which came with
kaleido; they are not in requirements.txt and the site never uses them):

  <scratch env>/bin/python scripts/check_layout.py [--quick]      (--quick: only 1,440 and 390 pixels)

The test is silent: it forces every audio element in the test page to stay muted (the music still "plays" for the checks).

Writes output/layout_check.md, output/layout_check.json and the pictures in output/screenshots/ (1,440 and 390 pixels wide).
"""
import asyncio
import base64
import json
import statistics
import sys
from pathlib import Path

from choreographer import Browser

C = Path(__file__).resolve().parent.parent
URL = "http://localhost:8501"
SHOTS = C / "output" / "screenshots"
SHOTS.mkdir(parents=True, exist_ok=True)
WIDTHS = [1440, 390] if "--quick" in sys.argv else [1440, 1280, 1024, 768, 390]      # --quick: only the two widths the handoff names (a shorter run)
PICTURE_WIDTHS = (1440, 390)
HEIGHT = 900
lines, J = [], {"widths": {}}

HELPERS = r"""
window.__sleep = ms => new Promise(r => setTimeout(r, ms));
window.__btn = (pred) => [...document.querySelectorAll('button')].find(b => pred(b.innerText.trim()));
window.__wait = async (fn, ms=60000) => { const t=performance.now(); while (performance.now()-t < ms) { const v = fn(); if (v) return v; await __sleep(30);} return null; };
window.__paths = () => document.querySelectorAll('.js-plotly-plot .choroplethlayer path').length;
window.__cards = () => {
  const out = [];
  document.querySelectorAll('.st-key-answer_cards button').forEach(b => {
    const r = b.getBoundingClientRect();
    const inner = [...b.querySelectorAll('p, div, span')].filter(e => e.innerText && e.innerText.trim() && e.getBoundingClientRect().width > 0 && e.getBoundingClientRect().height > 0);   // boxes with a size only: Streamlit keeps an empty hidden span in each button
    let textOut = false;
    inner.forEach(e => { const q = e.getBoundingClientRect(); if (q.bottom > r.bottom + 1 || q.top < r.top - 1 || q.right > r.right + 1 || q.left < r.left - 1) textOut = true; });
    out.push({text: b.innerText.trim().slice(0, 40), top: Math.round(r.top), left: Math.round(r.left), w: Math.round(r.width), h: Math.round(r.height),
              clipY: b.scrollHeight > b.clientHeight + 1, clipX: b.scrollWidth > b.clientWidth + 1, textOut,
              ellipsis: inner.some(e => getComputedStyle(e).textOverflow === 'ellipsis' && e.scrollWidth > e.clientWidth + 1)});
  });
  return out;
};
window.__overlaps = (sel) => {
  // every box of text (HTML text and SVG text) that overlaps another box of text; boxes that contain each other (a bold word in a paragraph) are not counted
  const els = [...document.querySelectorAll(sel || 'body *')].filter(e => {
    if (e.closest('details:not([open]) > :not(summary)') || e.closest('.modebar') || e.closest('[data-testid=stToolbar]') || e.closest('.st-key-music') || e.closest('script') || e.closest('style')) return false;
    const cs = getComputedStyle(e); if (cs.visibility === 'hidden' || cs.display === 'none' || +cs.opacity === 0) return false;
    if (!([...e.childNodes].some(n => n.nodeType === 3 && n.textContent.trim().length > 0))) return false;
    const r = e.getBoundingClientRect(); return r.width > 1 && r.height > 1;
  });
  // what can be seen: the page scrolls inside stMain, which clips anything scrolled above or below it
  const clip = document.querySelector('[data-testid=stMain]').getBoundingClientRect();
  const rects = els.map(e => { const r = e.getBoundingClientRect(); if (!e.closest('[data-testid=stMain]')) return r;
    return {left: r.left, right: r.right, top: Math.max(r.top, clip.top), bottom: Math.min(r.bottom, clip.bottom)}; });
  const out = [];
  for (let i = 0; i < els.length; i++) for (let j = i + 1; j < els.length; j++) {
    if (els[i].contains(els[j]) || els[j].contains(els[i])) continue;
    const a = rects[i], b = rects[j];
    const ix = Math.min(a.right, b.right) - Math.max(a.left, b.left), iy = Math.min(a.bottom, b.bottom) - Math.max(a.top, b.top);
    if (ix > 2 && iy > 2) out.push([els[i].textContent.trim().slice(0, 30), els[j].textContent.trim().slice(0, 30), Math.round(ix), Math.round(iy)]);
  }
  return {texts: els.length, overlaps: out.slice(0, 12), n: out.length};
};
window.__mapFrame = () => {
  const frame = document.querySelector('.st-key-chart_map').getBoundingClientRect();
  const mb = document.querySelector('.st-key-chart_map .modebar').getBoundingClientRect();
  const he = [...document.querySelectorAll('h3')].find(e => e.innerText.startsWith('Where your top')); const rg = document.createRange(); rg.selectNodeContents(he); const h = rg.getBoundingClientRect();   // the box of the words, not of the heading's padding
  const card = {bottom: Math.max(...[...document.querySelectorAll('.gor-top')].map(c => c.getBoundingClientRect().bottom))};
  const inside = r => r.left >= frame.left - 1 && r.right <= frame.right + 1 && r.top >= frame.top - 1 && r.bottom <= frame.bottom + 1;
  return {buttons_inside: inside(mb), buttons_corner: (frame.right - mb.right) < 40 && (mb.top - frame.top) < 40,
          title_visible: h.width > 20 && h.left >= 0 && h.right <= innerWidth + 1, title_above_frame: h.bottom <= frame.top + 1, title_gap_to_frame: Math.round(frame.top - h.bottom),
          gap_card_to_title: Math.round(h.top - card.bottom), frame: [Math.round(frame.width), Math.round(frame.height)], buttons: [Math.round(mb.width), Math.round(mb.height)]};
};
window.__muteClear = async () => {
  // the page scrolls inside stMain: if the button's box never meets stMain's box, it covers no content at any scroll position
  const main = document.querySelector('[data-testid=stMain]'), b = document.getElementById('gor-mute');
  const out = [];
  for (const f of [0, 0.35, 0.7, 1]) {
    main.scrollTo(0, f * (main.scrollHeight - main.clientHeight)); await __sleep(350);
    const m = main.getBoundingClientRect(), r = b.getBoundingClientRect();
    const meets = Math.min(r.right, m.right) > Math.max(r.left, m.left) && Math.min(r.bottom, m.bottom) > Math.max(r.top, m.top);
    const top = document.elementFromPoint(r.x + r.width / 2, r.y + r.height / 2);
    out.push({at: f, meets, on_top: top === b, gap: Math.round(m.top - r.bottom), page_ends_on_screen: Math.round(m.bottom) <= innerHeight + 1});
  }
  main.scrollTo(0, 0); await __sleep(200);
  const hb = document.elementFromPoint(innerWidth / 2, main.getBoundingClientRect().top + 20);
  return {positions: out, header_blocks: !!hb.closest('[data-testid=stHeader]')};
};
window.__pageOverflow = () => document.documentElement.scrollWidth > window.innerWidth + 1 || document.body.scrollWidth > window.innerWidth + 1;
"""


def say(s=""):
    lines.append(s)
    print(s)


class Page:
    def __init__(self, tab):
        self.tab = tab

    async def js(self, expr):
        r = await self.tab.send_command("Runtime.evaluate", params={"expression": expr, "awaitPromise": True, "returnByValue": True})
        res = r.get("result", {})
        if "exceptionDetails" in res:
            raise RuntimeError(json.dumps(res["exceptionDetails"])[:400])
        return res.get("result", {}).get("value")

    async def size(self, width, height=HEIGHT):
        await self.tab.send_command("Emulation.setDeviceMetricsOverride", params={"width": width, "height": height, "deviceScaleFactor": 1, "mobile": width < 500})

    async def click(self, text_expr):
        """A real mouse click (so the browser counts it as the visitor's gesture) on the first button whose text matches the JS predicate."""
        box = await self.js(f"(async()=>{{const b=await __wait(()=>__btn({text_expr})); b.scrollIntoView({{block:'center'}}); await __sleep(150); const r=b.getBoundingClientRect(); return [r.left+r.width/2, r.top+r.height/2];}})()")
        x, y = box
        for typ in ("mouseMoved", "mousePressed", "mouseReleased"):
            await self.tab.send_command("Input.dispatchMouseEvent", params={"type": typ, "x": x, "y": y, "button": "left", "clickCount": 1})
        await asyncio.sleep(0.45)

    async def options_for(self, label, text):
        """Type into a select box, read the options it offers, then close it again without choosing."""
        box = await self.js(f"(async()=>{{const w=[...document.querySelectorAll('[data-testid=stSelectbox]')].find(e=>e.innerText.includes({json.dumps(label)})); const i=w.querySelector('input'); i.scrollIntoView({{block:'center'}}); await __sleep(150); const r=i.getBoundingClientRect(); return [r.left+r.width/2, r.top+r.height/2];}})()")
        x, y = box
        for typ in ("mousePressed", "mouseReleased"):
            await self.tab.send_command("Input.dispatchMouseEvent", params={"type": typ, "x": x, "y": y, "button": "left", "clickCount": 1})
        await self.tab.send_command("Input.insertText", params={"text": text})
        await asyncio.sleep(0.8)
        found = await self.js("[...document.querySelectorAll('[role=option]')].map(o=>o.innerText.trim())")
        for typ in ("keyDown", "keyUp"):
            await self.tab.send_command("Input.dispatchKeyEvent", params={"type": typ, "key": "Escape", "code": "Escape", "windowsVirtualKeyCode": 27})
        await asyncio.sleep(0.6)
        await self.js("document.activeElement && document.activeElement.blur()")
        await asyncio.sleep(0.4)
        return found

    async def type_into(self, label, text):
        box = await self.js(f"(async()=>{{const w=[...document.querySelectorAll('[data-testid=stSelectbox]')].find(e=>e.innerText.includes({json.dumps(label)})); const i=w.querySelector('input'); i.scrollIntoView({{block:'center'}}); await __sleep(150); const r=i.getBoundingClientRect(); return [r.left+r.width/2, r.top+r.height/2];}})()")
        x, y = box
        for typ in ("mousePressed", "mouseReleased"):
            await self.tab.send_command("Input.dispatchMouseEvent", params={"type": typ, "x": x, "y": y, "button": "left", "clickCount": 1})
        await self.tab.send_command("Input.insertText", params={"text": text})
        await asyncio.sleep(0.5)
        for typ in ("keyDown", "keyUp"):
            await self.tab.send_command("Input.dispatchKeyEvent", params={"type": typ, "key": "Enter", "code": "Enter", "windowsVirtualKeyCode": 13})
        await asyncio.sleep(0.9)

    async def shot_el(self, name, width, selector):
        """A picture of one element (scrolled into view)."""
        if width not in PICTURE_WIDTHS:
            return
        r = await self.js("(async()=>{const e=document.querySelector(%s); e.scrollIntoView({block:'start'}); await __sleep(500); const q=e.getBoundingClientRect(); return [q.left,q.top,q.width,Math.min(q.height, innerHeight-q.top)];})()" % json.dumps(selector))
        x, y, w, h = r
        shot = await self.tab.send_command("Page.captureScreenshot", params={"format": "png", "clip": {"x": max(0, x), "y": max(0, y), "width": w, "height": h, "scale": 1}})
        (SHOTS / f"{width}_{name}.png").write_bytes(base64.b64decode(shot["result"]["data"]))

    async def shot(self, name, width, full=False):
        if width not in PICTURE_WIDTHS:
            return
        if full:
            h = await self.js("document.querySelector('[data-testid=stMain]').scrollHeight")
            await self.size(width, min(int(h) + 80, 9000))                      # 80: the strip above the page, and a little spare
            await asyncio.sleep(1.2)
        r = await self.tab.send_command("Page.captureScreenshot", params={"format": "png"})
        data = r["result"]["data"]
        (SHOTS / f"{width}_{name}.png").write_bytes(base64.b64decode(data))
        if full:
            await self.size(width)
            await asyncio.sleep(0.5)


async def measure(page, width, label, bad):
    cards = await page.js("__cards()")
    overflow = await page.js("__pageOverflow()")
    rows = {}
    for c in cards:
        rows.setdefault(c["top"], []).append(c)
    uneven = [t for t, cs in rows.items() if len({c["h"] for c in cs}) > 1]
    problems = [c["text"] for c in cards if c["clipY"] or c["clipX"] or c["textOut"] or c["ellipsis"]]
    ok = bool(cards) and not problems and not uneven and not overflow
    if not ok:
        bad.append(f"{width}px {label}: clipped {problems}, uneven rows {uneven}, page overflow {overflow}")
    return {"label": label, "cards": len(cards), "tallest": max((c["h"] for c in cards), default=0), "ok": ok}


async def run_width(browser, width, bad):
    tab = await browser.create_tab(URL)
    page = Page(tab)
    await page.size(width)
    await tab.send_command("Page.enable")
    await asyncio.sleep(2.5)
    await page.js(HELPERS)
    await page.js("(()=>{const P=HTMLMediaElement.prototype, m=Object.getOwnPropertyDescriptor(P,'muted'), v=Object.getOwnPropertyDescriptor(P,'volume'), play=P.play; Object.defineProperty(P,'muted',{get(){return true}, set(x){m.set.call(this,true)}, configurable:true}); Object.defineProperty(P,'volume',{get(){return 0}, set(x){v.set.call(this,0)}, configurable:true}); P.play=function(){m.set.call(this,true); v.set.call(this,0); return play.call(this)}; return 1})()")   # keep the test silent: the real element is muted and set to volume 0 before it plays
    res = {"questions": []}
    await page.js("__wait(()=>__btn(t=>t==='Begin'))")
    res["audio_before_begin"] = await page.js("!!document.querySelector('.st-key-music audio')")
    res["mute_label_before"] = await page.js("document.getElementById('gor-mute')?.innerText")
    res["mute_box_welcome"] = await page.js("(()=>{const b=document.getElementById('gor-mute'); if(!b) return {ok:false, why:'no button'}; const r=b.getBoundingClientRect(), cs=getComputedStyle(b);   const top=document.elementFromPoint(r.x+r.width/2, r.y+r.height/2);   return {ok: cs.position==='fixed' && cs.visibility==='visible' && r.width>40 && r.height>16 && r.x>=0 && r.y>=0 && r.right<=innerWidth && r.bottom<=innerHeight && (top===b), box:[Math.round(r.x),Math.round(r.y),Math.round(r.width),Math.round(r.height)], position:cs.position, on_top:top===b, label:b.innerText};})()")
    res["fonts"] = await page.js("(async()=>{await document.fonts.ready; return {cinzel: document.fonts.check('bold 16px Cinzel'), decorative: document.fonts.check('16px \"Cinzel Decorative\"'), garamond: document.fonts.check('16px \"EB Garamond\"')};})()")
    res["welcome_overflow"] = await page.js("__pageOverflow()")
    await page.shot("01_welcome", width)
    await page.click("t=>t==='Begin'")
    await page.js("__wait(()=>document.querySelector('h2'))")
    # the music: the click on Begin is a real mouse click
    await asyncio.sleep(1.5)
    res["audio_after_begin"] = await page.js("(()=>{const a=document.querySelector('.st-key-music audio'); return a ? {paused:a.paused, loop:a.loop, duration:a.duration, error:a.error&&a.error.code, label:document.getElementById('gor-mute').innerText} : null;})()")
    # question 1: home
    res["questions"].append(await measure(page, width, "home", bad))
    await page.shot("02_home", width)
    res["home_button_before"] = await page.js("(()=>{const b=__btn(t=>t==='This is my home county'); const cs=getComputedStyle(b); return {disabled:b.disabled, border:cs.borderTopStyle, cursor:cs.cursor, background:cs.backgroundColor};})()")
    res["state_search"] = {}
    for typed in ("AR", "Arkansas"):
        res["state_search"][typed] = await page.options_for("Home state", typed)
        if "Arkansas (AR)" not in res["state_search"][typed]:
            bad.append(f"{width}px typing {typed!r} does not find Arkansas (AR): {res['state_search'][typed][:6]}")
    hb = res["home_button_before"]
    if not (hb["disabled"] and hb["border"] == "dashed" and hb["cursor"] == "not-allowed"):
        bad.append(f"{width}px the home button does not look disabled before a county is picked: {hb}")
    await page.type_into("Home state", "Arkansas")
    await page.type_into("Home county", "Benton")
    await page.click("t=>t==='This is my home county'")
    await page.js("__wait(()=>[...document.querySelectorAll('h2')].some(h=>h.innerText.includes('close to home')))")
    res["questions"].append(await measure(page, width, "distance", bad))
    await page.shot("03_distance", width)
    await page.click("t=>t==='It would be nice'")
    await page.js("__wait(()=>[...document.querySelectorAll('h2')].some(h=>h.innerText.includes('kind of place')))")
    res["questions"].append(await measure(page, width, "place size", bad))
    await page.shot("04_place", width)
    await page.click("t=>t.startsWith('Mid-size')")
    await page.js("__wait(()=>[...document.querySelectorAll('h2')].some(h=>h.innerText.includes('How much')))")
    res["questions"].append(await measure(page, width, "place size matters", bad))
    await page.shot("05_place_weight", width)
    await page.click("t=>t==='A lot'")
    # the trade-offs: measure every one; mute the music in the middle to check that the choice is remembered
    n = 0
    for i in range(14):
        await asyncio.sleep(0.6)
        done = await page.js("!!__btn(t=>t==='Start over')")
        if done:
            break
        await page.js("__wait(()=>document.querySelector('.st-key-answer_cards button'))")
        res["questions"].append(await measure(page, width, f"trade-off {n + 1}", bad))
        if n == 0:
            await page.shot("06_trade_off", width)
        if n == 2:
            await page.js("document.getElementById('gor-mute').click()")
            await asyncio.sleep(0.4)
            res["muted"] = await page.js("(()=>{const a=document.querySelector('.st-key-music audio'); return {paused:a.paused, stored:sessionStorage.getItem('gor_muted'), label:document.getElementById('gor-mute').innerText};})()")
        if n == 4:
            res["still_muted_after_questions"] = await page.js("(()=>{const a=document.querySelector('.st-key-music audio'); return {paused:a.paused, label:document.getElementById('gor-mute').innerText};})()")
            await page.js("document.getElementById('gor-mute').click()")
            await asyncio.sleep(0.6)
            res["unmuted"] = await page.js("(()=>{const a=document.querySelector('.st-key-music audio'); return {paused:a.paused, stored:sessionStorage.getItem('gor_muted'), label:document.getElementById('gor-mute').innerText};})()")
        await page.js("document.querySelectorAll('.st-key-answer_cards button')[%d].click()" % (n % 2))
        n += 1
    res["trade_off_questions"] = n
    await page.js("__wait(()=>__paths()>=3000)")
    await asyncio.sleep(1.0)
    res["results_overflow"] = await page.js("__pageOverflow()")
    await page.js("document.querySelector('.st-key-chart_map').scrollIntoView(); __sleep(300)")
    res["overlap_page"] = await page.js("__overlaps()")
    await page.shot("18_scrolled_under_the_music_button", width)
    res["map_frame"] = await page.js("__mapFrame()")
    res["scatter_labels"] = await page.js("(async()=>{document.querySelector('.st-key-chart_pay_rent').scrollIntoView(); await __sleep(600); return __overlaps('.st-key-chart_pay_rent text, .st-key-chart_pay_rent .gor-key *');})()")
    res["map_texts"] = await page.js("__overlaps('.st-key-chart_map text')")
    res["mute_box_results"] = await page.js("(()=>{const b=document.getElementById('gor-mute'); if(!b) return {ok:false, why:'no button'}; const r=b.getBoundingClientRect(), cs=getComputedStyle(b);   const top=document.elementFromPoint(r.x+r.width/2, r.y+r.height/2);   return {ok: cs.position==='fixed' && cs.visibility==='visible' && r.width>40 && r.height>16 && r.x>=0 && r.y>=0 && r.right<=innerWidth && r.bottom<=innerHeight && (top===b), box:[Math.round(r.x),Math.round(r.y),Math.round(r.width),Math.round(r.height)], position:cs.position, on_top:top===b, label:b.innerText};})()")
    res["mute_clear"] = await page.js("__muteClear()")
    mc_ = res["mute_clear"]
    if mc_["header_blocks"] or any(p_["meets"] or not p_["on_top"] or not p_["page_ends_on_screen"] for p_ in mc_["positions"]):
        bad.append(f"{width}px the music button meets the page, or the page is cut off: {mc_}")
    for k_ in ("mute_box_welcome", "mute_box_results"):
        if not res[k_]["ok"]:
            bad.append(f"{width}px the mute button is not fixed, fully on screen and on top ({k_}): {res[k_]}")
    for k_, label_ in (("overlap_page", "text overlaps another element on the results screen"), ("scatter_labels", "pay-against-rent labels overlap"), ("map_texts", "map text overlaps")):
        if res[k_]["n"]:
            bad.append(f"{width}px {label_}: {res[k_]['overlaps'][:4]}")
    mf = res["map_frame"]
    if not (mf["buttons_inside"] and mf["buttons_corner"] and mf["title_visible"] and mf["title_above_frame"] and mf["gap_card_to_title"] >= 16):
        bad.append(f"{width}px map: {mf}")
    await page.js("window.scrollTo(0,0); document.querySelector('[data-testid=stMain]').scrollTo(0,0)")
    await page.shot("07_results_top", width)
    await page.shot_el("12_filters_panel", width, ".st-key-filters")
    await page.shot_el("13_top_three", width, "[data-testid=stHorizontalBlock]:has(.gor-top1)")
    # the map: no zoom by the wheel or by dragging, and three large buttons that zoom in, zoom out and reset
    res["map_controls"] = await page.js("""(async()=>{
      const gd=document.querySelector('.st-key-chart_map .js-plotly-plot'); gd.scrollIntoView(); await __sleep(400);
      const sc=()=>gd._fullLayout.geo._subplot.projection.scale();
      const s0=sc(); const g=gd.querySelector('.geo'); const r=g.getBoundingClientRect();
      g.dispatchEvent(new WheelEvent('wheel',{deltaY:-800,bubbles:true,clientX:r.left+r.width/2,clientY:r.top+r.height/2})); await __sleep(400);
      const afterWheel=sc();
      const btn=n=>document.querySelector('.st-key-chart_map .modebar-btn[data-title="'+n+'"]');
      const size=btn('Zoom in').getBoundingClientRect();
      const bar=document.querySelector('.st-key-chart_map .modebar').getBoundingClientRect(); const plot=gd.getBoundingClientRect();
      btn('Zoom in').click(); await __sleep(400); const zin=sc(); btn('Zoom out').click(); await __sleep(400); const zout=sc();
      btn('Zoom in').click(); await __sleep(300); btn('Reset').click(); await __sleep(400); const reset=sc();
      const names=[...document.querySelectorAll('.st-key-chart_map .modebar-btn')].map(b=>b.getAttribute('data-title'));
      return {s0, afterWheel, zin, zout, reset, button_px:[Math.round(size.width), Math.round(size.height)], visible:bar.width>0 && getComputedStyle(document.querySelector('.st-key-chart_map .modebar')).opacity==='1', left_of_plot:Math.round(bar.left-plot.left), names};
    })()""")
    await page.shot_el("14_map_with_buttons", width, ".st-key-chart_map")
    await page.shot_el("15_scatter", width, ".st-key-chart_pay_rent")
    await page.shot("08_results_ranking_full", width, full=True)
    res["show_top_controls"] = await page.js("[...document.querySelectorAll('[data-testid=stRadio]')].filter(e=>e.innerText.includes('Show top')).length")
    if res["show_top_controls"] != 1:
        bad.append(f"{width}px there are {res['show_top_controls']} 'Show top' controls")
    res["scatter_by_top"] = {}
    for n_top in (25, 50, 10):
        await page.js("[...document.querySelectorAll('.st-key-filters [data-testid=stRadio] label')].find(l=>l.innerText.trim()==='%d').click()" % n_top)
        await page.js("__wait(()=>[...document.querySelectorAll('h3')].some(h=>h.innerText.includes('top %d counties')))" % n_top)
        await asyncio.sleep(2.0)
        got = await page.js("(async()=>{document.querySelector('.st-key-chart_pay_rent').scrollIntoView(); await __sleep(700); const o=__overlaps('.st-key-chart_pay_rent text'); o.numbers=[...document.querySelectorAll('.st-key-chart_pay_rent .scatterlayer text')].filter(e=>/^\\d+$/.test(e.textContent.trim())).length; return o;})()")
        res["scatter_by_top"][n_top] = got
        if got["n"] or got["numbers"] > 10 or got["numbers"] < 1:
            bad.append(f"{width}px pay against rent, top {n_top}: {got['n']} overlaps, {got['numbers']} numbers {got['overlaps'][:4]}")
        if n_top == 50:
            await page.shot_el("16_scatter_top50", width, ".st-key-chart_pay_rent")
    # open the weights panel, the compare tab and the how-this-works tab
    await page.js("[...document.querySelectorAll('[data-testid=stExpander] summary')][0].click()")
    await asyncio.sleep(0.8)
    await page.shot("09_results_panel_open_full", width, full=True)
    await page.js("[...document.querySelectorAll('[data-testid=stExpander] summary')][0].click()")
    await asyncio.sleep(0.4)
    await page.js("[...document.querySelectorAll('[role=tab]')].find(t=>t.innerText==='Compare two counties').click()")
    await asyncio.sleep(3.0)
    res["compare_overflow"] = await page.js("__pageOverflow()")
    res["compare_overlaps"] = await page.js("__overlaps('.st-key-chart_scores text, .st-key-chart_rent text')")
    if res["compare_overlaps"]["n"]:
        bad.append(f"{width}px compare-tab chart text overlaps: {res['compare_overlaps']['overlaps'][:4]}")
    res["score_axis_ticks"] = await page.js("[...document.querySelectorAll('.st-key-chart_scores .xtick text')].map(e=>e.textContent.trim())")
    if "100" not in res["score_axis_ticks"]:
        bad.append(f"{width}px the score chart's axis does not show 100: {res['score_axis_ticks']}")
    await page.shot("10_compare_full", width, full=True)
    await page.js("[...document.querySelectorAll('[role=tab]')].find(t=>t.innerText==='How this works').click()")
    await asyncio.sleep(2.0)
    res["how_overflow"] = await page.js("__pageOverflow()")
    await page.shot("11_how_this_works_full", width, full=True)
    await page.js("[...document.querySelectorAll('[role=tab]')].find(t=>t.innerText==='Your ranking').click()")
    await asyncio.sleep(3.0)
    # the map time: from the last answer click to the county shapes drawn (four warm runs)
    if width == 1440:
        times = []
        for _ in range(5):
            await page.js("__btn(t=>t==='Start over')?.click()")
            await page.click("t=>t==='Begin'")
            await page.click("t=>t==='Home doesn\\'t matter to me'")
            await page.click("t=>t==='No preference'")
            t0 = None
            for _ in range(30):
                await asyncio.sleep(0.3)
                if await page.js("!!__btn(t=>t==='Start over')"):
                    break
                t0 = await page.js("(()=>{const c=document.querySelector('.st-key-answer_cards button'); if(!c) return null; window.__t0=performance.now(); c.click(); return window.__t0;})()") or t0
            ok = await page.js("(async()=>{const v=await __wait(()=>__paths()>=3000, 90000); return !!v;})()")
            ms = await page.js("Math.round(performance.now()-window.__t0)")
            times.append(ms if ok else None)
            await asyncio.sleep(1.0)
        res["map_ms"] = times
    # skip: the neutral coat of arms
    await page.js("__btn(t=>t==='Start over')?.click()")
    await page.click("t=>t.startsWith('Skip the questions')")
    await page.js("__wait(()=>document.querySelector('.gor-arms .plaque .name'))")
    await asyncio.sleep(1.5)
    res["skip_plaque"] = await page.js("document.querySelector('.gor-arms .plaque .name').innerText")
    await page.shot("17_skip_results", width)
    await tab.close()
    return res


async def main():
    bad = []
    async with Browser(headless=True) as browser:
        for w in WIDTHS:
            say(f"running at {w} px wide ...")
            J["widths"][w] = await run_width(browser, w, bad)
    say("# layout_check.py results\n")
    say("## Answer cards at every width (a real Chrome, 900 px high)\n")
    say("A card passes when none of its text is cut off (no overflow, no ellipsis, every text box inside the card), the cards of one row have the same height, and the page has no sideways scroll.\n")
    say("| Width (px) | Questions measured | Cards that failed | Tallest card (px) | Sideways scroll on welcome / results / compare / how |")
    say("|---|---|---|---|---|")
    for w, r in J["widths"].items():
        qs = r["questions"]
        say(f"| {w} | {len(qs)} | {sum(1 for q in qs if not q['ok'])} | {max(q['tallest'] for q in qs)} | {r['welcome_overflow']} / {r['results_overflow']} / {r['compare_overflow']} / {r['how_overflow']} |")
    say()
    say("Question types measured at each width: home, distance, place size, place size matters, and every trade-off question of the run.\n")
    say(f"**Cards cut off or uneven: {len(bad)}.**" + ("" if not bad else " " + "; ".join(bad)))
    say()
    r = J["widths"][1440]
    mc = J["widths"][1440]["map_controls"]
    say("## The map's buttons (1,440 px wide)\n")
    say(f"Scale before {mc['s0']:.0f}; after a scroll wheel turn {mc['afterWheel']:.0f} (unchanged: {mc['s0'] == mc['afterWheel']}); zoom in {mc['zin']:.0f}; zoom out {mc['zout']:.0f}; reset {mc['reset']:.0f}. "
        f"Buttons: {mc['names']}, each {mc['button_px'][0]} x {mc['button_px'][1]} pixels, always visible: {mc['visible']}.\n")
    say("## No text overlaps another element; the map's frame (results screen)\n")
    say("| Width (px) | Text boxes examined | Overlaps on the page | Overlaps among the map's text | Overlaps among the scatter's labels and key | Buttons inside the frame, in the corner | Title fully visible, above the frame | Gap between the #1 card and the map title (px) |")
    say("|---|---|---|---|---|---|---|---|")
    for w_, r_ in J["widths"].items():
        mf_ = r_["map_frame"]
        say(f"| {w_} | {r_['overlap_page']['texts']} | {r_['overlap_page']['n']} | {r_['map_texts']['n']} | {r_['scatter_labels']['n']} | {mf_['buttons_inside'] and mf_['buttons_corner']} | {mf_['title_visible'] and mf_['title_above_frame']} | {mf_['gap_card_to_title']} |")
    say()
    say("## Handoff 09 checks\n")
    say("| Width (px) | Typing AR / Arkansas finds Arkansas (AR) | Home button disabled look | Show top controls | Rank numbers and overlaps at top 10, 25, 50 | Compare chart text overlaps | Plaque after Skip |")
    say("|---|---|---|---|---|---|---|")
    for w_, r_ in J["widths"].items():
        sc_ = ", ".join(f"{n_}: {v['numbers']} numbers, {v['n']} overlaps" for n_, v in sorted(r_["scatter_by_top"].items()))
        say(f"| {w_} | {all('Arkansas (AR)' in v for v in r_['state_search'].values())} | {r_['home_button_before']['border']}, {r_['home_button_before']['cursor']} | "
            f"{r_['show_top_controls']} | {sc_} | {r_['compare_overlaps']['n']} | {r_['skip_plaque']} |")
    say()
    say("## Fonts (loaded by the browser from Google Fonts)\n")
    say(f"Cinzel {r['fonts']['cinzel']}, Cinzel Decorative {r['fonts']['decorative']}, EB Garamond {r['fonts']['garamond']}.\n")
    say("## Map speed (1,440 px wide)\n")
    ms = [m for m in r["map_ms"] if m]
    say(f"Time from clicking the last answer to the county shapes drawn on the map, five runs in a row: {r['map_ms']} ms; median {statistics.median(ms)} ms (the first run is cold).\n")
    J["map_median_warm_ms"] = statistics.median(ms[1:]) if len(ms) > 1 else None
    say("## The mute button is on screen the whole time (every width)\n")
    say("| Width (px) | Welcome screen | Results screen (scrolled down to the map) |")
    say("|---|---|---|")
    for w_, rr in J["widths"].items():
        say(f"| {w_} | {rr['mute_box_welcome']['box']}, {rr['mute_box_welcome']['position']}, on top: {rr['mute_box_welcome']['on_top']} | {rr['mute_box_results']['box']}, {rr['mute_box_results']['position']}, on top: {rr['mute_box_results']['on_top']} |")
    say("\n| Width (px) | Music button meets the scrolling page (top, 35%, 70%, bottom) | Space between the button and the page (px) |")
    say("|---|---|---|")
    for w_, rr in J["widths"].items():
        say(f"| {w_} | {[p_['meets'] for p_ in rr['mute_clear']['positions']]} | {rr['mute_clear']['positions'][0]['gap']} |")
    say("\nThe box is [x, y, width, height] in pixels. The button is `position: fixed` in the app's own page, so it stays in the top right corner while the page scrolls.\n")
    say("## Music (1,440 px wide)\n")
    say(f"- Before Begin: audio element present = {r['audio_before_begin']}; button reads '{r['mute_label_before']}'.")
    say(f"- After a real click on Begin: {r['audio_after_begin']}.")
    say(f"- After pressing the mute button: {r['muted']}.")
    say(f"- Two questions later (the page has rerun): {r['still_muted_after_questions']}.")
    say(f"- After pressing it again: {r['unmuted']}.")
    J["bad"] = bad
    (C / "output" / "layout_check.md").write_text("\n".join(lines) + "\n", encoding="utf-8")
    (C / "output" / "layout_check.json").write_text(json.dumps(J, indent=1, default=str), encoding="utf-8")
    print("pictures:", sorted(p.name for p in SHOTS.glob("*.png"))[:4], "...", len(list(SHOTS.glob('*.png'))), "files")
    return 1 if bad else 0


if __name__ == "__main__":
    sys.exit(asyncio.run(main()))
