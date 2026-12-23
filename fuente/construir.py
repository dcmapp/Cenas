"""Genera la versión instalable a partir de index.html, la única fuente de la app.

Uso: python3 construir.py [carpeta de salida]. Sin carpeta, rehace instalable/.
"""
import hashlib, json, re, shutil, sys
from pathlib import Path
from PIL import Image, ImageDraw

raiz = Path(__file__).parent
src = raiz / "instalable-src"
if len(sys.argv) > 1:
    out = Path(sys.argv[1])
else:
    out = raiz / "instalable"
    shutil.rmtree(out, ignore_errors=True)
shutil.copytree(src, out, dirs_exist_ok=True)

html = (raiz / "index.html").read_text()
caras = [("Barlow", 400, "barlow-latin-400-normal"), ("Barlow", 500, "barlow-latin-500-normal"),
         ("Barlow", 600, "barlow-latin-600-normal"), ("Barlow Condensed", 700, "barlow-condensed-latin-700-normal")]
fuentes = "".join(f'@font-face{{font-family:"{f}";font-weight:{w};font-display:swap;src:url(fonts/{a}.woff2) format("woff2")}}\n' for f, w, a in caras)
cabeza = """<meta name="almacen" content="telefono">
<meta http-equiv="Content-Security-Policy" content="default-src 'self'; script-src 'self' 'unsafe-inline'; style-src 'self' 'unsafe-inline'; connect-src 'self'; img-src 'self' data:; object-src 'none'; base-uri 'none'">
<meta name="theme-color" content="#c9281a">
<link rel="manifest" href="manifest.webmanifest">
<link rel="icon" href="icono-192.png">
<style>
""" + fuentes + "</style>"
html, n = re.subn(r'<link rel="stylesheet" href="https://fonts\.googleapis[^>]*>', lambda _: cabeza, html)
assert n == 1
(out / "index.html").write_text(html)

def icono(lado, nombre):
    k = 1024
    im = Image.new("RGB", (k, k), "#c9281a")
    d = ImageDraw.Draw(im)
    # Etiqueta amarilla de caducidad con un tenedor, dentro de la zona segura de los iconos adaptables.
    d.rounded_rectangle((232, 232, 792, 792), 72, fill="#ffd21f")
    t = "#1c1512"
    for x in (412, 496, 580):
        d.rounded_rectangle((x, 300, x + 32, 480), 16, fill=t)
    d.rounded_rectangle((412, 430, 612, 520), 44, fill=t)
    d.rounded_rectangle((490, 480, 534, 730), 22, fill=t)
    im.resize((lado, lado), Image.LANCZOS).save(out / nombre)

icono(192, "icono-192.png")
icono(512, "icono-512.png")
(out / "manifest.webmanifest").write_text(json.dumps({
    "id": "./", "name": "Qué ceno primero", "short_name": "Qué ceno", "lang": "es", "start_url": "./", "scope": "./",
    "display": "standalone", "background_color": "#c9281a", "theme_color": "#c9281a",
    "icons": [{"src": f"icono-{l}.png", "sizes": f"{l}x{l}", "type": "image/png", "purpose": p}
              for l in (192, 512) for p in ("any", "maskable")]}, ensure_ascii=False, indent=1))

archivos = sorted(["index.html", "manifest.webmanifest", "icono-192.png", "icono-512.png"] + [f"fonts/{a}.woff2" for _, _, a in caras])
version = hashlib.sha256(b"".join((out / f).read_bytes() for f in archivos)).hexdigest()[:10]
(out / "sw.js").write_text(f"""const CACHE='ceno-{version}';
const ARCHIVOS={json.dumps(['./'] + [f for f in archivos if f != 'index.html'])};
self.addEventListener('install',e=>e.waitUntil(caches.open(CACHE).then(c=>c.addAll(ARCHIVOS.map(u=>new Request(u,{{cache:'reload'}})))).then(()=>self.skipWaiting())));
self.addEventListener('activate',e=>e.waitUntil(caches.keys().then(k=>Promise.all(k.filter(x=>x.startsWith('ceno-')&&x!==CACHE).map(x=>caches.delete(x)))).then(()=>self.clients.claim())));
self.addEventListener('fetch',e=>{{if(e.request.method!=='GET'||new URL(e.request.url).origin!==location.origin)return;
 e.respondWith(caches.open(CACHE).then(c=>c.match(e.request.mode==='navigate'?'./':e.request,{{ignoreSearch:true}})).then(r=>r||fetch(e.request)))}});
""")
print(version, archivos)
