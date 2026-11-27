import hashlib, hmac, json, os, secrets, threading, time
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer

HOST, PORT = "0.0.0.0", int(os.environ.get("PORT", 8000))
CLAVE = os.environ.get("CLAVE_SECRETA", secrets.token_hex(32)).encode()
URL_DESTINO = "https://www.atom.bio/umbv_atmeb"
RUTA_LOGO = os.path.join(os.path.dirname(os.path.abspath(__file__)), "logo.jpg")

usadas, lock = {}, threading.Lock()

def firmar(resp, x, ts):
    return hmac.new(CLAVE, f"{resp}:{x}:{ts}".encode(), hashlib.sha256).hexdigest()

def nuevo_reto():
    op = secrets.choice(["+", "-", "*"])
    a, b = secrets.randbelow(12) + 2, secrets.randbelow(9) + 1
    if op == "-" and a < b:
        a, b = b, a
    resp = str(a + b if op == "+" else a - b if op == "-" else a * b)
    x, y, ts = secrets.randbelow(181) + 80, secrets.randbelow(61) + 20, int(time.time())
    with lock:
        for k in [k for k, exp in usadas.items() if exp < ts]:
            del usadas[k]
    return {"preg": f"¿Cuánto es {a} {op.replace('*', '×')} {b}?", "x": x, "y": y, "ts": ts, "firma": firmar(resp, x, ts)}

HTML = """<!DOCTYPE html>
<html lang="es">
<head>
<meta charset="UTF-8"><meta name="viewport" content="width=device-width,initial-scale=1">
<title>Verificación - ATMEB</title>
<style>
  body{font-family:Arial,sans-serif;min-height:100vh;margin:0;padding:16px;display:flex;align-items:center;justify-content:center;background:#1e293b linear-gradient(rgba(15,23,42,.72),rgba(15,23,42,.72)),url('/logo.jpg') center/cover fixed}
  body.sin-fondo{background:#f3f4f6}
  .card{width:100%;max-width:380px;background:#fff;padding:22px;border-radius:12px;box-shadow:0 8px 24px rgba(0,0,0,.28);text-align:center}
  .logo{width:74px;height:74px;border-radius:50%;object-fit:cover;border:2px solid #1e3a8a}
  h2{margin:8px 0 4px;color:#1e3a8a;font-size:20px} .sub{font-size:12px;color:#4b5563;margin:0 0 14px}
  label{display:block;text-align:left;font-weight:bold;font-size:13px;margin:10px 0 4px}
  input[type=text],input[type=number]{width:100%;padding:9px;box-sizing:border-box;border:1px solid #cbd5e1;border-radius:6px}
  .tablero{position:relative;width:320px;height:130px;margin:6px auto;border-radius:8px;overflow:hidden;border:2px solid #cbd5e1;background:linear-gradient(135deg,#1e3a8a,#2563eb)}
  .tablero img{width:320px;height:130px;object-fit:cover}
  .hueco,.pieza{position:absolute;width:44px;height:44px;border-radius:6px;box-sizing:border-box}
  .hueco{background:rgba(0,0,0,.65);border:2px dashed #facc15}
  .pieza{left:10px;border:2px solid #fff;box-shadow:0 0 8px rgba(0,0,0,.6);background:#3b82f6 url('/logo.jpg');background-size:320px 130px}
  input[type=range]{width:320px;margin:6px 0;cursor:pointer;accent-color:#1e40af}
  button{width:100%;padding:11px;margin-top:8px;background:#1e40af;color:#fff;border:none;border-radius:6px;font-weight:bold;cursor:pointer}
  .fila{display:flex;gap:6px;margin-top:8px} .fila button{margin:0;padding:6px 10px;font-size:11px;background:#475569}
  .qr{margin-top:14px;padding-top:12px;border-top:1px dashed #cbd5e1;font-size:12px}
  .qr img{width:110px;height:110px;border:1px solid #e5e7eb;padding:4px;border-radius:6px}
</style>
</head>
<body>
<div class="card">
  <img class="logo" src="/logo.jpg" onerror="this.style.display='none'">
  <h2>Verificación humana</h2>
  <p class="sub">Academia Técnica Militar del Ejército Bolivariano</p>
  <form id="f">
    <label>Nombre o correo</label><input type="text" id="usr" placeholder="Ej. Juan Pérez" required>
    <input type="text" id="trap" style="position:absolute;left:-9999px" tabindex="-1" autocomplete="off">
    <label id="preg">Cargando...</label><input type="number" id="resp" placeholder="Resultado" required>
    <label>Desliza la pieza hasta el cuadro amarillo</label>
    <div class="tablero">
      <img src="/logo.jpg" onerror="this.style.display='none'">
      <div class="hueco" id="hueco"></div><div class="pieza" id="pieza"></div>
    </div>
    <input type="range" id="rng" min="10" max="266" value="10">
    <button type="submit">Verificar y continuar</button>
  </form>
  <p id="msg" style="font-weight:bold;font-size:14px"></p>
  <div class="qr">
    <p><strong>Acceso rápido móvil</strong></p><img id="qr"><br>
    <div class="fila"><input type="text" id="url" readonly><button type="button" id="copiar" style="width:auto;background:#059669">Copiar</button></div>
  </div>
  <div class="fila">
    <button type="button" onclick="document.body.classList.toggle('sin-fondo')">Quitar / Poner fondo</button>
    <button type="button" onclick="document.getElementById('file').click()">Elegir fondo</button>
    <input type="file" id="file" accept="image/*" hidden>
  </div>
</div>
<script>
let reto = null;
const rng = document.getElementById("rng"), pieza = document.getElementById("pieza"), hueco = document.getElementById("hueco"), msg = document.getElementById("msg");
rng.oninput = () => pieza.style.left = rng.value + "px";

async function cargar() {
  reto = await (await fetch("/reto")).json();
  document.getElementById("preg").textContent = reto.preg;
  document.getElementById("resp").value = "";
  hueco.style.left = reto.x + "px"; hueco.style.top = reto.y + "px";
  pieza.style.top = reto.y + "px"; pieza.style.backgroundPosition = `-${reto.x}px -${reto.y}px`;
  rng.value = 10; pieza.style.left = "10px";
}

document.getElementById("f").onsubmit = async (e) => {
  e.preventDefault();
  const r = await fetch("/verificar", {
    method: "POST", headers: {"Content-Type": "application/json"},
    body: JSON.stringify({trap: document.getElementById("trap").value, resp: document.getElementById("resp").value.trim(), px: +rng.value, x: reto.x, ts: reto.ts, firma: reto.firma})
  });
  const d = await r.json();
  msg.style.color = d.ok ? "#059669" : "#dc2626";
  msg.textContent = d.ok ? "¡Verificado! Redirigiendo..." : d.msg;
  d.ok ? setTimeout(() => location.href = d.url, 800) : cargar();
};

const u = location.href;
document.getElementById("url").value = u;
document.getElementById("qr").src = "https://qrserver.com" + encodeURIComponent(u);
document.getElementById("copiar").onclick = () => { navigator.clipboard?.writeText(u); document.getElementById("copiar").textContent = "¡Copiado!"; };
document.getElementById("file").onchange = (e) => {
  const f = e.target.files; if (!f) return;
  const rd = new FileReader();
  rd.onload = (ev) => { document.body.classList.remove("sin-fondo"); document.body.style.backgroundImage = `linear-gradient(rgba(15,23,42,.72),rgba(15,23,42,.72)),url('${ev.target.result}')`; };
  rd.readAsDataURL(f);
};
cargar();
</script>
</body>
</html>"""

