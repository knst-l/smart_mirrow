#!/bin/sh
# Включение вертикального экрана, ожидание MagicMirror и запуск браузера.
wlr-randr --output HDMI-A-1 --on --transform 90 || exit 1
ready=0
for attempt in $(seq 1 60); do
    if curl -fsS -o /dev/null http://127.0.0.1:8080/; then
        ready=1
        break
    fi
    sleep 2
done
[ "$ready" -eq 1 ] || exit 1
exec chromium --kiosk --disable-infobars --noerrdialogs --disable-features=Translate --no-first-run --no-default-browser-check --password-store=basic http://localhost:8080/
