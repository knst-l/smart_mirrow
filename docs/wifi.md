### Домашний Wi-Fi и точка доступа телефона

Raspberry Pi хранит две сети в NetworkManager: домашнюю и точку доступа телефона. У обеих включено автоматическое подключение. Домашняя сеть имеет приоритет `0`, телефон — `-10`. Если при включении домашняя сеть недоступна, Raspberry Pi может подключиться к сохранённой раздаче телефона.

Приоритет выбирает профиль при установлении соединения. Появление домашней сети не разрывает уже работающее подключение к телефону. Для возвращения домой используется кнопка «Дом» в панели или выключение раздачи при доступном домашнем Wi-Fi. Отсутствие Интернета у работающего домашнего роутера само по себе не переключает зеркало на другую сеть. [Правила автоподключения NetworkManager](https://networkmanager.dev/docs/api/latest/settings-connection.html).

#### Сохранение сети телефона

1. Включение мобильного Интернета и точки доступа на телефоне. Сохранение постоянных названия сети и пароля.
2. Просмотр существующих профилей и приоритета домашней сети:

```bash
nmcli device status
nmcli connection show
nmcli -f connection.autoconnect,connection.autoconnect-priority connection show "HOME_PROFILE"
```

`HOME_PROFILE` заменяется названием домашнего профиля из списка.

3. Создание профиля телефона. Перед выполнением `PHONE_HOTSPOT` и `CHANGE_ME_PHONE_PASSWORD` заменяются названием и паролем своей точки доступа:

```bash
sudo nmcli connection add save yes type wifi ifname wlan0 \
    con-name mirror-phone ssid "PHONE_HOTSPOT" \
    connection.autoconnect yes connection.autoconnect-priority -10 \
    connection.permissions "" \
    wifi-sec.key-mgmt wpa-psk wifi-sec.psk "CHANGE_ME_PHONE_PASSWORD" \
    wifi-sec.psk-flags 0 ipv4.method auto ipv6.method auto
```

Команда сохраняет профиль. Активное домашнее соединение продолжает работать. При повторной настройке существующий `mirror-phone` редактируется через `nmcli connection modify`, чтобы не создавать дубликаты.

4. Проверка сохранённой сети:

```bash
nmcli -f connection.id,connection.autoconnect,connection.autoconnect-priority,802-11-wireless.ssid connection show mirror-phone
```

#### Подключение кнопок панели

UUID — идентификатор сохранённого профиля NetworkManager. У домашней сети и телефона он свой; значения видны в `nmcli connection show`.

1. Открытие общего файла настроек:

```bash
sudo nano /etc/mirror/mirror.env
```

2. Заполнение двух строк значениями из списка профилей:

```ini
MIRROR_WIFI_HOME_UUID=UUID_HOME_PROFILE
MIRROR_WIFI_PHONE_UUID=UUID_PHONE_PROFILE
```

Образец всех параметров находится в [mirror.env.example](https://github.com/knst-l/smart_mirrow/blob/configuration/config/control/mirror.env.example). Пароль панели задаётся строкой `MIRROR_PASSWORD`. Пароли Wi-Fi сохраняет NetworkManager; панель их не получает и не показывает.

3. Перезапуск панели и обработчика датчика:

```bash
sudo systemctl stop mirror-motion.service
sudo systemctl restart mirror-panel.service
sudo systemctl start mirror-motion.service
systemctl is-active mirror-panel.service mirror-motion.service
```

#### Работа панели

Кнопки «Дом» и «Телефон» выбирают соответствующий сохранённый профиль. Перед переключением панель проверяет наличие сети. Если подключение не удаётся, выполняется попытка восстановить предыдущее. Операция выполняется в отдельном потоке после отправки ответа браузеру.

Выбранное подключение остаётся активным. При смене сети панель может получить другой IP-адрес; последние известные адреса показаны под кнопками. Они сохраняются в `.wifi-addresses.json` в рабочей папке скриптов и обновляются при изменении адреса. При первом подключении адрес можно посмотреть среди клиентов точки доступа. Устройство, с которого открывается панель, должно иметь доступ к выбранной сети.

API Wi-Fi доступен по `POST /wifi-api` с тем же паролем панели. Для чтения передаётся `{"password":"PANEL_PASSWORD","action":"status"}`, для переключения — `{"password":"PANEL_PASSWORD","action":"switch","target":"home"}` или цель `phone`. Успешная постановка переключения в очередь возвращает `202`, повторный запрос во время работы — `409`.

#### Краткая проверка с возвратом

При работающем домашнем Wi-Fi и включённой точке доступа телефона доступен временный тест:

```bash
sudo nmcli device checkpoint --timeout 120 wlan0 -- nmcli --wait 45 connection up id mirror-phone ifname wlan0
```

Во время переключения SSH может отключиться. Если не подтверждать сохранение новой конфигурации, NetworkManager восстановит исходное подключение через 120 секунд. Это отдельная проверка; кнопки панели не используют такой таймер. [Описание checkpoint](https://networkmanager.dev/docs/api/latest/nmcli.html).

Для проверки автоматического подключения домашний Wi-Fi временно делают недоступным при включённой раздаче телефона. Для демонстрации точка доступа включается перед запуском зеркала.
