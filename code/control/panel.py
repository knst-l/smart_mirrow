import threading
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
            f"XDG_RUNTIME_DIR=/run/user/{uid}",
            "WAYLAND_DISPLAY=wayland-0"]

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

# Управление экраном в графической сессии Wayland.
_display_lock = threading.RLock()

def _display_power(on):
    env = wayland_env()
    if not env:
        return
    try:
        result = subprocess.run(
            env + ["wlr-randr", "--output", "HDMI-A-1"] + (["--on", "--transform", "90"] if on else ["--off"]),
            capture_output=True, text=True, timeout=5)
        if result.returncode:
            print("Display power error:", result.stderr.strip(), flush=True)
    except (OSError, subprocess.TimeoutExpired) as error:
        print("Display power error:", error, flush=True)


def go_sleep():
    with _display_lock:
        STATE["screen"] = False
        _display_power(False)

def wake_up():
    with _display_lock:
        STATE["screen"] = True
        _display_power(True)
        STATE["led"] = "white"
        run([sys.executable, LED_SCRIPT, "white"])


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


# Выбор сохранённых сетей Wi-Fi через NetworkManager.
import ipaddress as _wifi_ip
import threading as _wifi_threading
import time as _wifi_time

_WIFI = {
    'home': (os.environ.get('MIRROR_WIFI_HOME_UUID', '').strip(), 'Домашний Wi-Fi'),
    'phone': (os.environ.get('MIRROR_WIFI_PHONE_UUID', '').strip(), 'Точка доступа телефона'),
}
_wifi_lock = _wifi_threading.Lock()
_wifi_busy = False
_wifi_message = ''
_wifi_cache_file = os.path.join(os.path.dirname(__file__), '.wifi-addresses.json')
_wifi_addresses = {}
try:
    with open(_wifi_cache_file, encoding='utf-8') as _wifi_file:
        for _wifi_key, _wifi_value in json.load(_wifi_file).items():
            if _wifi_key in _WIFI:
                _wifi_addresses[_wifi_key] = str(_wifi_ip.IPv4Address(_wifi_value))
except (OSError, ValueError, TypeError, AttributeError):
    pass


def _wifi_nm(*args, timeout=12):
    result = subprocess.run(['nmcli', '--colors', 'no', '--escape', 'no', *args],
                            capture_output=True, text=True, timeout=timeout,
                            env=dict(os.environ, LC_ALL='C'))
    if result.returncode:
        raise RuntimeError('NetworkManager не выполнил запрос.')
    return result.stdout.strip()


def _wifi_status():
    rows = _wifi_nm('-g', 'GENERAL.STATE,GENERAL.CON-UUID,IP4.ADDRESS',
                    'device', 'show', 'wlan0').splitlines()
    active = next((key for key, value in _WIFI.items()
                   if value[0] and len(rows) > 1 and rows[1] == value[0]), None)
    address = None
    if rows and rows[0].startswith('100 '):
        for value in rows[2:]:
            try:
                address = str(_wifi_ip.IPv4Interface(value).ip)
                break
            except ValueError:
                continue
    ssid = 'Нет подключения'
    if address and len(rows) > 1 and rows[1] not in ('', '--'):
        ssid = _wifi_nm('-g', '802-11-wireless.ssid', 'connection', 'show', 'uuid', rows[1])
    with _wifi_lock:
        if active and address and _wifi_addresses.get(active) != address:
            _wifi_addresses[active] = address
            try:
                with open(_wifi_cache_file + '.tmp', 'w', encoding='utf-8') as file:
                    json.dump(_wifi_addresses, file)
                os.replace(_wifi_cache_file + '.tmp', _wifi_cache_file)
            except OSError:
                pass
        return {'active': active, 'ssid': ssid,
                'ip': address, 'addresses': dict(_wifi_addresses),
                'busy': _wifi_busy, 'message': _wifi_message}


