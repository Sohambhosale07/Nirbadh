// Local browser regression pass. Use the same Playwright setup as check_ui.cjs.
const { chromium } = require("playwright-core");
const assert = require("node:assert/strict");
const port = Number(process.argv[2] || 8000);
assert(Number.isInteger(port) && port > 0 && port < 65536);
const base = "http://127.0.0.1:" + port;

async function exercise(browser, width, height) {
  const phone = width < 700;
  const page = await browser.newPage({ viewport: {width,height}, isMobile:phone, hasTouch:phone });
  const errors = [];
  page.setDefaultTimeout(18000);
  page.on("pageerror", e => errors.push(e.message));
  page.on("response", r => { if (!r.ok() && r.status() !== 304) errors.push(r.url()); });
  await require("./browser_fixture.cjs").connect(page, base);
  const el = sel => page.locator(sel);
  const placeTrigger = field => el(field === "origin" ? "#from-place-trigger" : "#to-place-trigger");
  const selectPlace = async (field, query) => {
    const id = field === "origin" ? "from-place" : "to-place";
    await el(`#${id}-trigger`).click();
    await el(`#${id}-search`).fill(query);
    await el(`#${id}-listbox [role='option']`).first().click();
  };
  const button = name => page.getByRole("button",{name,exact:true});
  const click = name => button(name).click();
  const shot = async name => {
    if (process.env.NIRBADH_SCREENSHOTS) await page.screenshot({
      path:process.env.NIRBADH_SCREENSHOTS + "/" + name + "-" + width + ".png"
    });
  };
  const ready = async () => {
    await el('.explorer[aria-busy="false"] .trip-profile').waitFor();
    assert.equal(await el(".trip-profile").count(),1);
  };
  const run = async () => {
    const response = page.waitForResponse(r => r.url()===base+"/compare");
    await click("Run analysis");
    const result = await (await response).json();
    await el('.decision[aria-busy="false"] .journey-impact').waitFor();
    return result;
  };
  const checkLayout = async () => {
    const overflows = await page.evaluate(()=>Array.from(document.querySelectorAll(
      "html,.side-scroll,.mobility-panel,.planning-key,.trip-profile,.status-banner,.slot-group,.access-counts"
    )).filter(n=>n.clientWidth && n.scrollWidth>n.clientWidth+1).map(n=>n.className||n.tagName));
    assert.deepEqual(overflows,[]);
  };
  const counts = async (n,totals) => {
    await el(".access-summary").filter({hasText:new RegExp("· "+n+" within")}).waitFor();
    await page.waitForFunction(n=>document.querySelectorAll(".within-limit").length===n,n);
    assert.equal(await el("#place-list > .place-option").count(),n);
    if (totals) assert.deepEqual(await el(".access-counts strong").allTextContents(),totals);
    await checkLayout();
  };
  const fitAndCheckPins = async n => {
    await click("Show places on map");
    await el(".leaflet-container").scrollIntoViewIfNeeded();
    await page.waitForFunction(expected => {
      const pins = [...document.querySelectorAll(".within-limit")];
      const frame = document.querySelector(".leaflet-container").getBoundingClientRect();
      return pins.length === expected && pins.every(pin => {
        const r = pin.getBoundingClientRect();
        return r.left >= frame.left && r.top >= frame.top && r.right <= frame.right &&
          r.bottom <= frame.bottom && pin.contains(document.elementFromPoint(r.x + r.width/2, r.y + r.height/2));
      });
    }, n);
  };
  try {
    await page.goto(base);
    await el('.decision[aria-busy="false"] .journey-impact').waitFor();
    await click("Trip Explorer");
    await ready();
    await click("Dadar West → Baradevi");
    await ready();
    assert.match(await el(".primary-service").innerText(),/BEST C-40/);
    assert.deepEqual(await el(".backup-option strong").allTextContents(),
      ["BEST 212 · 33.9 min","Walk only · 49.7 min"]);
    await el(".backup-panel").scrollIntoViewIfNeeded();
    await shot("backups");
    await el(".backup-option button").first().click();
    await el(".backup-key").waitFor();
    assert.match(await el(".quick-trip strong").innerText(),/33.9/);
    assert.match(await el(".itinerary").innerText(),/BEST 212/);
    await checkLayout();
    await shot("preview");
    await click("Close backup preview");
    assert.match(await el(".quick-trip strong").innerText(),/31.4/);
    await el(".backup-option button").last().click();
    await el(".time.disrupted").click();
    assert.equal(await el(".backup-key").count(),0);
    assert.deepEqual(await el(".backup-option strong").allTextContents(),["Walk only · 49.7 min"]);
    await el(".mobility-toggle").press("Enter");
    await counts(11,["2","5","4"]);
    await fitAndCheckPins(11);
    if (phone) {
      const school = el('.within-limit[title*="Elphinstone Road Municipal School"]');
      const box = await school.boundingBox();
      await page.touchscreen.tap(box.x + box.width/2, box.y + box.height/2);
      await ready();
      assert.match(await placeTrigger("origin").innerText(), /Dadar West/i);
      assert.match(await placeTrigger("facility").innerText(), /Elphinstone/i);
      await click("Dadar West → Baradevi");
      await ready();
      await el(".time.disrupted").click();
    }
    await click("15 min");
    await counts(5,["1","3","1"]);
    await click("Show places on map");
    await page.waitForFunction(()=> {
      const frame = document.querySelector(".leaflet-container").getBoundingClientRect();
      const rings = document.querySelectorAll(".within-limit");
      return rings.length === 5 && [...rings].every(r=>{
        const box = r.getBoundingClientRect();
        return box.x >= frame.left && box.y >= frame.top && box.right <= frame.right && box.bottom <= frame.bottom;
      });
    });
    await shot("rings");
    await el(".mobility-toggle").scrollIntoViewIfNeeded();
    await shot("places");
    await click("45 min");
    await counts(18,["5","8","5"]);
    await fitAndCheckPins(18);
    await el("#place-list summary").filter({hasText:"Unavailable"}).click();
    await el(".place-option").filter({hasText:"Tata Memorial"}).click();
    await ready();
    assert.match(await placeTrigger("facility").innerText(), /Tata Memorial/i);
    assert.match(await el(".time.disrupted").innerText(),/No path/);
    await el(".time.baseline").click();
    await counts(19);
    await fitAndCheckPins(19);
    await click("Scenario");
    await click("Slower · 50 m/min");
    await click("Undo");
    assert.equal(await button("Standard · 80 m/min").getAttribute("aria-pressed"),"true");
    await click("Slower · 50 m/min");
    assert.equal((await run()).pace,50);
    await click("Trip Explorer");
    await ready();
    await click("30 min");
    await counts(7);
    await selectPlace("facility", "Municipal TB Hospital");
    await ready();
    assert.match(await el(".route-switch").innerText(),/Before · BEST 212/);
    assert.match(await el(".route-switch").innerText(),/During · BEST/);
    await counts(7);
    await checkLayout();
    await el(".mobility-toggle").click();
    await el(".backup-panel").scrollIntoViewIfNeeded();
    await shot("transfer");
    for (const name of ["BEST C-40","BEST 67"]) {
      assert.equal(await page.getByText("Without "+name,{exact:true}).count(),1);
    }
    await el(".mobility-toggle").click();
    await click("Scenario");
    await page.getByLabel("Avoid mapped stairs").check();
    await click("1 reopening");
    const slow = await run();
    assert.equal(slow.mode,"avoid_steps");
    assert.equal(slow.pace,50);
    await el(".impact-note button").filter({hasText:"Largest detour"}).click();
    await ready();
    assert.match(await el(".trip-profile").innerText(),/50 m\/min.*Avoiding mapped stairs/);
    assert.match(await el(".trip-profile").innerText(),/min extra/);
    assert.deepEqual(await el(".explorer tbody td:last-child").allTextContents(),["0","0","0"]);
    await click("Switch to dark mode");
    await el(".trip-profile").scrollIntoViewIfNeeded();
    await checkLayout();
    await shot("slower");
    await click("Scenario");
    await el("#case-select").click();
    await el(".scenario-index button").filter({hasText:"Tilak Bridge damage"}).click();
    await click("Run analysis");
    await el(".study-trip").click();
    await el(".explorer .journey-impact").waitFor();
    assert.equal(await el(".mobility-panel,.within-limit,.pace,.backup-key").count(),0);
    await click("Scenario");
    await click("Reset");
    await el('.decision[aria-busy="false"] .journey-impact').waitFor();
    assert.equal(await button("Standard · 80 m/min").getAttribute("aria-pressed"),"true");
    assert.equal(await page.getByLabel("Avoid mapped stairs").isChecked(),false);
    await click("Trip Explorer");
    await ready();
    assert.equal(await el(".mobility-toggle").getAttribute("aria-expanded"),"false");
    assert.deepEqual(errors,[]);
    console.log("PASS",width,height,"pace, stairs, time limits, rings, backup preview, drills and reset");
  } catch(err) {
    console.error(width,errors);
    await shot("mobility-failure");
    throw err;
  } finally {await page.close();}
}

(async()=>{
  const browser = await chromium.launch({channel:process.env.NIRBADH_BROWSER || "chrome",headless:true});
  try {
    for (const [w,h] of [[1280,720],[390,844],[320,650],[1440,900]]) await exercise(browser,w,h);
  } finally {require("./browser_fixture.cjs").disconnect(); await browser.close();}
})().catch(err=>{console.error(err);process.exitCode=1;});
