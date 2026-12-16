### Системные настройки Raspberry Pi

Файлы `config/` хранятся в ветке `configuration`. Перед выполнением команд установки — получение этой папки в локальную копию репозитория:

```bash
git fetch origin configuration
git restore --source=FETCH_HEAD -- config
```

Для работы зеркала настроены оформление загрузки, запуск браузера в графической сессии, вертикальная ориентация экрана и обслуживание microSD. Графический интерфейс использует Wayland с композитором labwc.

#### Файлы настроек

| Файл в репозитории | Назначение | Размещение на Raspberry Pi |
| --- | --- | --- |
| [config/boot/cmdline.extra.example](https://github.com/knst-l/smart_mirrow/blob/configuration/config/boot/cmdline.extra.example) | Параметры скрытия обычных загрузочных сообщений и включения заставки | Дополнение к единственной строке `/boot/firmware/cmdline.txt` |
| [config/boot/config.txt.extra.example](https://github.com/knst-l/smart_mirrow/blob/configuration/config/boot/config.txt.extra.example) | Отключение радужной заставки firmware | Дополнение к `/boot/firmware/config.txt` |
| [config/plymouth/mirrorblack.plymouth](https://github.com/knst-l/smart_mirrow/blob/configuration/config/plymouth/mirrorblack.plymouth) | Описание темы загрузки `mirrorblack` | `/usr/share/plymouth/themes/mirrorblack/mirrorblack.plymouth` |
| [config/plymouth/mirrorblack.script](https://github.com/knst-l/smart_mirrow/blob/configuration/config/plymouth/mirrorblack.script) | Чёрный фон загрузочной заставки | `/usr/share/plymouth/themes/mirrorblack/mirrorblack.script` |
| [config/labwc/autostart](https://github.com/knst-l/smart_mirrow/blob/configuration/config/labwc/autostart) | Поворот изображения и запуск Chromium с интерфейсом зеркала | `~/.config/labwc/autostart` |
| [code/control/mirror-kiosk.sh](../code/control/mirror-kiosk.sh) | Включение экрана, ожидание сервера и запуск браузера | `/home/pi/mirror-scripts/mirror-kiosk.sh` |
| [config/labwc/rc.xml](https://github.com/knst-l/smart_mirrow/blob/configuration/config/labwc/rc.xml) | Отключение автоматического включения вновь обнаруженных выходов | Дополнение к `~/.config/labwc/rc.xml` |
| [config/labwc/environment.example](https://github.com/knst-l/smart_mirrow/blob/configuration/config/labwc/environment.example) | Настройка графического вывода после сна | Дополнение к `~/.config/labwc/environment` |
| [config/systemd/magicmirror.service](https://github.com/knst-l/smart_mirrow/blob/configuration/config/systemd/magicmirror.service) | Автозапуск сервера MagicMirror | `/etc/systemd/system/magicmirror.service` |
| [config/journald/size.conf](https://github.com/knst-l/smart_mirrow/blob/configuration/config/journald/size.conf) | Ограничение объёма и срока хранения системного журнала | `/etc/systemd/journald.conf.d/size.conf` |
| [config/storage/fstab.tmpfs.example](https://github.com/knst-l/smart_mirrow/blob/configuration/config/storage/fstab.tmpfs.example) | Запись для размещения `/tmp` в tmpfs | Строка в `/etc/fstab` |
| [code/maintenance/sd-clean](../code/maintenance/sd-clean) | Еженедельная очистка кэша пакетов и старых журналов | `/etc/cron.weekly/sd-clean` |

Службы панели и датчика находятся в `config/systemd`. Их назначение и установка описаны в разделе [управления экраном и подсветкой](../code/control/README.md).

#### Оформление загрузки

Для загрузки зеркала настроена тема Plymouth `mirrorblack` с однотонным чёрным фоном. Отключены радужная заставка firmware и текстовый курсор, скрыты обычные загрузочные сообщения. После запуска графической сессии на экране открывается интерфейс MagicMirror².

1. Добавление недостающих параметров из `config/boot/cmdline.extra.example` в существующую строку `/boot/firmware/cmdline.txt`. Сохранение остальных параметров, включая параметры корневого раздела. Все параметры остаются в одной строке, через пробел.
2. Добавление `disable_splash=1` из `config/boot/config.txt.extra.example` в общую секцию `/boot/firmware/config.txt`. Сохранение остальных настроек системы. Оба файла в `config/boot` содержат только дополнения к установленной конфигурации.
3. Размещение двух файлов темы. Команды выполняются из корня репозитория:

```bash
sudo install -d -m 755 /usr/share/plymouth/themes/mirrorblack
sudo install -m 644 config/plymouth/mirrorblack.plymouth /usr/share/plymouth/themes/mirrorblack/mirrorblack.plymouth
sudo install -m 644 config/plymouth/mirrorblack.script /usr/share/plymouth/themes/mirrorblack/mirrorblack.script
```

4. Выбор темы и пересборка initramfs с помощью параметра `-R`:

```bash
sudo plymouth-set-default-theme mirrorblack -R
```

5. Просмотр выбранной темы и применение оформления при следующем запуске Raspberry Pi:

```bash
plymouth-set-default-theme
```

Название выбранной темы — `mirrorblack`. Описание формата темы приведено в [исходниках Debian](https://sources.debian.org/src/desktop-base/10.0.2/lines-theme/plymouth/lines.plymouth), а выбор темы и параметр `-R` — в [руководстве plymouth-set-default-theme](https://manpages.debian.org/trixie/plymouth/plymouth-set-default-theme.1.en.html).

#### Графический автозапуск

В автозапуске labwc запускается `mirror-kiosk.sh`. Скрипт явно включает `HDMI-A-1`, поворачивает его на 90 градусов, ожидает готовности `http://127.0.0.1:8080/` до двух минут и запускает Chromium в режиме киоска.

MagicMirror² обслуживает информационный интерфейс на порту 8080, а браузер отображает его на экране устройства. Файл автозапуска отвечает за браузер и ориентацию изображения.

1. Создание пользовательской папки настроек labwc:

```bash
sudo apt install -y wlr-randr chromium curl
mkdir -p ~/.config/labwc /home/pi/.local/state /home/pi/mirror-scripts
install -m 755 code/control/mirror-kiosk.sh /home/pi/mirror-scripts/mirror-kiosk.sh
```

2. Добавление строк поворота и запуска браузера из `config/labwc/autostart` в `~/.config/labwc/autostart`. Сохранение остальных нужных записей установленной системы.
3. Добавление `<autoEnableOutputs>no</autoEnableOutputs>` внутрь `<core>` пользовательского `rc.xml` по [образцу](https://github.com/knst-l/smart_mirrow/blob/configuration/config/labwc/rc.xml). При наличии других настроек они сохраняются. Явное включение выхода в `mirror-kiosk.sh` обеспечивает запуск изображения при таком значении.
4. Добавление строки `WLR_DRM_FORCE_LIBLIFTOFF=0` в пользовательский `environment` по [образцу](https://github.com/knst-l/smart_mirrow/blob/configuration/config/labwc/environment.example), с сохранением настроек клавиатуры и других переменных.
5. Отключение строки `/usr/bin/kanshi &` в `/etc/xdg/labwc/autostart` комментарием `#`. В этой конфигурации выбором состояния и поворота выхода управляют скрипты зеркала.
6. Применение графических настроек после нового входа в сессию или перезагрузки. Выбор DRM-интерфейса через `WLR_DRM_FORCE_LIBLIFTOFF` требует нового запуска labwc.

Обход `WLR_DRM_FORCE_LIBLIFTOFF=0` использован после отказов возврата экрана из сна с ошибками `Swapchain ... failed test` и `drmCrtcGetSequence: Invalid argument`. После изменения и перезагрузки работа сна и пробуждения восстановилась. Аналогичный обход описан в [документации Conductor-Desktop для Raspberry Pi](https://docs.conductor-mcp.io/platforms/linux/raspberry-pi/#never-let-the-display-sleep).

#### Автозапуск сервера MagicMirror

В рабочей установке MagicMirror расположен в `/home/pi/MagicMirror` и запускается как сервер; интерфейс отображает отдельный браузер. Служба использует установленный Node.js с поддержкой `node --run` и зависимости MagicMirror, установленные в его папке.

1. Копирование службы и включение автозапуска:

```bash
sudo install -m 644 config/systemd/magicmirror.service /etc/systemd/system/magicmirror.service
sudo systemctl daemon-reload
sudo systemctl enable --now magicmirror.service
```

2. Просмотр состояния и журнала:

```bash
systemctl status magicmirror.service --no-pager
journalctl -u magicmirror.service -n 50 --no-pager
```

#### Сети Wi-Fi

Домашняя сеть и раздача телефона сохраняются в NetworkManager. Их приоритеты, настройка кнопок панели и проверка переключения описаны в [инструкции Wi-Fi](wifi.md).

#### Ограничение системного журнала

В конфигурации journald заданы `SystemMaxUse=50M` и `MaxRetentionSec=7day`: целевой предел объёма журнала 50 МБ и срок хранения семь дней.

1. Создание папки конфигурации и копирование файла. Команды выполняются из корня репозитория:

```bash
sudo install -d -m 755 /etc/systemd/journald.conf.d
sudo install -m 644 config/journald/size.conf /etc/systemd/journald.conf.d/size.conf
```

2. Перезапуск службы для применения настроек:

```bash
sudo systemctl restart systemd-journald
```

#### Временные файлы в tmpfs

Для `/tmp` используется tmpfs с пределом 100 МБ. Это временное хранилище в оперативной памяти: его содержимое не сохраняется после перезагрузки. Программы и конфигурации проекта находятся вне `/tmp`.

1. Открытие `/etc/fstab` для редактирования:

```bash
sudo nano /etc/fstab
```

2. Добавление или обновление записи `/tmp` по образцу `config/storage/fstab.tmpfs.example`. Сохранение остальных записей `/etc/fstab`.
3. Перечитывание конфигурации systemd:

```bash
sudo systemctl daemon-reload
```

4. Применение настройки при следующем запуске системы и просмотр параметров `/tmp`:

```bash
df -h /tmp
```

Файл `fstab.tmpfs.example` содержит одну запись для `/tmp` и используется как дополнение к существующему `/etc/fstab`.

#### Еженедельная очистка

Скрипт `sd-clean` выполняет три действия: очищает кэш скачанных пакетов, вызывает очистку архивных журналов до заданного объёма и удаляет сжатые файлы журналов `*.gz` старше 14 дней из `/var/log`.

1. Размещение скрипта в папке еженедельных заданий с правами на исполнение:

```bash
sudo install -m 755 code/maintenance/sd-clean /etc/cron.weekly/sd-clean
```

2. Выполнение задания штатным расписанием системы для `/etc/cron.weekly`.

При проверке обслуживания карты в рабочих записях зафиксировано уменьшение занятого пространства с 6,2 до 6,1 ГБ после разовой очистки кэша и удаления неиспользуемых пакетов. Еженедельный скрипт содержит только три команды, приведённые выше.

#### Доступ и просмотр состояния

Подключение по SSH выполняется под пользователем `pi` с указанием локального IP-адреса Raspberry Pi. Для просмотра занятого места используются следующие команды:

```bash
df -h /
df -h /tmp
swapon --show
```

В рабочей конфигурации был проверен swap на устройстве zram. Для корректного завершения работы Raspberry Pi используется команда:

```bash
sudo poweroff
```
