#!/usr/bin/env python3
"""
IMPERIAL DEVCENTER v1.0 - Centro de Comando de Desarrollo Imperial
Arquitecto: Wilfredo Chacón Hernández
Puerto: 9850
"""
import os, json, shutil, time, sqlite3, zipfile, subprocess
from pathlib import Path
from datetime import datetime
from fastapi import FastAPI, UploadFile, File, Form
from fastapi.responses import HTMLResponse, FileResponse, JSONResponse
from fastapi.middleware.cors import CORSMiddleware

app = FastAPI(title="Imperial DevCenter")
app.add_middleware(CORSMiddleware, allow_origins=["*"], allow_methods=["*"], allow_headers=["*"])

BASE = Path.home() / "imperio" / "devcenter"
PROJECTS_DIR = BASE / "projects"
BUILDS_DIR = BASE / "builds"
TEMPLATES_DIR = BASE / "templates"
DB_PATH = BASE / "devcenter.db"

for d in [PROJECTS_DIR, BUILDS_DIR, TEMPLATES_DIR]:
    d.mkdir(parents=True, exist_ok=True)

# Base de datos SQLite
conn = sqlite3.connect(str(DB_PATH))
conn.execute("""CREATE TABLE IF NOT EXISTS projects (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    name TEXT NOT NULL,
    tipo TEXT DEFAULT 'android',
    description TEXT,
    version TEXT DEFAULT '1.0.0',
    status TEXT DEFAULT 'activo',
    repo_url TEXT,
    last_build TEXT,
    created_at TEXT DEFAULT (datetime('now')),
    updated_at TEXT DEFAULT (datetime('now'))
)""")
conn.execute("""CREATE TABLE IF NOT EXISTS builds (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    project_id INTEGER,
    apk_name TEXT,
    apk_size TEXT,
    status TEXT,
    created_at TEXT DEFAULT (datetime('now')),
    FOREIGN KEY (project_id) REFERENCES projects(id)
)""")
conn.commit()

