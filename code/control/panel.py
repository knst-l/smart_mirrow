#!/usr/bin/env python3
# Веб-панель управления экраном и подсветкой умного зеркала.
# Запуск как systemd-службы; пароль задаётся переменной MIRROR_PASSWORD.
# screen_off — выключение экрана с сохранением режима подсветки.
# auto_sleep — выключение экрана и подсветки по команде автоматики.
# screen_on — включение экрана и белой подсветки с яркостью 40%.
# led — выбор режима white, sunrise, sunset или off.

import json
import os
import pwd
import subprocess
import sys
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer

PASSWORD = os.environ.get("MIRROR_PASSWORD", "")
PORT = 80
LED_SCRIPT = "/home/pi/mirror-scripts/led.py"
USER = "pi"

# Текущее состояние — изначально базовые настройки
STATE = {"screen": True, "led": "white"}

def run(cmd):
    subprocess.run(cmd, check=False,
                   stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)

def wayland_env():
    """Аргументы для запуска wlr-randr от пользователя pi из его Wayland-сессии."""
    try:
        uid = pwd.getpwnam(USER).pw_uid
    except KeyError:
        return None
    return ["sudo", "-u", USER, "env",
            f"XDG_RUNTIME_DIR=/run/user/{uid}"]

def display_output():
    """Определяем имя видеовыхода автоматически (HDMI-A-1, DP-1 и т. п.)."""
    env = wayland_env()
    if not env:
        return None
    try:
        r = subprocess.run(env + ["wlr-randr"], capture_output=True,
                           text=True, timeout=5)
    except (OSError, subprocess.TimeoutExpired):
        return None
    for line in r.stdout.splitlines():
        name = line.split()[0] if line.split() else ""
        if name and name.startswith(("HDMI", "DP")):
            return name
    return None

def go_sleep():
    """Сон: содержимое гаснет, подсветка остаётся как была."""
    STATE["screen"] = False
    out = display_output()
    if out:
        run(wayland_env() + ["wlr-randr", "--output", out, "--off"])
    else:
        run(["vcgencmd", "display_power", "0"])  # запасной путь для старых ОС

def wake_up():
    """Пробуждение: всё возвращается к базовым настройкам."""
    STATE["screen"] = True
    STATE["led"] = "white"
    run([sys.executable, LED_SCRIPT, "white"])
    out = display_output()
    if out:
        run(wayland_env() + ["wlr-randr", "--output", out, "--on"])
    else:
        run(["vcgencmd", "display_power", "1"])

def set_led(mode):
    STATE["led"] = mode
    run([sys.executable, LED_SCRIPT, mode])