def _wifi_worker(target, previous):
    global _wifi_busy, _wifi_message
    message = 'Переключение Wi-Fi не завершено.'
    try:
        _wifi_time.sleep(1)
        _wifi_nm('--wait', '35', 'connection', 'up', 'uuid', _WIFI[target][0],
                 'ifname', 'wlan0', timeout=45)
        status = _wifi_status()
        if status['active'] != target or not status['ip']:
            raise RuntimeError('Не получен адрес выбранной сети.')
        message = 'Подключено к ' + _WIFI[target][1]
    except (OSError, RuntimeError, subprocess.TimeoutExpired) as error:
        print('Wi-Fi switch:', error, flush=True)
        message = 'Подключение не удалось.'
        if previous in _WIFI and previous != target:
            try:
                _wifi_nm('--wait', '25', 'connection', 'up', 'uuid', _WIFI[previous][0],
                         'ifname', 'wlan0', timeout=35)
                message += ' Предыдущее подключение восстановлено.'
            except (OSError, RuntimeError, subprocess.TimeoutExpired):
                message += ' Восстановление не удалось; проверьте доступность Wi-Fi.'
    finally:
        with _wifi_lock:
            _wifi_message = message
            _wifi_busy = False


class _WifiHandler(Handler):
    def do_POST(self):
        global _wifi_busy, _wifi_message
        if self.path != '/wifi-api':
            return super().do_POST()
        try:
            size = int(self.headers.get('Content-Length', 0))
            if not 0 < size <= 4096:
                raise ValueError()
            data = json.loads(self.rfile.read(size))
            if not isinstance(data, dict):
                raise ValueError()
        except (ValueError, json.JSONDecodeError):
            return self._json(400, {'error': 'Неверный запрос.'})
        if data.get('password') != PASSWORD:
            return self._json(401, {'error': 'Неверный пароль.'})
        if data.get('action') == 'status':
            try:
                return self._json(200, _wifi_status())
            except (OSError, RuntimeError, subprocess.TimeoutExpired):
                return self._json(503, {'error': 'Не удалось прочитать состояние Wi-Fi.'})
        target = data.get('target')
        if data.get('action') != 'switch' or not isinstance(target, str) or target not in _WIFI:
            return self._json(400, {'error': 'Неизвестная сеть.'})
        if not _WIFI[target][0]:
            return self._json(503, {'error': 'Выбранная сеть ещё не настроена.'})
        with _wifi_lock:
            if _wifi_busy:
                return self._json(409, {'error': 'Переключение уже выполняется.'})
            _wifi_busy = True
            _wifi_message = 'Переключаем Wi-Fi. Адрес панели может измениться.'
        response_started = False
        try:
            previous = _wifi_status()['active']
            if previous == target:
                with _wifi_lock:
                    _wifi_busy = False
                return self._json(200, {'message': 'Эта сеть уже подключена.'})
            ssid = _wifi_nm('-g', '802-11-wireless.ssid', 'connection', 'show',
                            'uuid', _WIFI[target][0])
            visible = _wifi_nm('-t', '-f', 'SSID', 'device', 'wifi', 'list',
                               'ifname', 'wlan0', '--rescan', 'yes', timeout=15).splitlines()
            if ssid not in visible:
                raise RuntimeError('Выбранная сеть сейчас не видна. Включите её и повторите.')
            worker = _wifi_threading.Thread(target=_wifi_worker, args=(target, previous), daemon=True)
            response_started = True
            self._json(202, {'accepted': True,
                             'message': 'Переключаем Wi-Fi. Адрес панели может измениться.'})
            self.wfile.flush()
            worker.start()
        except (OSError, RuntimeError, subprocess.TimeoutExpired) as error:
            with _wifi_lock:
                _wifi_busy = False
                _wifi_message = str(error) if isinstance(error, RuntimeError) else 'Не удалось переключить Wi-Fi.'
            if response_started:
                return
            return self._json(503, {'error': str(error) if isinstance(error, RuntimeError)
                                    else 'Не удалось переключить Wi-Fi.'})