# ======================== FRONTEND ========================
HTML = r"""
<!DOCTYPE html><html lang="es"><head><meta charset="UTF-8"><meta name="viewport" content="width=device-width,initial-scale=1.0"><title>Imperial DevCenter</title><style>
*{margin:0;padding:0;box-sizing:border-box}
body{font-family:system-ui,sans-serif;background:#0b1929;color:#fff;min-height:100vh}
.hdr{background:linear-gradient(135deg,#0b1929,#132f4c);border-bottom:2px solid #1e4976;padding:15px;text-align:center}
.hdr h1{background:linear-gradient(135deg,#8b5cf6,#14b8a6);-webkit-background-clip:text;-webkit-text-fill-color:transparent;font-size:2em}
.cnt{max-width:1200px;margin:0 auto;padding:15px;display:grid;grid-template-columns:1fr 1fr;gap:15px}
.panel{background:#132f4c;border:1px solid #1e4976;border-radius:12px;padding:15px}
.panel h2{color:#14b8a6;font-size:1.1em;margin-bottom:12px;display:flex;justify-content:space-between;align-items:center}
.panel h2 .badge{font-size:0.7em;background:#8b5cf6;padding:4px 10px;border-radius:10px;color:#fff}
.card{background:#0b1929;border-radius:8px;padding:12px;margin:8px 0;display:flex;justify-content:space-between;align-items:center}
.card .info{flex:1}.card .info b{color:#14b8a6}.card .info small{color:#546e7a;display:block}
.card .actions button{padding:6px 12px;border:none;border-radius:6px;cursor:pointer;font-weight:600;margin:2px;font-size:0.8em}
.btn-build{background:#8b5cf6;color:#fff}.btn-dl{background:#10b981;color:#000}.btn-del{background:#ef4444;color:#fff}.btn-push{background:#f59e0b;color:#000}
.upload-area{border:2px dashed #1e4976;border-radius:12px;padding:30px;text-align:center;cursor:pointer;transition:all .3s}
.upload-area:hover{border-color:#8b5cf6;background:#1a2840}
.upload-area input{display:none}
input,textarea,select{width:100%;padding:10px;margin:5px 0;background:#0b1929;border:1px solid #1e4976;color:#fff;border-radius:8px}
.btn{display:block;width:100%;padding:12px;border:none;border-radius:8px;font-weight:700;cursor:pointer;margin:5px 0}
.btn-purple{background:linear-gradient(135deg,#8b5cf6,#6366f1);color:#fff}
.btn-green{background:linear-gradient(135deg,#10b981,#14b8a6);color:#000}
footer{text-align:center;color:#546e7a;font-size:0.65em;padding:15px;grid-column:span 2}
.hist-item{font-size:0.75em;padding:6px 8px;margin:3px 0;background:#0b1929;border-radius:6px;display:flex;justify-content:space-between}
.status-ok{color:#10b981}.status-err{color:#ef4444}.status-bld{color:#f59e0b}
.modal{display:none;position:fixed;top:0;left:0;width:100%;height:100%;background:rgba(0,0,0,0.8);z-index:999;justify-content:center;align-items:center}
.modal .modal-content{background:#132f4c;padding:25px;border-radius:12px;width:90%;max-width:500px}
</style></head><body>
<div class="hdr"><h1>🏗️ Imperial DevCenter</h1><p style="color:#b0bec5;font-size:0.7em">Centro de Comando de Desarrollo · Puerto 9850</p></div>
<div class="cnt">
<!-- Panel izquierdo: Proyectos -->
<div class="panel" style="grid-column:span 2">
<h2>📁 Proyectos <span class="badge" id="projectCount">0</span></h2>
<div id="projectList"><p style="color:#546e7a">Cargando proyectos...</p></div>
</div>

<!-- Subir proyecto -->
<div class="panel">
<h2>📤 Subir Proyecto</h2>
<div class="upload-area" id="dropZone">
<p>📦 Arrastrá un ZIP o</p><p style="color:#b0bec5">clic para seleccionar</p>
<input type="file" id="fileInput" accept=".zip">
</div>
<input type="text" id="projectName" placeholder="Nombre del proyecto">
<select id="projectType"><option value="android">📱 Android (Kotlin/Java)</option><option value="python">🐍 Python</option><option value="web">🌐 Web (HTML/JS)</option></select>
<button class="btn btn-purple" onclick="subirProyecto()">⬆️ Subir Proyecto</button>
<div id="uploadMsg"></div>
</div>

<!-- Conectar repositorio -->
<div class="panel">
<h2>🔗 Conectar Repositorio</h2>
<input type="text" id="repoUrl" placeholder="URL del repositorio (GitHub/GitLab)">
<input type="text" id="repoToken" placeholder="Token de acceso">
<select id="repoProject"><option value="">Seleccionar proyecto...</option></select>
<button class="btn btn-purple" onclick="conectarRepo()">🔗 Conectar y Subir</button>
<div id="repoMsg"></div>
</div>

<!-- Compilar APK -->
<div class="panel">
<h2>⚡ Compilar APK</h2>
<select id="buildProject"><option value="">Seleccionar proyecto Android...</option></select>
<button class="btn btn-purple" onclick="compilarAPK()">🚀 Compilar APK</button>
<div id="buildMsg"></div>
<div id="buildResult"></div>
</div>

<!-- Historial de builds -->
<div class="panel">
<h2>📋 Historial de Compilaciones</h2>
<div id="buildHistory"><p style="color:#546e7a">Sin compilaciones</p></div>
</div>
<footer>Imperial DevCenter v1.0 · Puerto 9850 · Wilfredo Chacón Hernández</footer>
</div>

<!-- Modal para logs -->
<div class="modal" id="logModal"><div class="modal-content"><h3 style="color:#14b8a6">📋 Logs de Compilación</h3><pre id="logContent" style="background:#0b1929;padding:10px;border-radius:8px;max-height:300px;overflow-y:auto;font-size:0.7em;margin:10px 0;white-space:pre-wrap"></pre><button class="btn btn-purple" onclick="document.getElementById('logModal').style.display='none'">Cerrar</button></div></div>

<script>
// ============ CARGAR PROYECTOS ============
async function cargarProyectos(){
    var r=await fetch('/api/projects');var d=await r.json();
    var h='';d.projects.forEach(function(p){h+=`<div class="card"><div class="info"><b>${p.name}</b> <small>${p.tipo} · v${p.version} · ${p.status}</small></div><div class="actions"><button class="btn-build" onclick="compilarProyecto(${p.id},'${p.name}')">⚡</button><button class="btn-dl" onclick="descargarProyecto(${p.id})">📥</button><button class="btn-push" onclick="abrirPush(${p.id},'${p.name}','${p.repo_url||''}')">🔗</button><button class="btn-del" onclick="eliminarProyecto(${p.id})">🗑️</button></div></div>`});
    document.getElementById('projectList').innerHTML=h||'<p style="color:#546e7a">Sin proyectos</p>';
    document.getElementById('projectCount').textContent=d.projects.length;
    // Llenar selectores
    var opts='<option value="">Seleccionar...</option>';
    d.projects.forEach(function(p){opts+=`<option value="${p.id}">${p.name} (${p.tipo})</option>`});
    document.getElementById('repoProject').innerHTML=opts;
    document.getElementById('buildProject').innerHTML=opts;
}
cargarProyectos();

// ============ SUBIR PROYECTO ============
var archivoSeleccionado=null;
document.getElementById('dropZone').onclick=()=>document.getElementById('fileInput').click();
document.getElementById('fileInput').onchange=(e)=>{archivoSeleccionado=e.target.files[0];document.getElementById('dropZone').innerHTML='<p style="color:#10b981">✅ '+archivoSeleccionado.name+'</p>'};
document.getElementById('dropZone').ondragover=(e)=>e.preventDefault();
document.getElementById('dropZone').ondrop=(e)=>{e.preventDefault();archivoSeleccionado=e.dataTransfer.files[0];document.getElementById('dropZone').innerHTML='<p style="color:#10b981">✅ '+archivoSeleccionado.name+'</p>'};

async function subirProyecto(){
    if(!archivoSeleccionado){alert('Seleccioná un archivo ZIP');return;}
    var fd=new FormData();fd.append('file',archivoSeleccionado);
    fd.append('name',document.getElementById('projectName').value||'mi-proyecto');
    fd.append('tipo',document.getElementById('projectType').value);
    var r=await fetch('/api/projects/upload',{method:'POST',body:fd});var d=await r.json();
    document.getElementById('uploadMsg').innerHTML=d.success?'<p style="color:#10b981">✅ Proyecto subido</p>':'<p style="color:#ef4444">❌ '+d.error+'</p>';
    if(d.success)cargarProyectos();
}

// ============ CONECTAR REPOSITORIO ============
async function conectarRepo(){
    var pid=document.getElementById('repoProject').value;
    var url=document.getElementById('repoUrl').value.trim();
    var token=document.getElementById('repoToken').value.trim();
    if(!pid||!url){alert('Seleccioná proyecto y poné URL');return;}
    var r=await fetch('/api/projects/'+pid+'/push',{method:'POST',headers:{'Content-Type':'application/json'},body:JSON.stringify({url:url,token:token})});var d=await r.json();
    document.getElementById('repoMsg').innerHTML=d.success?'<p style="color:#10b981">✅ Subido al repositorio</p>':'<p style="color:#ef4444">❌ '+d.error+'</p>';
}

// ============ COMPILAR APK ============
async function compilarProyecto(id,nombre){document.getElementById('buildProject').value=id;compilarAPK();}
async function compilarAPK(){
    var pid=document.getElementById('buildProject').value;
    if(!pid){alert('Seleccioná un proyecto Android');return;}
    document.getElementById('buildMsg').innerHTML='<p style="color:#f59e0b">⏳ Compilando...</p>';
    var r=await fetch('/api/projects/'+pid+'/build',{method:'POST'});var d=await r.json();
    document.getElementById('buildMsg').innerHTML=d.success?'<p style="color:#10b981">✅ APK generado</p>':'<p style="color:#ef4444">❌ '+d.error+'</p>';
    if(d.success){document.getElementById('buildResult').innerHTML=`<a href="/api/projects/${pid}/download" class="btn btn-green" download>📥 Descargar APK</a>`}
    if(d.log){document.getElementById('logContent').textContent=d.log;document.getElementById('logModal').style.display='flex'}
    cargarHistorial();cargarProyectos();
}

// ============ DESCARGAR PROYECTO ============
function descargarProyecto(id){window.open('/api/projects/'+id+'/download','_blank');}

// ============ ELIMINAR PROYECTO ============
async function eliminarProyecto(id){if(confirm('¿Eliminar este proyecto?')){await fetch('/api/projects/'+id,{method:'DELETE'});cargarProyectos();}}

// ============ HISTORIAL ============
async function cargarHistorial(){var r=await fetch('/api/builds');var d=await r.json();var h='';d.builds.forEach(function(b){h+=`<div class="hist-item"><span>📱 ${b.apk_name||'APK'} <span class="${b.status=='success'?'status-ok':b.status=='building'?'status-bld':'status-err'}">${b.status}</span></span><span style="color:#546e7a">${b.created_at}</span></div>`});document.getElementById('buildHistory').innerHTML=h||'<p style="color:#546e7a">Sin compilaciones</p>';}
cargarHistorial();
</script></body></html>"""

