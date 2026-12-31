"""Serve the built UI with synthetic GPS fixes on a separate loopback port for manual QA."""
from pathlib import Path
import re

from fastapi.responses import HTMLResponse
from fastapi.staticfiles import StaticFiles
import uvicorn

from backend.app import create_app

ROOT = Path(__file__).resolve().parents[1]
DIST = ROOT / "frontend/dist"
app = create_app(ROOT / "data/studies/mumbai/study.json", frontend_dist=None)

# Only this test page substitutes a position provider. Never bundle it into the app.
fixture = """
<aside style="position:fixed;right:0;top:0;z-index:10000;background:#ffeb8f;color:#111;font-size:12px;padding:5px">
  <b>TEST GPS</b>
  <select id="sample" aria-label="GPS sample">
    <option value="72.84750,19.01720">Dadar East</option>
    <option value="72.83924,19.02498">Off route</option>
    <option value="72.84321,19.00498">Tata Memorial</option>
    <option value="73,21">Outside study</option>
    <option value="denied">Denied</option>
  </select>
  <span id="state">Stopped</span>
</aside>
<script>
  const timers=new Map();
  const sample=document.getElementById("sample");
  const state=document.getElementById("state");
  Object.defineProperty(navigator,"geolocation",{value:{
    watchPosition(ok,error){
      let count=0;
      let timer;
      function emit(){
        if(sample.value==="denied"){
          clearInterval(timer);
          timers.delete(timer);
          state.textContent="Denied";
          error({code:1,PERMISSION_DENIED:1,message:"Permission denied"});
          return;
        }
        const [longitude,latitude]=sample.value.split(",").map(Number);
        state.textContent="Fix "+(++count);
        ok({timestamp:Date.now(),coords:{longitude,latitude,accuracy:6}});
      }
      timer=setInterval(emit,2100);
      timers.set(timer,true);
      emit();
      return timer;
    },
    clearWatch(id){
      clearInterval(id);
      timers.delete(id);
      if(!timers.size)state.textContent="Stopped";
    }
  }});
</script>
"""


@app.get("/")
def preview():
    index_path = DIST / "index.html"
    if not index_path.is_file():
        return HTMLResponse("Build frontend/dist first with npm --prefix frontend run build.", status_code=503)
    html = index_path.read_text(encoding="utf8")
    injected = re.sub(r"<body\b[^>]*>", lambda m: m.group(0) + fixture, html, count=1, flags=re.IGNORECASE)
    return HTMLResponse(injected, headers={"Cache-Control": "no-store"})


if DIST.is_dir():
    app.mount("/", StaticFiles(directory=DIST), name="assets")

if __name__ == "__main__":
    if not (DIST / "index.html").is_file():
        raise SystemExit("Build frontend/dist first with npm --prefix frontend run build.")
    uvicorn.run(app, host="127.0.0.1", port=18768)
