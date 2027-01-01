// Optional phone GPS check for a locally served build. Every position is synthetic.
// It cannot replace the walk with a real phone described in NAVIGATION.md.
const { chromium, devices } = require("playwright-core");
const assert = require("node:assert/strict");
const port = Number(process.argv[2] || 8000);
assert(Number.isInteger(port) && port > 0 && port < 65536);
const origin = "http://127.0.0.1:" + port;
const DADAR = [72.8475, 19.0172], TATA = [72.84321, 19.00498];

(async () => {
  const browser = await chromium.launch(process.env.NIRBADH_CHROME ? {executablePath: process.env.NIRBADH_CHROME} : {});
  const errors = [];
  async function phone([longitude, latitude], accuracy = 6, permissions = ["geolocation"]) {
    const context = await browser.newContext({...devices["Pixel 7"], permissions, geolocation: {longitude, latitude, accuracy}});
    const page = await context.newPage(), starts = [];
    page.setDefaultTimeout(15000);
    page.on("pageerror", error => errors.push(error.message));
    page.on("request", r => { if (r.url() === origin + "/trips") starts.push(r.postDataJSON().from_id); });
    await require("./browser_fixture.cjs").connect(page, origin);
    await page.goto(origin);
    await page.locator(".quick-trip strong").filter({hasText: /min/}).waitFor({state: "attached"});
    await page.getByRole("button", {name: "Directions", exact: true}).click();
    const status = text => page.locator("[role=status]").filter({hasText: text}).first().waitFor({state: "attached"});
    const move = async ([x, y], ms = 1100) => {
      await context.setGeolocation({longitude: x, latitude: y, accuracy: 6});
      await page.waitForTimeout(ms);
    };
    return {context, page, starts, status, move, locate: () => page.getByRole("button", {name: "My location"}).first().click()};
  }
  async function outcome(name, text, ...args) {
    const p = await phone(...args);
    await p.locate();
    await p.status(text);
    await p.context.close();
    console.log("PASS", name);
  }
  try {
    await outcome("outside the corridor (Pune)", "Outside the Mumbai corridor", [73.8567, 18.5204]);
    await outcome("weak signal", "Waiting for a recent, accurate GPS fix", DADAR, 80);
    await outcome("permission denied", "Location permission denied", DADAR, 6, []);

    const p = await phone(DADAR);
    await p.page.getByRole("button", {name: "Car", exact: true}).first().click();
    await p.locate();
    await p.status("GPS marker active");
    await p.page.getByRole("button", {name: "Follow GPS & reroute"}).click();
    await p.status("GPS guidance");
    const first = p.starts.at(-1);
    assert.match(first, /^pin:72\.84750:19\.01720$/);
    // Chromium reports a short loss of position before each new one, as phones do.
    await p.move([72.8473, 19.0169]);
    await p.status("GPS guidance");
    console.log("PASS guidance survives a brief loss of position");
    const requests = p.starts.length;
    for (let i = 0; i < 9 && p.starts.length === requests; i++) await p.move([72.83924 + i * 0.00002, 19.02498], 1300);
    assert.equal(p.starts.length, requests + 1, "one automatic reroute");
    assert.match(p.starts.at(-1), /^pin:72\.839/);
    await p.status("GPS guidance");
    console.log("PASS rerouted from the new position after leaving the route");
    for (let i = 0; i < 6 && !(await p.page.getByText("Near the destination").count()); i++) await p.move([TATA[0] + i * 0.00001, TATA[1]], 1300);
    await p.status("Near the destination");
    await p.page.getByRole("button", {name: "My location"}).first().waitFor();
    console.log("PASS arrival stops GPS");
    assert.deepEqual(errors, []);
    console.log("GPS PHONE CHECK PASS (emulated positions, not a field test)");
  } finally {
    require("./browser_fixture.cjs").disconnect();
    await browser.close();
  }
})().catch(error => { console.error(error); process.exit(1); });