# ======================== BACKEND ========================
@app.get("/", response_class=HTMLResponse)
async def home(): return HTML

# Listar proyectos
@app.get("/api/projects")
async def list_projects():
    cur = conn.execute("SELECT * FROM projects ORDER BY updated_at DESC")
    projects = [dict(zip([c[0] for c in cur.description], row)) for row in cur.fetchall()]
    return {"projects": projects}

# Subir proyecto
@app.post("/api/projects/upload")
async def upload_project(file: UploadFile = File(...), name: str = Form("mi-proyecto"), tipo: str = Form("android")):
    pid = int(time.time())
    project_dir = PROJECTS_DIR / str(pid)
    project_dir.mkdir(exist_ok=True)
    zip_path = project_dir / "upload.zip"
    with open(zip_path, "wb") as f: f.write(await file.read())
    with zipfile.ZipFile(zip_path, 'r') as zf: zf.extractall(project_dir / "src")
    os.remove(zip_path)
    conn.execute("INSERT INTO projects (id,name,tipo,version) VALUES (?,?,?,?)", (pid, name, tipo, "1.0.0"))
    conn.commit()
    return {"success": True, "id": pid}

# Descargar proyecto
@app.get("/api/projects/{pid}/download")
async def download_project(pid: int):
    project_dir = PROJECTS_DIR / str(pid)
    if not project_dir.exists(): return JSONResponse({"error": "No encontrado"}, 404)
    zip_path = project_dir / "export.zip"
    with zipfile.ZipFile(zip_path, 'w') as zf:
        for f in (project_dir / "src").rglob("*"): zf.write(f, f.relative_to(project_dir / "src"))
    return FileResponse(zip_path, filename=f"proyecto-{pid}.zip")

