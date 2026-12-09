// Конфигурация информационного интерфейса умного зеркала на MagicMirror².
const config = {
    address: "0.0.0.0",
    port: 8080,
    basePath: "/",
    customCss: "config/custom.css",
    ipWhitelist: [],
    trustedProxies: [],

    useHttps: false,
    httpsPrivateKey: "",
    httpsCertificate: "",

    language: "ru",
    locale: "ru-RU",
    logLevel: ["INFO", "LOG", "WARN", "ERROR"],
    timeFormat: 24,
    units: "metric",

    modules: [
        {
            module: "alert"
        },

        // Часы — верхний левый угол
        {
            module: "clock",
            position: "top_left"
        },

        // Праздники России — 5 записей с плавным затуханием внизу
        {
            module: "calendar",
            header: "Праздники России",
            position: "top_left",
            config: {
                maximumEntries: 5,
                fade: true,
                fadePoint: 0.5,
                calendars: [
                    {
                        fetchInterval: 7 * 24 * 60 * 60 * 1000,
                        symbol: "calendar-check",
                        url: "https://www.officeholidays.com/ics/russia"
                    }
                ]
            }
        },

        // Текущая погода — верхний правый угол
        {
            module: "weather",
            position: "top_right",
            config: {
                weatherProvider: "openmeteo",
                location: "Irkutsk",
                lat: 52.2978,
                lon: 104.2964,
                type: "current"
            }
        },

        // Прогноз погоды
        {
            module: "weather",
            position: "top_right",
            header: "Прогноз",
            config: {
                weatherProvider: "openmeteo",
                location: "Irkutsk",
                lat: 52.2978,
                lon: 104.2964,
                type: "forecast",
                colored: true
            }
        },

        // Приветствие
        {
            module: "compliments",
            position: "bottom_bar",
            config: {
                compliments: {
                    morning: ["Доброе утро!"],
                    afternoon: ["Хорошего дня!"],
                    evening: ["Добрый вечер!"],
                    any: [
                        "Привет!",
                        "Ты справляешься!",
                        "Хороший день начинается с кофе"
                    ]
                }
            }
        },

        // Расписание ИРНИТУ
        {
            module: "MMM-IstuRaspisanie",
            position: "bottom_bar",
            header: "ЭВМб-23-1",
            config: {
                groupUrl: "https://www.istu.edu/raspisanie/grup/478620",
                groupName: "ЭВМб-23-1",
                updateInterval: 30 * 60 * 1000,
                staticMonday: true
            }
        },

        // Новости
        {
            module: "newsfeed",
            position: "bottom_bar",
            config: {
                feeds: [
                    {
                        title: "Новости",
                        url: "https://ria.ru/export/rss2/archive/index.xml"
                    }
                ],
                showSourceTitle: true,
                showPublishDate: true
            }
        }
    ]
};

if (typeof module !== "undefined") {
    module.exports = config;
}
