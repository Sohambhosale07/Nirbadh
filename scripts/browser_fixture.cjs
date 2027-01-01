// NIRBADH_TEST_PYTHON opts into a fully offline FastAPI TestClient.
// Without it the same workflows exercise the local HTTP server.
const {spawn} = require("node:child_process");
const {createInterface} = require("node:readline");
let child;
const pending = [];
function start() {
  child = spawn(process.env.NIRBADH_TEST_PYTHON,
    ["-m", "scripts.browser_fixture", ...(process.env.NIRBADH_TEST_HAND ? ["--hand"] : [])],
    {stdio:["pipe", "pipe", "inherit"], windowsHide:true});
  createInterface({input: child.stdout}).on("line", line => pending.shift()(JSON.parse(line)));
  child.on("exit", () => {
    while (pending.length) pending.shift()(null);
    child = null;
  });
}

exports.connect = async (page, origin) => {
  await page.route("**/*", async route => {
    const req = route.request(), url = new URL(req.url());
    if (url.origin !== origin) return route.abort();
    if (!process.env.NIRBADH_TEST_PYTHON) return route.continue();
    if (!child) start();
    const result = await new Promise(resolve => {
      pending.push(resolve);
      child.stdin.write(JSON.stringify({method:req.method(),path:url.pathname+url.search,body:req.postData()})+"\n");
    });
    if (!result) return route.abort();
    await route.fulfill({status:result.status, contentType:result.type, body:Buffer.from(result.body, "base64")});
  });
};
exports.disconnect = () => child?.stdin.end();
