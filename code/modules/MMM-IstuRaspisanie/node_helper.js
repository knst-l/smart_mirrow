// Серверная часть модуля: загрузка и разбор расписания с сайта ИРНИТУ.
const NodeHelper = require("node_helper");
const https = require("https");

// Соответствие HTML-классов текстовой отметке чётности недели на сайте ИРНИТУ.
// В используемой разметке week-odd и week-even сопоставляются наоборот.
const WEEK_CLASS_SWAPPED = true;

const MONTHS = {
    "января": 0, "февраля": 1, "марта": 2, "апреля": 3,
    "мая": 4, "июня": 5, "июля": 6, "августа": 7,
    "сентября": 8, "октября": 9, "ноября": 10, "декабря": 11
};

const MONTH_GEN = [
    "января", "февраля", "марта", "апреля", "мая", "июня",
    "июля", "августа", "сентября", "октября", "ноября", "декабря"
];

const WEEKDAYS = [
    "воскресенье", "понедельник", "вторник", "среда",
    "четверг", "пятница", "суббота"
];

function pad2(value) {
    return String(value).padStart(2, "0");
}

function dateKey(date) {
    return date.getFullYear() + "-" + pad2(date.getMonth() + 1) + "-" + pad2(date.getDate());
}

function mondayOf(date) {
    const result = new Date(date.getFullYear(), date.getMonth(), date.getDate());
    const day = result.getDay() || 7;
    result.setDate(result.getDate() - day + 1);
    return result;
}

function weekKey(date) {
    return dateKey(mondayOf(date));
}

function sameDate(a, b) {
    return a.getFullYear() === b.getFullYear() &&
        a.getMonth() === b.getMonth() &&
        a.getDate() === b.getDate();
}

function formatRuDate(date) {
    return pad2(date.getDate()) + "." + pad2(date.getMonth() + 1) + "." + date.getFullYear();
}

function fetchPage(url) {
    return new Promise((resolve, reject) => {
        const request = https.get(url, {
            headers: {
                "User-Agent": "Mozilla/5.0 (X11; Linux arm64) AppleWebKit/537.36 Chrome/120 Safari/537.36",
                "Accept": "text/html,application/xhtml+xml",
                "Accept-Language": "ru-RU,ru;q=0.9,en;q=0.8"
            }
        }, (response) => {
            if (response.statusCode >= 300 && response.statusCode < 400 && response.headers.location) {
                response.resume();
                fetchPage(new URL(response.headers.location, url).href).then(resolve, reject);
                return;
            }

            if (response.statusCode !== 200) {
                response.resume();
                reject(new Error("HTTP " + response.statusCode + " при запросе " + url));
                return;
            }

            let data = "";
            response.setEncoding("utf8");
            response.on("data", chunk => data += chunk);
            response.on("end", () => resolve(data));
        });

        request.on("error", reject);
        request.setTimeout(25000, () => request.destroy(new Error("Таймаут загрузки " + url)));
    });
}