PAGE = r"""<!doctype html>
<html lang="ru">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<title>Зеркало</title>
<style>
body{font-family:sans-serif;background:#14161a;color:#eee;max-width:420px;
     margin:0 auto;padding:16px}
h2{font-size:15px;letter-spacing:.08em;text-transform:uppercase;
   color:#8a93a0;margin:26px 0 10px}
button{display:block;width:100%;padding:15px;margin:7px 0;font-size:17px;
       border:0;border-radius:12px;background:#262a31;color:#eee;cursor:pointer}
button:active{background:#333944}
button.on{background:#3f7d5a}
#login{margin-top:35vh;text-align:center}
#login h2{margin-top:0}
input{width:100%;box-sizing:border-box;padding:13px;font-size:17px;
      border:0;border-radius:12px;background:#262a31;color:#eee;text-align:center}
#err{color:#f26d6d;height:20px;margin-top:8px}
</style>
</head>
<body>

<div id="login" style="display:none">
  <h2>Зеркало</h2>
  <input id="pass" type="password" placeholder="Пароль">
  <button onclick="save()">Войти</button>
  <div id="err"></div>
</div>

<div id="panel" style="display:none">
  <h2>Экран</h2>
  <button id="scr" onclick="toggleScreen()"></button>
  <h2>Подсветка</h2>
  <button data-m="white"   onclick="led('white')">Белый</button>
  <button data-m="sunrise" onclick="led('sunrise')">Рассвет</button>
  <button data-m="sunset"  onclick="led('sunset')">Закат</button>
  <button data-m="off"     onclick="led('off')">Выключить подсветку</button>
</div>

<script>
let pass = localStorage.getItem('pw') || '';
let st = null;

async function api(action, arg) {
  const r = await fetch('/api', {method:'POST',
    headers:{'Content-Type':'application/json'},
    body: JSON.stringify({password: pass, action: action, arg: arg})});
  if (r.status == 401) { showLogin(true); return null; }
  return r.json();
}

function showLogin(wrong) {
  document.getElementById('login').style.display = 'block';
  document.getElementById('panel').style.display = 'none';
  if (wrong) document.getElementById('err').textContent = 'Неверный пароль';
}

function showPanel() {
  document.getElementById('login').style.display = 'none';
  document.getElementById('panel').style.display = 'block';
}

function draw() {
  document.getElementById('scr').textContent =
    st.screen ? 'Погасить содержимое (сон)' : 'Разбудить зеркало';
  document.querySelectorAll('[data-m]').forEach(b =>
    b.classList.toggle('on', b.dataset.m === st.led));
}

async function refresh() {
  const s = await api('state');
  if (s) { showPanel(); st = s; draw(); }
}

async function save() {
  pass = document.getElementById('pass').value;
  const s = await api('state');
  if (s) { localStorage.setItem('pw', pass); showPanel(); st = s; draw(); }
}

function logout() { localStorage.removeItem('pw'); pass = ''; showLogin(true); }

async function toggleScreen() {
  const s = await api(st.screen ? 'screen_off' : 'screen_on');
  if (s) { st = s; draw(); }
}

async function led(m) {
  const s = await api('led', m);
  if (s) { st = s; draw(); }
}

refresh();
</script>
</body>
</html>"""

class Handler(BaseHTTPRequestHandler):
    def log_message(self, *args):
        pass

    def _json(self, code, obj):
        body = json.dumps(obj).encode()
        self.send_response(code)
        self.send_header("Content-Type", "application/json")
        self.send_header("Content-Length", str(len(body)))
        self.end_headers()
        self.wfile.write(body)

    def do_GET(self):
        if self.path == "/":
            self._html(PAGE)
        else:
            self.send_error(404)

    def _html(self, text):
        body = text.encode()
        self.send_response(200)
        self.send_header("Content-Type", "text/html; charset=utf-8")
        self.send_header("Content-Length", str(len(body)))
        self.end_headers()
        self.wfile.write(body)

    def do_POST(self):
        if self.path != "/api":
            self._json(404, {"error": "not found"})
            return
        try:
            length = int(self.headers.get("Content-Length", 0))
            data = json.loads(self.rfile.read(length))
        except (ValueError, json.JSONDecodeError):
            self._json(400, {"error": "bad request"})
            return
        if data.get("password") != PASSWORD:
            self._json(401, {"error": "wrong password"})
            return
        action = data.get("action")
        if action == "state":
            pass
        elif action == "auto_sleep":
            go_sleep()
            set_led("off")
        elif action == "screen_off":
            go_sleep()
        elif action == "screen_on":
            wake_up()
        elif action == "led" and data.get("arg") in ("white", "sunrise", "sunset", "off"):
            set_led(data["arg"])
        else:
            self._json(400, {"error": "bad action"})
            return
        self._json(200, dict(STATE))

if __name__ == "__main__":
    if not PASSWORD:
        sys.exit("Не задана переменная окружения MIRROR_PASSWORD.")
    wake_up()  # привести зеркало к базовому состоянию после загрузки
    ThreadingHTTPServer(("0.0.0.0", PORT), Handler).serve_forever()