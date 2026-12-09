// Клиентская часть модуля: отображение расписания в интерфейсе MagicMirror².
Module.register("MMM-IstuRaspisanie", {
    defaults: {
        groupUrl: "https://www.istu.edu/raspisanie/grup/478620",
        groupName: "ЭВМб-23-1",
        updateInterval: 30 * 60 * 1000,
        rerenderInterval: 60 * 1000,
        staticMonday: true
    },

    start: function () {
        this.days = null;
        this.error = null;
        this.updated = null;
        this.parity = "";
        this.updateTimer = null;

        this.sendSocketNotification("RASPISANIE_CONFIG", {
            url: this.config.groupUrl,
            group: this.config.groupName,
            updateInterval: this.config.updateInterval
        });

        this.updateTimer = setInterval(() => this.updateDom(), this.config.rerenderInterval);
    },

    getStyles: function () {
        return ["MMM-IstuRaspisanie.css"];
    },

    socketNotificationReceived: function (notification, payload) {
        if (notification === "RASPISANIE_DATA") {
            this.days = payload.days || [];
            this.parity = payload.parity || "";
            this.updated = payload.updated || "";
            this.error = null;
            this.updateDom(300);
        } else if (notification === "RASPISANIE_ERROR") {
            this.error = typeof payload === "string" ? payload : "Неизвестная ошибка";
            this.updateDom(300);
        }
    },

    getDom: function () {
        const wrap = document.createElement("div");
        wrap.className = "MMM-IstuRaspisanie";

        if (this.error) {
            const error = document.createElement("div");
            error.className = "rasp-error";
            error.textContent = "Не удалось обновить расписание: " + this.error;
            wrap.appendChild(error);
            return wrap;
        }

        if (!this.days) {
            wrap.textContent = "Загружаю расписание…";
            return wrap;
        }

        const now = new Date();
        const nowMinutes = now.getHours() * 60 + now.getMinutes();

        const dayGrid = document.createElement("div");
        dayGrid.className = "rasp-day-grid";

        this.days.forEach((day) => {
            const dayBox = document.createElement("section");
            dayBox.className = "rasp-day";

            const heading = document.createElement("div");
            heading.className = "rasp-day-title";
            heading.textContent = day.label;
            dayBox.appendChild(heading);

            const isMonday = String(day.date || "").match(/-\d\d-\d\d$/) && new Date(day.date + "T12:00:00").getDay() === 1;
            if (this.config.staticMonday && isMonday) {
                day.known = true;
                day.lessons = [{
                    title: "Модификация виртуального музея вычислительной техники (наполнение экспонатами, QR-коды, озвучивание, зал фотогалереи)",
                    type: "проект",
                    teacher: "Дорофеев А.С.",
                    time: ""
                }];
            }

            if (!day.known) {
                const message = document.createElement("div");
                message.className = "rasp-free rasp-not-published";
                message.textContent = "Расписание ещё не опубликовано";
                dayBox.appendChild(message);
            } else if (!day.lessons || day.lessons.length === 0) {
                const message = document.createElement("div");
                message.className = "rasp-free";
                message.textContent = "Пар нет — свободный день";
                dayBox.appendChild(message);
            } else {
                day.lessons.forEach((lesson) => {
                    const row = document.createElement("div");
                    row.className = "rasp-lesson";

                    const timeParts = String(lesson.time || "").split(":").map(Number);
                    if (day.isToday && timeParts.length === 2 &&
                        timeParts[0] * 60 + timeParts[1] < nowMinutes) {
                        row.classList.add("rasp-past");
                    }

                    const time = document.createElement("span");
                    time.className = "rasp-time";
                    time.textContent = lesson.time || "";
                    if (lesson.time) row.appendChild(time);

                    const body = document.createElement("div");
                    body.className = "rasp-body";

                    const title = document.createElement("div");
                    title.className = "rasp-lesson-title";
                    title.textContent = lesson.title || "Занятие";
                    body.appendChild(title);

                    const details = [
                        lesson.type,
                        lesson.teacher,
                        lesson.room,
                        lesson.sub
                    ].filter(Boolean);

                    if (details.length) {
                        const meta = document.createElement("div");
                        meta.className = "rasp-meta";
                        meta.textContent = details.join(" · ");
                        body.appendChild(meta);
                    }

                    row.appendChild(body);
                    dayBox.appendChild(row);
                });
            }

            dayGrid.appendChild(dayBox);
        });

        wrap.appendChild(dayGrid);

        const footer = document.createElement("div");
        footer.className = "rasp-footer";
        const footerParts = [];
        if (this.parity) footerParts.push("Неделя: " + this.parity);
        if (this.updated) footerParts.push("Обновлено: " + this.updated);
        footer.textContent = footerParts.join(" · ");
        wrap.appendChild(footer);

        return wrap;
    },

    suspend: function () {
        if (this.updateTimer) clearInterval(this.updateTimer);
    }
});
