// Exercise the production bundle through FastAPI. No real GPS, traffic, calls or messages.
const assert = require("node:assert/strict");
const {chromium} = require("playwright-core");
const fs = require("node:fs");
const path = require("node:path");
const {execFileSync} = require("node:child_process");
const fixture = require("./browser_fixture.cjs");
const base="http://127.0.0.1:"+Number(process.argv[2]||8000);
const output=fs.mkdtempSync(path.join(require("node:os").tmpdir(),"nirbadh-qa-"));
const files=[];
async function inspectHand(browser) {
  const page=await browser.newPage({viewport:{width:1280,height:720}});
  page.setDefaultTimeout(15000);
  const errors=[];
  page.on("pageerror",e=>errors.push(e.message));
  const press=name=>page.getByRole("button",{name,exact:true}).click();
  const ready=()=>page.locator('.decision[aria-busy="false"]').waitFor();
  try {
    await fixture.connect(page,base);
    await page.goto(base);
    await ready();
    await press("Simulation data and sources");
    assert.match(await page.locator(".source-dialog").innerText(),/No retrieval date supplied/);
    await page.keyboard.press("Escape");
    await press("1 reopening");
    await press("Run analysis");
    await ready();
    await press("Compare all plans");
    assert.match(await page.locator(".scores").innerText(),/5 \+ 2 \+ 0 ÷ 60 = 7 pts/);
    await page.keyboard.press("Escape");
    const event=page.waitForEvent("download");
    await press("Export JSON");
    const file=path.join(output,"hand.json");
    await (await event).saveAs(file);
    files.push(file);
    await press("Trip Explorer");
    await page.locator(".explorer .time.baseline").filter({hasText:/min/}).waitFor();
    await press("Scenario");
    await press("Reset");
    await ready();
    assert.deepEqual(errors,[]);
    console.log("PASS hand fixture without source date, one-slot plan, score, trip and reset");
  } finally {
    await page.close();
  }
}
async function inspect(browser,width,height) {
  const phone=width<736;
  const page=await browser.newPage({viewport:{width,height},isMobile:phone,hasTouch:phone,
    reducedMotion:"reduce",permissions:[]});
  page.setDefaultTimeout(18000);
  const errors=[];
  page.on("pageerror",e=>errors.push(e.message));
  await fixture.connect(page,base);
  const el=sel=>page.locator(sel);
  const button=name=>page.getByRole("button",{name,exact:true});
  const press=name=>button(name).click();
  const capture=async name=>{
    if(process.env.NIRBADH_SCREENSHOTS) await page.screenshot({path:path.join(process.env.NIRBADH_SCREENSHOTS,name+"-"+width+".png")});
  };
  const layout=async()=>{
    const bad=await page.evaluate(()=>Array.from(document.querySelectorAll(
      "html,.side-scroll,.results-bar,.mobile-jump-nav,.analysis-dialog[open],.score-explainer,.source-dialog[open],.run-card,.finder,.trip-states"
    )).filter(n=>n.clientWidth && n.scrollWidth>n.clientWidth+1).map(n=>n.className||n.tagName));
    assert.deepEqual(bad,[]);
  };
  const ready=()=>el('.decision[aria-busy="false"] .journey-impact').waitFor();
  const run=async()=>{
    await press("Run analysis");
    await ready();
  };
  const choose=async text=>{
    await el("#case-select").click();
    await el(".scenario-index button").filter({hasText:text}).first().click();
  };
  const save=async name=>{
    const event=page.waitForEvent("download");
    await press(name);
    const file=path.join(output, String(files.length)+".json");
    await (await event).saveAs(file);
    files.push(file);
    const raw=fs.readFileSync(file,"utf8");
    assert(!raw.includes("pin:"));
    return JSON.parse(raw);
  };
  try{
    // Fault injection is scoped to one request. The retry must call the real server.
    if(!phone) await page.route("**/conditions?*",r=>{
      const now=Date.now()/1000;
      return r.fulfill({json:{feed:"connected",source:"Offline fixture",
        beds:{a:{value:2,observed_at:now-910},b:{value:1,observed_at:now-10}},
        speeds:{c:{value:50,observed_at:now-305}}}});
    },{times:1});
    await page.route("**/study?*",r=>r.fulfill({status:503,json:{error:"Offline test"}}),{times:1});
    await page.goto(base);
    await page.getByRole("alert").filter({hasText:"Offline test"}).waitFor();
    await page.route("**/study?*",r=>r.fulfill({status:200,json:{unexpected:true}}),{times:1});
    await press("Retry");
    await page.getByRole("alert").filter({hasText:"Incomplete or mismatched response"}).waitFor();
    await press("Retry");
    await ready();
    await layout();
    await press("Simulation data and sources");
    await el(".source-dialog[open]").waitFor();
    assert.match(await el(".source-dialog").innerText(),/19\/19.*two-way/);
    if(!phone) await el(".source-dialog").filter({hasText:"0 fresh road reports · 1 fresh bed reports"}).waitFor();
    await layout();
    await page.keyboard.press("Escape");
    await press("1 reopening");
    await run();
    await el(".loss-button").filter({hasText:"8/152 lost"}).waitFor();
    assert.match(await el(".loss-button").innerText(),/14 delayed/);
    await layout();
    await capture("plan");
    await el(".loss-button").press("Enter");
    const dialog=page.getByRole("dialog",{name:"Facility impact"});
    await dialog.waitFor();
    assert.match(await dialog.ariaSnapshot(),/21\/24 service pairs.*3 excluded/);
    assert.equal(await el(".pair-result").count(),22);
    await el(".matched-note summary").press("Enter");
    assert.equal(await el(".matched-note li").count(),3);
    await el(".matched-note summary").press("Enter");
    await el(".gap-callout").click();
    assert.equal(await el(".pair-result").count(),8);
    await layout();
    await capture("facility-impact");
    await press("Delayed · 14");
    await el(".empty-results").filter({hasText:"No changes"}).waitFor();
    await press("Clear filters");
    await dialog.getByRole("button",{name:"During disruption",exact:true}).click();
    await press("Lost · 26");
    assert.equal(await el(".pair-result").count(),26);
    await dialog.getByRole("button",{name:"After plan",exact:true}).click();
    await el(".pair-result").first().press("Enter");
    await el('.explorer[aria-busy="false"] .time.recovered').filter({hasText:"No path"}).waitFor();
    assert.match(await el("#to-place-trigger").innerText(),/Tata Memorial/);
    await el("#from-place-trigger").press("Enter");
    await el("#from-place-search").fill("Sewree Naka");
    await page.keyboard.press("ArrowDown");
    await page.keyboard.press("Enter");
    await el('.explorer[aria-busy="false"]').waitFor();
    assert.match(await el("#from-place-trigger").innerText(),/Sewree/);
    await press("Scenario");
    await press("Compare all plans");
    assert.match(await el(".scores").innerText(),/Below 60%/);
    await el('.scores button[title="ACT_TATA_HOSP_APPROACH"]').click();
    assert.match(await el(".eligibility-note").innerText(),/Restricted/);
    await press("Compare runs");
    await press("Pin this result");
    await press("2 reopenings");
    await press("Slower · 50 m/min");
    await page.getByLabel("Avoid mapped stairs").check();
    await run();
    await press("Compare with pin");
    assert.equal(await el(".run-card").count(),2);
    await layout();
    await capture("sensitivity");
    await page.keyboard.press("Escape");
    if(!phone){
      const bundle=await save("Export JSON");
      assert.equal(bundle.current.request.pace,50);
      assert.equal(bundle.reference.selected_set_id,"ACT_TATA_HOSP_APPROACH");
      assert.deepEqual(bundle,await save("Export JSON"));
    }
    await page.route("**/compare",r=>r.fulfill({status:503,json:{error:"Comparison failed"}}),{times:1});
    await press("Light");
    await press("Run analysis");
    await page.getByRole("alert").filter({hasText:"Previous results"}).waitFor();
    assert(await button("Export JSON").isDisabled());
    await press("Retry");
    await ready();
    await choose("Tilak Bridge Structural Crack");
    await el('.explorer[aria-busy="false"] .time.baseline').filter({hasText:"min"}).waitFor();
    await el(".time.disrupted").filter({hasText:"min"}).waitFor();
    assert(await el(".time.recovered").isDisabled());
    await layout();
    if(!phone) await save("Export trip JSON");
    await press("Scenario");
    await choose("Crash near Tata Memorial");
    await run();
    await el(".study-trip").waitFor();
    if(!phone) await save("Export JSON");
    await page.route("**/trips",r=>r.fulfill({status:503,json:{error:"Routes unavailable"}}),{times:1});
    await el(".facility-actions button").last().click();
    await el(".emergency-box").waitFor();
    assert.equal(await el(".emergency-box a").first().getAttribute("href"),"tel:108");
    await page.route("**/trips",r=>r.fulfill({status:200,json:{routes:[]}}),{times:1});
    await press("Retry facility routes");
    await el(".finder").filter({hasText:"Incomplete or mismatched response"}).waitFor();
    await press("Retry facility routes");
    await el(".quick-care").waitFor();
    assert.equal(await el(".finder article").count(),3);
    assert.equal(await el(".finder article a[href^='tel:']").count(),3);
    await layout();
    await capture("emergency");
    await page.getByRole("searchbox",{name:"Search facilities"}).fill("xxnoresult");
    await press("Clear all filters");
    await el(".finder article").first().waitFor();
    await el(".finder article .btn:enabled").first().click();
    await el(".directions-card").waitFor();
    await layout();
    // A recorded drill only supports 80 m/min. A subsequent standalone
    // incident must be able to return to a recalculated core run at 50.
    await press("Scenario");
    await choose("Crash near Tata Memorial");
    await run();
    await el(".study-trip").waitFor();
    await choose("Tilak Bridge Structural Crack");
    await press("Scenario");
    await press("Slower · 50 m/min");
    const recalculated=page.waitForResponse(r=>r.url()===base+"/compare");
    await press("Run core study analysis");
    const result=await (await recalculated).json();
    assert.deepEqual([result.case_id,result.pace],["BOTH",50]);
    await ready();
    assert.deepEqual(errors,[]);
    console.log("PASS",width,"keyboard, accessibility tree, failure recovery, impact, profiles, recorded and standalone cases, emergency directory");
  } catch(e) {
    await capture("qa-failure");
    console.error(errors,await el("[role=alert]").allTextContents());
    throw e;
  } finally {
    await page.close();
  }
}
(async()=>{
  const browser=await chromium.launch({channel:process.env.NIRBADH_BROWSER||"chrome",headless:true});
  try{
    const hand=process.env.NIRBADH_TEST_HAND;
    if (hand) await inspectHand(browser);
    else for (const [w,h] of [[320,650],[1280,760],[390,844]]) await inspect(browser,w,h);
    const study=hand?["--study","data/fixtures/hand/study.json"]:[];
    execFileSync(process.env.NIRBADH_TEST_PYTHON||"python",["-m","scripts.replay_scenario",...study,...files],{stdio:"inherit",windowsHide:true});
  } finally {
    fixture.disconnect();
    await browser.close();
    for(const file of files) fs.rmSync(file,{force:true});
    if(fs.readdirSync(output).length===0) fs.rmdirSync(output);
  }
})().catch(e=>{console.error(e);process.exitCode=1});