Handler = _WifiHandler
PAGE = PAGE.replace('</body>', r'''
<script>
document.getElementById('panel').insertAdjacentHTML('beforeend', `
  <h2>Wi-Fi</h2>
  <p id="wifi-current">Получение состояния сети…</p>
  <button id="wifi-home" onclick="wifiChoose('home')">Дом</button>
  <button id="wifi-phone" onclick="wifiChoose('phone')">Телефон</button>
  <p id="wifi-note" role="status" style="font-size:14px"></p>
  <p id="wifi-links" style="font-size:14px"></p>
`);
let wifiState = null;
let wifiBusy = false;
let wifiPolling = false;
async function wifiRequest(action, target) {
  const control = new AbortController();
  const timer = setTimeout(() => control.abort(), action === 'switch' ? 45000 : 15000);
  try {
    const response = await fetch('/wifi-api', {method:'POST',
      headers:{'Content-Type':'application/json'},
      body:JSON.stringify({password:pass, action:action, target:target}), signal:control.signal});
    if (response.status === 401) { showLogin(true); throw new Error('Неверный пароль.'); }
    const value = await response.json();
    if (!response.ok) throw new Error(value.error || 'Ошибка Wi-Fi.');
    return value;
  } finally { clearTimeout(timer); }
}
function wifiDraw() {
  document.getElementById('wifi-current').textContent =
    'Сеть: ' + wifiState.ssid + (wifiState.ip ? ' · ' + wifiState.ip : '');
  for (const key of ['home', 'phone']) {
    const button = document.getElementById('wifi-' + key);
    button.disabled = wifiBusy || wifiState.busy || wifiState.active === key;
    button.classList.toggle('on', wifiState.active === key);
  }
  const links = document.getElementById('wifi-links');
  links.replaceChildren();
  for (const key of ['home', 'phone']) {
    const ip = wifiState.addresses[key];
    if (!ip) continue;
    const link = document.createElement('a');
    link.href = 'http://' + ip + '/';
    link.textContent = (key === 'home' ? 'Дом' : 'Телефон') + ': последний адрес ' + ip;
    link.style.color = '#b4d2ff';
    links.append(link, document.createElement('br'));
  }
}
async function wifiRefresh() {
  if (wifiPolling || wifiBusy || document.getElementById('panel').style.display === 'none') return;
  wifiPolling = true;
  try {
    const value = await wifiRequest('status');
    if (wifiBusy) return;
    wifiState = value;
    wifiDraw();
    document.getElementById('wifi-note').textContent = wifiState.message;
  } catch (error) {
    document.getElementById('wifi-note').textContent =
      'Связь с панелью недоступна. После смены Wi-Fi откройте её по адресу выбранной сети.';
  } finally { wifiPolling = false; }
}
async function wifiChoose(target) {
  wifiBusy = true;
  if (wifiState) wifiDraw();
  document.getElementById('wifi-note').textContent = 'Проверяем доступность выбранной сети…';
  try {
    const value = await wifiRequest('switch', target);
    if (value.accepted && wifiState) wifiState.busy = true;
    document.getElementById('wifi-note').textContent = value.message;
  } catch (error) {
    document.getElementById('wifi-note').textContent = error.message;
  } finally {
    wifiBusy = false;
    if (wifiState) wifiDraw();
  }
}
setTimeout(wifiRefresh, 800);
setInterval(wifiRefresh, 5000);
</script>
''' + '</body>', 1)

if __name__ == "__main__":
    if not PASSWORD:
        sys.exit("Не задана переменная окружения MIRROR_PASSWORD.")
    wake_up()  # привести зеркало к базовому состоянию после загрузки
    ThreadingHTTPServer(("0.0.0.0", PORT), Handler).serve_forever()