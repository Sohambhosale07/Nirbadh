// Optional regression suite for a locally served production build. No external map tiles.
const { chromium } = require("playwright-core");
const assert = require("node:assert/strict");
const port = Number(process.argv[2] || 8000);
assert(Number.isInteger(port) && port > 0 && port < 65536);
const origin = "http://127.0.0.1:" + port;

async function exercise(browser, width, height) {
  const page = await browser.newPage({ viewport: {width, height} });
  const errors = [];
  const button = name => page.getByRole("button", {name, exact: true});
  const get = sel => page.locator(sel);
  const placeTrigger = field => get(field === "origin" ? "#from-place-trigger" : "#to-place-trigger");
  const selectPlace = async (field, query) => {
    const id = field === "origin" ? "from-place" : "to-place";
    await get(`#${id}-trigger`).click();
    await get(`#${id}-search`).fill(query);
    await get(`#${id}-listbox [role='option']`).first().click();
  };
  const picture = async name => {
    if (process.env.NIRBADH_SCREENSHOTS)
      await page.screenshot({path: process.env.NIRBADH_SCREENSHOTS + "/" + name + "-" + width + ".png",fullPage:true});
  };
  page.on("pageerror", error => errors.push(error.message));
  page.on("response", res => {
    if (!res.ok() && res.status() !== 304) errors.push([res.status(),res.url()]);
  });
  await page.route("**/*", route => new URL(route.request().url()).origin === origin
    ? route.continue() : route.abort());
  page.setDefaultTimeout(18000);
  const press = async name => button(name).click();
  const choose = async title => {
    await get("#case-select").click();
    await get(".scenario-index button").filter({hasText:title}).click();
    await get(".scenario-index").waitFor({state:"hidden"});
  };
  const update = async name => {
    const next = page.waitForResponse(r => r.url() === origin + "/compare");
    await press(name);
    const result = await (await next).json();
    await get('.decision[aria-busy="false"] .journey-impact').waitFor();
    assert.equal(await get(".events .event").count(),result.active_failure_ids.length);
    return result;
  };
  const noOverflow = async () => {
    const clipped = await page.evaluate(() =>
      Array.from(document.querySelectorAll("html, .side-scroll, .planning-key, .map-menu, .prevention, .journey-impact, .side-switch"))
      .filter(el => el.clientWidth && el.scrollWidth > el.clientWidth + 1).map(el => el.className || el.tagName));
    assert.deepEqual(clipped,[]);
  };
  try {
    await page.goto(origin);
    await get('.decision[aria-busy="false"] .journey-impact').waitFor();
    await get(".quick-trip strong").filter({hasText:/min/}).waitFor();
    await noOverflow();
    await picture("initial");
    await press("1 reopening");
    const full = await update("Run analysis");
    assert.deepEqual(full.roles.recommended,[["ACT_SEWREE_ACCESS"]]);
    assert.equal(full.trip_impact.lost,26);
    assert.match(await get(".decision .impact-note").innerText(),/18 of 18/);
    await get(".decision .text-button").filter({hasText:"Most walking time"}).click();
    await get(".explorer .journey-impact").waitFor();
    assert.match(await get(".trip-states").innerText(),/No path/);
    assert.match(await get(".time.recovered").innerText(),/min/);
    await press("Map layers");
    await page.getByLabel("Show mapped lighting").check();
    await page.getByLabel("Show mapped stairs").check();
    await noOverflow();
    await picture("layers");
    await page.keyboard.press("Escape");
    await get(".planning-counts").waitFor();
    assert.match(await get(".planning-counts").innerText(),/Tagged lit/);
    assert.match(await get(".planning-counts").innerText(),/Lighting unknown/);
    await noOverflow();
    await picture("evidence");
    await press("Map legend");
    assert.match(await get(".map-legend").innerText(), /Mapped stairs/);
    await press("Close map key");
    await press("Enlarge map");
    await press("Map layers");
    for (const control of ["3D buildings","Walking network","Bus routes and stops","All locations and facilities"]) {
      const input = page.getByLabel(control,{exact:true});
      const checked = await input.isChecked();
      await input.setChecked(!checked);
      await input.setChecked(checked);
    }
    await press("Close layers");
    await press("Exit large map");
    await press("Fit study area");
    await press("Enlarge map");
    await press("Inspect pinned trip");
    await button("Enlarge map").waitFor();
    await press("Scenario");
    await press("Light");
    await press("Undo");
    assert.equal(await button("High").getAttribute("aria-pressed"),"true");
    await button("Light").press("Enter");
    const light = await update("Run analysis");
    assert.equal(light.active_failure_ids.length,2);
    assert.equal(light.trip_impact.lost,0);
    await press("Moderate");
    await page.getByLabel("Avoid mapped stairs").check();
    const mid = await update("Update");
    assert.equal(mid.mode,"avoid_steps");
    assert.equal(mid.trip_impact.lost,8);
    await get(".decision .text-button").filter({hasText:"Largest detour"}).click();
    await get(".explorer .journey-impact").waitFor();
    assert.match(await placeTrigger("origin").innerText(), /Parel/i);
    assert.match(await placeTrigger("facility").innerText(), /Elphinstone/i);
    assert.deepEqual(await get(".explorer tbody td:last-child").allTextContents(),["0","0","0"]);
    await press("Scenario");
    for (const title of ["Tilak Bridge damage","Sewree Naka waterlogging","Crash near Tata Memorial"]) {
      await choose(title);
      assert.equal(await get(".severity").count(),0);
      assert.equal(await get(".controls .avoid").count(),0);
      await press("Run analysis");
      await get(".study-trip").waitFor();
      assert.match(await get(".simulation").textContent(),/replay/i);
      assert.equal(await get(".events .event").count(),1);
      await get(".study-trip").click();
      await get(".explorer .journey-impact").waitFor();
      assert.match(await get(".explorer .journey-impact").innerText(),/standard routing/);
      if(title !== "Tilak Bridge damage") assert.match(await get(".time.disrupted").innerText(),/No path/);
      assert.match(await get(".time.recovered").innerText(),/min/);
      await press("Scenario");
    }
    await choose("Bus service suspension");
    assert.equal(await page.getByLabel("Avoid mapped stairs").isChecked(),false);
    assert.equal(await get(".severity").count(),0);
    const bus = await update("Run analysis");
    assert.equal(bus.trip_impact.delayed,4);
    assert.equal(bus.level,"default");
    assert.match(await get(".bus-effect").innerText(), /4 of 152 trips slowed/);
    assert.match(await get(".plan-list").innerText(), /0 trips still delayed/);
    assert.match(await get(".plan-list").innerText(), /4 trips still delayed/);
    await picture("transit");
    await get(".decision .text-button").filter({hasText:"Largest delay"}).click();
    await get(".explorer .journey-impact").waitFor();
    assert.match(await get(".time.disrupted").innerText(),/34.9/);
    await press("Scenario");
    await press("Compare all plans");
    await get(".scores .text-button[title='ACT_BEST_212_DIR1']").click();
    await press("Trip Explorer");
    await get(".explorer .journey-impact").waitFor();
    assert.match(await get(".time.recovered").innerText(),/29.8/);
    await press("Strengthen");
    await noOverflow();
    const assets = get(".prevention li button");
    assert.equal(await assets.count(),7);
    for (let index = 0; index < 7; index++) {
      await assets.nth(index).click();
      await get(".planning-target").waitFor();
      assert((await get(".planning-target").innerText()).includes(await assets.nth(index).locator("strong").innerText()));
      await noOverflow();
      if (index === 5) await picture("ranking");
    }
    await press("Clear infrastructure highlight");
    await press("Scenario");
    await choose("Street and access closures");
    await press("2 reopenings");
    const street = await update("Run analysis");
    assert.equal(street.active_failure_ids.length,3);
    assert.equal(street.slots,2);
    await get(".impact-toggle").click();
    await press("Detailed comparison");
    await get("dialog[open]").getByText("Individual trips delayed").waitFor();
    await press("Infrastructure criticality (7)");
    await get("[aria-label='Infrastructure criticality'] tbody").waitFor();
    await press("Data gaps, scope & attribution");
    assert.doesNotMatch(await get(".drawer-panel").innerText(),/pending|carriageway/i);
    for (const selector of [".drawer-panel", ".detail-dialog"]) {
      assert(await get(selector).evaluate(el => el.scrollWidth <= el.clientWidth + 1), selector);
    }
    await page.keyboard.press("Escape");
    await press("Switch to dark mode");
    await picture("dark");
    await update("Reset");
    assert.equal(await get(".planning-key").count(),0);
    assert.equal(await button("0 reopenings").getAttribute("aria-pressed"),"true");
    assert.equal(await get(".state-tab.baseline").getAttribute("aria-pressed"),"true");
    await choose("Bus service suspension");
    await press("Slower · 50 m/min");
    await page.getByLabel("Avoid mapped stairs").check();
    await update("Run analysis");
    const note = get("#demo-note");
    assert(await note.isVisible());
    assert.equal(await button("Try the one-slot demo").getAttribute("aria-describedby"),"demo-note");
    assert.match(await note.innerText(),/Street \+ bus.*High.*Sewree.*Wadia.*80 m\/min.*stairs allowed/);
    const demo = await update("Try the one-slot demo");
    assert.deepEqual([demo.case_id,demo.level,demo.pace,demo.mode,demo.slots],["BOTH","default",80,"standard",1]);
    await press("Trip Explorer");
    await get(".explorer .journey-impact").waitFor();
    assert.match(await placeTrigger("origin").innerText(), /Sewree/i);
    assert.match(await placeTrigger("facility").innerText(), /Wadia/i);
    await selectPlace("origin", "Dadar East");
    await selectPlace("facility", "Tata Memorial");
    await get(".alternative").waitFor();
    await get(".alternative button").click();
    await get(".time.disrupted").filter({hasText:/min/}).waitFor();
    await press("Guide");
    await press("Skip guide");
    await press("Help");
    await press("Close");
    if (width === 1280) {
      await press("Fit study area");
      for (const [field,id,nameRe,key] of [
        ["origin","O_DADAR_W",/Dadar West/i,"Enter"], ["origin","O_DADAR_E",/Dadar East/i,"Space"],
        ["facility","F_H_TATA",/Tata Memorial/i,"Space"], ["facility","F_S_BARADEVI",/Baradevi/i,"Enter"],
      ]) {
        const pin = get(`.point.${field}[data-pin-id="${id}"]`);
        const trigger = placeTrigger(field);
        assert.doesNotMatch(await trigger.innerText(),nameRe);
        await pin.focus();
        await page.keyboard.press(key);
        await get('.explorer[aria-busy="false"] .trip-profile').waitFor();
        assert.match(await trigger.innerText(),nameRe);
        assert(await pin.evaluate(el => el.classList.contains("pinned") && el === document.activeElement));
      }
    }
    await noOverflow();
    assert.deepEqual(errors,[]);
    console.log("PASS", width, height, "scenarios, trips, recovery, map layers, ranks, details, reset and demo");
  } catch (err) {
    console.error(width,errors);
    await picture("failure");
    throw err;
  } finally {
    await page.close();
  }
}

(async () => {
  const browser = await chromium.launch({channel:process.env.NIRBADH_BROWSER || "chrome", headless:true});
  try {
    for (const [w,h] of [[1280,720],[1440,900],[390,844],[320,650]]) await exercise(browser,w,h);
  } finally {
    await browser.close();
  }
})().catch(err=>{console.error(err);process.exitCode=1;});
