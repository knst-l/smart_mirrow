#!/usr/bin/env python3
# Управление адресной лентой WS2812B: отрезки на 33 и 32 светодиода.
# Режимы: white | sunrise | sunset | off
# Первые диоды обеих полос всегда погашены.
# Яркость белого режима — 40%, цветовых градиентов — около 55%.

import sys
from rpi_ws281x import PixelStrip, Color

# --- Настройки ленты ---
LED_STRIP_LENGTHS = (33, 32)  # длины отрезков в порядке передачи данных
LED_COUNT = sum(LED_STRIP_LENGTHS)
LED_PIN = 18           # BCM GPIO18, физ. пин 12 — зелёный (данные)
LED_FREQ_HZ = 800000
LED_DMA = 10
LED_INVERT = False
LED_CHANNEL = 0

BRIGHT_WHITE = 102     # яркость белого режима: 40% от 255
BRIGHT_GRADIENT = 140  # яркость цветовых режимов: около 55% от 255

# Первые диоды обеих полос не светятся (лента запаяна последовательно)
SKIP = {0, LED_STRIP_LENGTHS[0]}

# --- Градиенты (стоп-цвета, RGB) ---
# sunrise: градиент от тёмного янтарного к светлому персиковому.
SUNRISE_STOPS = [
    (40, 12, 0),
    (110, 35, 0),
    (170, 55, 0),
    (225, 95, 0),
    (255, 150, 40),
    (255, 200, 110),
    (255, 235, 195),
]
# sunset: градиент от фиолетового через розовый к оранжевому.
SUNSET_STOPS = [
    (70, 25, 100),     # фиолет
    (130, 35, 110),    # пурпур
    (200, 55, 95),     # малиново-розовый
    (235, 85, 80),     # коралл
    (250, 120, 65),    # розово-оранжевый
    (255, 150, 55),    # мандарин
]

MODES = {
    "white":   ("white", BRIGHT_WHITE),
    "sunrise": ("gradient", BRIGHT_GRADIENT),
    "sunset":  ("gradient", BRIGHT_GRADIENT),
    "off":     ("off", 0),
}

def gradient_color(stops, pos, n):
    """Цвет в позиции pos из n: плавная интерполяция между стопами."""
    if n <= 1:
        return stops[0]
    t = pos / (n - 1)
    seg = t * (len(stops) - 1)
    i = min(int(seg), len(stops) - 2)
    frac = seg - i
    r1, g1, b1 = stops[i]
    r2, g2, b2 = stops[i + 1]
    return (round(r1 + (r2 - r1) * frac),
            round(g1 + (g2 - g1) * frac),
            round(b1 + (b2 - b1) * frac))

def set_mode(name):
    kind, brightness = MODES[name]
    strip = PixelStrip(LED_COUNT, LED_PIN, LED_FREQ_HZ, LED_DMA,
                       LED_INVERT, brightness, LED_CHANNEL)
    strip.begin()

    for i in range(LED_COUNT):
        if i in SKIP:
            strip.setPixelColor(i, Color(0, 0, 0))
            continue
        if kind == "off":
            color = (0, 0, 0)
        elif kind == "white":
            color = (255, 255, 255)
        else:  # gradient
            stops = SUNRISE_STOPS if name == "sunrise" else SUNSET_STOPS
            if i < LED_STRIP_LENGTHS[0]:
                pos, length = i, LED_STRIP_LENGTHS[0]
            else:
                pos, length = i - LED_STRIP_LENGTHS[0], LED_STRIP_LENGTHS[1]
            color = gradient_color(stops, pos, length)
        strip.setPixelColor(i, Color(*color))
    strip.show()

def main():
    if len(sys.argv) != 2 or sys.argv[1] not in MODES:
        print("Использование: led.py white|sunrise|sunset|off", file=sys.stderr)
        sys.exit(1)
    set_mode(sys.argv[1])

if __name__ == "__main__":
    main()