function decodeEntities(value) {
    return value
        .replace(/&nbsp;|&#160;|&#xA0;/gi, " ")
        .replace(/&amp;/gi, "&")
        .replace(/&quot;/gi, '"')
        .replace(/&#39;|&apos;/gi, "'")
        .replace(/&mdash;/gi, "—")
        .replace(/&ndash;/gi, "–")
        .replace(/&laquo;/gi, "«")
        .replace(/&raquo;/gi, "»")
        .replace(/&#(\d+);/g, (_, n) => String.fromCharCode(Number(n)))
        .replace(/&#x([0-9a-f]+);/gi, (_, n) => String.fromCharCode(parseInt(n, 16)));
}

function stripNoise(html) {
    return html
        .replace(/<script[\s\S]*?<\/script>/gi, "")
        .replace(/<style[\s\S]*?<\/style>/gi, "")
        .replace(/<!--[\s\S]*?-->/g, "");
}

// Заменяет каждый тег пробелами той же длины: текст сохраняет позицию.
function tagsToSpaces(html) {
    return html.replace(/<[^>]+>/g, (m) => " ".repeat(m.length));
}

function htmlToText(html) {
    return decodeEntities(
        html
            .replace(/<br\s*\/?>/gi, "\n")
            .replace(/<\/(?:div|p|li|h[1-6]|section|article|tr|td|th)>/gi, "\n")
            .replace(/<[^>]+>/g, "\n")
    )
        .replace(/\r/g, "")
        .split("\n")
        .map(line => line.replace(/\s+/g, " ").trim())
        .filter(Boolean)
        .join("\n");
}

function monthNumber(word) {
    const w = word.toLowerCase();
    if (MONTHS[w] !== undefined) return MONTHS[w];
    for (const key of Object.keys(MONTHS)) {
        if (key.slice(0, 3) === w.slice(0, 3)) return MONTHS[key];
    }
    return undefined;
}

// Ищет заголовки дней ("Понедельник, 23 ноября"). Индексы совпадают с
// cleaned, потому что tagsToSpaces сохраняет длину строки.
function collectDayMarks(cleaned, start, end) {
    const flat = tagsToSpaces(cleaned);
    const re = /(Понедельник|Вторник|Среда|Четверг|Пятница|Суббота|Воскресенье)[\s,;:.]*?(\d{1,2})(?:\s*([а-яё]{3,9}))?/g;

    const marks = [];
    let match;
    while ((match = re.exec(flat)) !== null) {
        marks.push({
            index: match.index,
            num: Number(match[2]),
            monthWord: match[3] ? match[3].toLowerCase() : ""
        });
    }
    if (!marks.length) return [];

    const dated = [];
    for (const mark of marks) {
        const monthIdx = mark.monthWord ? monthNumber(mark.monthWord) : undefined;
        if (monthIdx === undefined) continue;

        let date = new Date(start.getFullYear(), monthIdx, mark.num);
        if (date.getTime() < start.getTime() - 5 * 86400000) {
            date = new Date(start.getFullYear() + 1, monthIdx, mark.num);
        }
        if (date < start || date > end) continue;

        dated.push({ index: mark.index, date, key: dateKey(date) });
    }

    if (dated.length) {
        const seen = new Set();
        const unique = dated.filter(mark => {
            if (seen.has(mark.key)) return false;
            seen.add(mark.key);
            return true;
        });
        unique.sort((a, b) => a.index - b.index);
        return unique;
    }

    // Запасной путь: заголовки без месяцев — по порядку дней от понедельника.
    const order = ["Понедельник", "Вторник", "Среда", "Четверг", "Пятница", "Суббота"];
    const seq = [];
    for (let i = 0; i < order.length; i++) {
        const idx = flat.indexOf(order[i]);
        if (idx < 0) continue;
        const date = new Date(start);
        date.setDate(start.getDate() + i);
        if (date > end) continue;
        seq.push({ index: idx, date, key: dateKey(date) });
    }
    seq.sort((a, b) => a.index - b.index);
    return seq;
}

// Все карточки занятий (schcls-card) во фрагменте с их границами.
function findCards(html) {
    const cards = [];
    const cardRe = /<div\b[^>]*class="[^"]*schcls-card[^"]*"[^>]*>/gi;
    let match;

    while ((match = cardRe.exec(html)) !== null) {
        const start = match.index;
        const tagRe = /<div\b|<\/div>/gi;
        tagRe.lastIndex = start;
        let depth = 0;
        let token;
        let end = -1;

        while ((token = tagRe.exec(html)) !== null) {
            if (token[0] === "<div") {
                depth++;
            } else {
                depth--;
                if (depth === 0) {
                    end = token.index + token[0].length;
                    break;
                }
            }
        }

        if (end < 0) break;

        cards.push({ start, end, html: html.slice(start, end) });
        cardRe.lastIndex = end;
    }

    return cards;
}

// Диапазоны всех div с классом week-odd / week-even.
function weekRanges(html) {
    const ranges = [];
    const openRe = /<div\b[^>]*class="[^"]*\bweek-(odd|even)\b[^"]*"[^>]*>/gi;
    let match;

    while ((match = openRe.exec(html)) !== null) {
        const start = match.index;
        const tagRe = /<div\b|<\/div>/gi;
        tagRe.lastIndex = start + match[0].length;
        let depth = 1;
        let token;
        let end = html.length;

        while ((token = tagRe.exec(html)) !== null) {
            if (token[0] === "<div") {
                depth++;
            } else {
                depth--;
                if (depth === 0) {
                    end = token.index + token[0].length;
                    break;
                }
            }
        }

        ranges.push({ start, end, cls: "week-" + match[1] });
        openRe.lastIndex = start + match[0].length;
    }

    return ranges;
}

// Внутренний недельный div, в который попадает позиция карточки.
function innermostWeekClass(ranges, position) {
    let best = null;
    for (const range of ranges) {
        if (position > range.start && position < range.end) {
            if (!best || range.end - range.start < best.end - best.start) {
                best = range;
            }
        }
    }
    return best ? best.cls : "";
}

function tagText(cardHtml, marker) {
    const re = new RegExp(
        'class="[^"]*' + marker + '[^"]*"[^>]*>([\\s\\S]*?)</div>', "i"
    );
    const match = re.exec(cardHtml);
    if (!match) return "";
    return decodeEntities(match[1].replace(/<[^>]+>/g, " "))
        .replace(/\s+/g, " ")
        .trim();
}

function parseCard(cardHtml) {
    const title = tagText(cardHtml, "schcls-item-name");
    if (!title) return null;

    const type = tagText(cardHtml, "schcls-item-distype");
    const teacher = tagText(cardHtml, "schcls-item-prepod");
    const room = tagText(cardHtml, "schcls-item-aud");

    const cardText = decodeEntities(
        cardHtml.replace(/<[^>]+>/g, " ")
    ).replace(/\s+/g, " ").trim();

    const subMatch = cardText.match(/подгруппа\s*(\d+)/i);

    return {
        time: "",
        title,
        type,
        teacher,
        room,
        sub: subMatch ? "подгруппа " + subMatch[1] : ""
    };
}

// Разбор одного дня. Каждой карточке назначаются:
//   время — ближайшая метка 'time' перед ней;
//   неделя — ближайший объемлющий div week-odd/week-even.
// Карточки вне недельной разметки считаются активными.
function parseDaySlice(dayHtml, wantedClass, dayLabel) {
    const timeMarks = [];
    const timeRe = /['"]time['"]\s*:\s*['"](\d{1,2}:\d{2})['"]/g;
    let match;

    while ((match = timeRe.exec(dayHtml)) !== null) {
        timeMarks.push({ index: match.index, time: match[1] });
    }

    if (!timeMarks.length) {
        console.log("[MMM-IstuRaspisanie]   " + dayLabel +
            ": метки 'time' не найдены — время пар будет пустым");
    }

    const ranges = weekRanges(dayHtml);
    const lessons = [];

    for (const card of findCards(dayHtml)) {
        const lesson = parseCard(card.html);
        if (!lesson) continue;

        let time = "";
        for (const mark of timeMarks) {
            if (mark.index < card.start) time = mark.time;
        }
        lesson.time = time;

        const cls = innermostWeekClass(ranges, card.start);

        let keep;
        if (!wantedClass) {
            keep = true;
        } else if (!cls) {
            keep = true;
        } else {
            keep = cls === wantedClass;
        }

        console.log("[MMM-IstuRaspisanie]   " + dayLabel + " " + (time || "--:--") +
            " " + (keep ? "[+]" : "[-]") + " [" + (cls || "без недели") + "] " +
            lesson.title + (lesson.sub ? ", " + lesson.sub : ""));

        if (keep && !/^подгруппа\s*2$/i.test(lesson.sub)) {
            lessons.push(lesson);
        }
    }

    return lessons;
}

function parseSchedule(html) {
    const cleaned = stripNoise(html);
    const text = htmlToText(cleaned);

    const startMatch = text.match(/Начало действия:\s*(\d{2})\.(\d{2})\.(\d{4})/i);
    const endMatch = text.match(/Окончание действия:\s*(\d{2})\.(\d{2})\.(\d{4})/i);
    const parityFlat = tagsToSpaces(cleaned).match(/Показана неделя:\s*([а-яё]+)/i);

    if (!startMatch || !endMatch) {
        throw new Error("На странице не найдены даты действия расписания.");
    }

    const start = new Date(Number(startMatch[3]), Number(startMatch[2]) - 1, Number(startMatch[1]));
    const end = new Date(Number(endMatch[3]), Number(endMatch[2]) - 1, Number(endMatch[1]));

    const parityWord = parityFlat ? parityFlat[1].toLowerCase() : "";
    const parityNorm = parityWord.replace(/ё/g, "е");

    let wantedClass = parityNorm.startsWith("нечет")
        ? "week-odd"
        : parityNorm.startsWith("чет") ? "week-even" : "";

    if (wantedClass && WEEK_CLASS_SWAPPED) {
        wantedClass = wantedClass === "week-odd" ? "week-even" : "week-odd";
    }

    if (!wantedClass) {
        console.log("[MMM-IstuRaspisanie] Чётность недели не распознана (" +
            (parityFlat ? parityFlat[0] : "надпись не найдена") +
            ") — фильтр недели отключён.");
    } else {
        console.log("[MMM-IstuRaspisanie] Сайт сообщает: \"" + parityWord +
            "\", фильтр недели: " + wantedClass +
            (WEEK_CLASS_SWAPPED ? " (перевёрнут переключателем)" : ""));
    }

    const dayMarks = collectDayMarks(cleaned, start, end);
    if (!dayMarks.length) {
        throw new Error("Не найдены дни недели в расписании.");
    }

    const days = {};

    for (let i = 0; i < dayMarks.length; i++) {
        const slice = cleaned.slice(
            dayMarks[i].index,
            i + 1 < dayMarks.length ? dayMarks[i + 1].index : cleaned.length
        );
        const date = dayMarks[i].date;
        const label = WEEKDAYS[date.getDay()].slice(0, 2) + " " +
            pad2(date.getDate()) + "." + pad2(date.getMonth() + 1);

        const lessons = parseDaySlice(slice, wantedClass, label);
        lessons.sort((a, b) => {
            const ta = /^\d{1,2}:\d{2}$/.test(a.time) ? timeToMinutes(a.time) : 24 * 60;
            const tb = /^\d{1,2}:\d{2}$/.test(b.time) ? timeToMinutes(b.time) : 24 * 60;
            return ta - tb;
        });
        days[dateKey(date)] = { date, lessons };
    }

    return { start, end, parity: parityWord, days };
}

function timeToMinutes(time) {
    const [h, m] = String(time).split(":").map(Number);
    return h * 60 + m;
}

// В субботу и воскресенье показываются понедельник и вторник следующей недели.
function computeTargets(now) {
    const today = new Date(now.getFullYear(), now.getMonth(), now.getDate());
    const weekday = today.getDay();

    if (weekday === 6 || weekday === 0) {
        const daysUntilMonday = weekday === 6 ? 2 : 1;
        const monday = new Date(today);
        monday.setDate(monday.getDate() + daysUntilMonday);
        const tuesday = new Date(monday);
        tuesday.setDate(tuesday.getDate() + 1);
        return [monday, tuesday];
    }

    const tomorrow = new Date(today);
    tomorrow.setDate(tomorrow.getDate() + 1);
    return [today, tomorrow];
}

module.exports = NodeHelper.create({
    start: function () {
        this.baseUrl = "";
        this.groupName = "ЭВМб-23-1";
        this.updateInterval = 30 * 60 * 1000;
        this.timer = null;
        this.weeks = new Map();
        this.isUpdating = false;
    },

    socketNotificationReceived: function (notification, payload) {
        if (notification !== "RASPISANIE_CONFIG") return;

        this.baseUrl = String(payload.url || "").replace(/\/+$/, "");
        this.groupName = payload.group || "ЭВМб-23-1";
        this.updateInterval = Number(payload.updateInterval) || 30 * 60 * 1000;

        this.doUpdate();

        if (this.timer) clearInterval(this.timer);
        this.timer = setInterval(() => this.doUpdate(), this.updateInterval);
    },

    buildWeekUrl: function (date) {
        return this.baseUrl + "/" + formatRuDate(mondayOf(date)) + "/";
    },

    findDay: function (date) {
        const week = this.weeks.get(weekKey(date));
        if (!week) return null;
        return week.days[dateKey(date)] || null;
    },

    doUpdate: async function () {
        if (this.isUpdating) return;
        this.isUpdating = true;

        try {
            const targets = computeTargets(new Date());
            const requiredWeeks = new Map();

            targets.forEach(date => {
                requiredWeeks.set(dateKey(mondayOf(date)), mondayOf(date));
            });

            for (const [key, monday] of requiredWeeks.entries()) {
                const url = this.buildWeekUrl(monday);
                const html = await fetchPage(url);
                const week = parseSchedule(html);

                if (!sameDate(week.start, monday)) {
                    throw new Error(
                        "Сайт вернул неделю с " + formatRuDate(week.start) +
                        " вместо " + formatRuDate(monday) + ". URL: " + url
                    );
                }

                this.weeks.set(key, week);
                console.log("[MMM-IstuRaspisanie] Загружена неделя " +
                    formatRuDate(week.start) + " — " + formatRuDate(week.end) +
                    ", " + Object.keys(week.days).length + " дней, неделя " + (week.parity || "?"));
            }

            const today = new Date();
            const days = targets.map(date => {
                const found = this.findDay(date);
                const isToday = sameDate(date, today);
                const tomorrow = new Date(today.getFullYear(), today.getMonth(), today.getDate() + 1);
                const isTomorrow = sameDate(date, tomorrow);

                let label;
                if (isToday) {
                    label = "Сегодня, " + date.getDate() + " " + MONTH_GEN[date.getMonth()];
                } else if (isTomorrow) {
                    label = "Завтра, " + date.getDate() + " " + MONTH_GEN[date.getMonth()];
                } else {
                    const weekdayName = WEEKDAYS[date.getDay()];
                    label = weekdayName.charAt(0).toUpperCase() + weekdayName.slice(1) +
                        ", " + date.getDate() + " " + MONTH_GEN[date.getMonth()];
                }

                return {
                    label,
                    date: dateKey(date),
                    isToday,
                    known: !!found,
                    lessons: found ? found.lessons : []
                };
            });

            const firstWeek = this.weeks.get(weekKey(targets[0]));
            this.sendSocketNotification("RASPISANIE_DATA", {
                days,
                parity: firstWeek ? firstWeek.parity : "",
                updated: new Date().toLocaleTimeString("ru-RU", { hour: "2-digit", minute: "2-digit" })
            });
        } catch (error) {
            console.error("[MMM-IstuRaspisanie] Ошибка:", error.stack || error);
            this.sendSocketNotification("RASPISANIE_ERROR", error.message || String(error));
        } finally {
            this.isUpdating = false;
        }
    },

    stop: function () {
        if (this.timer) clearInterval(this.timer);
    }
});