class App(BaseHTTPRequestHandler):
    def enviar(self, code, data, tipo="application/json"):
        body = data if isinstance(data, bytes) else json.dumps(data).encode()
        self.send_response(code)
        self.send_header("Content-Type", f"{tipo}; charset=utf-8")
        self.send_header("Content-Length", str(len(body)))
        self.end_headers()
        self.wfile.write(body)

    def do_GET(self):
        if self.path.startswith("/?") or self.path == "/":
            self.enviar(200, HTML.encode(), "text/html")
        elif self.path == "/reto":
            self.enviar(200, nuevo_reto())
        elif self.path == "/logo.jpg" and os.path.isfile(RUTA_LOGO):
            self.enviar(200, open(RUTA_LOGO, "rb").read(), "image/jpeg")
        else:
            self.send_error(404)

    def do_POST(self):
        if self.path != "/verificar":
            return self.send_error(404)
        d = json.loads(self.rfile.read(int(self.headers.get("Content-Length", 0))))
        if d.get("trap"):
            return self.enviar(403, {"ok": False, "msg": "Bot detectado."})
        ahora, ts, firma = int(time.time()), int(d.get("ts", 0)), str(d.get("firma", ""))
        if ahora - ts > 120 or ts > ahora + 5:
            return self.enviar(400, {"ok": False, "msg": "Reto expirado."})
        if not hmac.compare_digest(firma, firmar(str(d.get("resp", "")), int(d.get("x", -1)), ts)):
            return self.enviar(400, {"ok": False, "msg": "Resultado incorrecto."})
        if abs(int(d.get("px", -1)) - int(d.get("x", -1))) > 8:
            return self.enviar(400, {"ok": False, "msg": "El rompecabezas no encaja."})
        with lock:
            if firma in usadas:
                return self.enviar(400, {"ok": False, "msg": "Reto ya utilizado."})
            usadas[firma] = ts + 120
        self.enviar(200, {"ok": True, "url": URL_DESTINO})

if __name__ == "__main__":
    print(f"Servidor activo en http://{HOST}:{PORT}")
    ThreadingHTTPServer((HOST, PORT), App).serve_forever()
