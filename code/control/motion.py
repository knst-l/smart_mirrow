#!/usr/bin/env python3
# Наблюдатель движения HC-SR505 (GPIO17).
# Пароль панели задаётся переменной MIRROR_PASSWORD.
# Запуск: motion.py [таймаут_сек]
#   30  — быстрый тест
#   180 — рабочий режим (3 минуты)
# Логика: движение обновляет метку времени; тишина дольше таймаута -> сон.

import json
import os
import sys
import time
import urllib.request

PIN = 17
PASSWORD = os.environ.get("MIRROR_PASSWORD", "")
API = "http://127.0.0.1/api"
TIMEOUT = float(sys.argv[1]) if len(sys.argv) > 1 else 180.0
POLL = 2.0  # период опроса датчика, сек

if not PASSWORD:
    sys.exit("Не задана переменная окружения MIRROR_PASSWORD.")

from gpiozero import Button

pir = Button(PIN, pull_up=False)

def api(action):
    req = urllib.request.Request(
        API,
        data=json.dumps({"password": PASSWORD, "action": action}).encode(),
        headers={"Content-Type": "application/json"})
    try:
        urllib.request.urlopen(req, timeout=5).read()
    except Exception as e:
        print("API error:", e)

# При старте считаем зеркало бодрствующим (панель сама приходит к базе)
awake = True
last_motion = time.time()
print(f"старт: таймаут {TIMEOUT:.0f} с, опрос каждые {POLL:.0f} с")

while True:
    if pir.is_active:
        last_motion = time.time()
        if not awake:
            print("движение -> пробуждение")
            api("screen_on")   # экран включится, лента станет белой 40%
            awake = True
    elif awake and time.time() - last_motion >= TIMEOUT:
        print("нет движения -> сон")
        api("auto_sleep")      # экран гаснет + лента выключается
        awake = False
    time.sleep(POLL)