# Eliminar proyecto
@app.delete("/api/projects/{pid}")
async def delete_project(pid: int):
    shutil.rmtree(PROJECTS_DIR / str(pid), ignore_errors=True)
    conn.execute("DELETE FROM projects WHERE id=?", (pid,)); conn.commit()
    return {"success": True}

# Push a repositorio
@app.post("/api/projects/{pid}/push")
async def push_project(pid: int, data: dict):
    url = data.get("url", ""); token = data.get("token", "")
    project_dir = PROJECTS_DIR / str(pid) / "src"
    if not project_dir.exists(): return {"success": False, "error": "Proyecto no encontrado"}
    try:
        os.chdir(str(project_dir))
        subprocess.run(["git", "init"], capture_output=True)
        subprocess.run(["git", "add", "."], capture_output=True)
        subprocess.run(["git", "commit", "-m", "Imperial DevCenter push"], capture_output=True)
        subprocess.run(["git", "remote", "remove", "origin"], capture_output=True)
        if token: url = url.replace("https://", f"https://x-access-token:{token}@")
        result = subprocess.run(["git", "push", url, "main"], capture_output=True, text=True)
        if result.returncode == 0:
            conn.execute("UPDATE projects SET repo_url=? WHERE id=?", (data.get("url"), pid)); conn.commit()
            return {"success": True}
        return {"success": False, "error": result.stderr[-200:]}
    except Exception as e: return {"success": False, "error": str(e)}

# Compilar APK
@app.post("/api/projects/{pid}/build")
async def build_apk(pid: int):
    project_dir = PROJECTS_DIR / str(pid) / "src"
    if not project_dir.exists(): return {"success": False, "error": "Proyecto no encontrado"}
    build_id = int(time.time())
    result_dir = BUILDS_DIR / str(build_id); result_dir.mkdir(exist_ok=True)
    try:
        os.chdir(str(project_dir))
        result = subprocess.run(["bash", "gradlew", "assembleDebug"], capture_output=True, text=True, timeout=300, env={**os.environ, "ANDROID_HOME": str(Path.home()/"android-sdk")})
        if result.returncode == 0:
            for apk in Path(project_dir).rglob("*.apk"):
                if "debug" in str(apk):
                    shutil.copy(apk, result_dir / "app-debug.apk")
                    conn.execute("INSERT INTO builds (project_id,apk_name,apk_size,status) VALUES (?,?,?,?)", (pid, f"app-debug.apk", f"{apk.stat().st_size/1024:.0f} KB", "success"))
                    conn.execute("UPDATE projects SET last_build=datetime('now'), updated_at=datetime('now') WHERE id=?", (pid,))
                    conn.commit()
                    return {"success": True, "build_id": build_id, "log": result.stdout[-500:]}
        conn.execute("INSERT INTO builds (project_id,apk_name,status) VALUES (?,?,?)", (pid, "error", "failed"))
        conn.commit()
        return {"success": False, "error": "Compilación fallida", "log": result.stderr[-500:]}
    except Exception as e: return {"success": False, "error": str(e)}

# Descargar APK
@app.get("/api/projects/{pid}/download")
async def download_apk(pid: int):
    for b in BUILDS_DIR.iterdir():
        apk = b / "app-debug.apk"
        if apk.exists(): return FileResponse(apk, filename="app-debug.apk", media_type="application/vnd.android.package-archive")
    return JSONResponse({"error": "APK no encontrado"}, 404)

# Historial de builds
@app.get("/api/builds")
async def list_builds():
    cur = conn.execute("SELECT * FROM builds ORDER BY created_at DESC LIMIT 20")
    return {"builds": [dict(zip([c[0] for c in cur.description], row)) for row in cur.fetchall()]}

@app.get("/health")
async def health(): return {"status": "healthy", "service": "imperial-devcenter", "puerto": 9850}

if __name__ == "__main__":
    import uvicorn
    uvicorn.run(app, host="127.0.0.1", port=9850, log_level="info")
