### Системные настройки Raspberry Pi

Для работы зеркала настроены оформление загрузки, запуск браузера в графической сессии, вертикальная ориентация экрана и обслуживание microSD. Графический интерфейс использует Wayland с композитором labwc.

#### Файлы настроек

| Файл в репозитории | Назначение | Размещение на Raspberry Pi |
| --- | --- | --- |
| [config/boot/cmdline.extra.example](../config/boot/cmdline.extra.example) | Параметры скрытия обычных загрузочных сообщений и включения заставки | Дополнение к единственной строке `/boot/firmware/cmdline.txt` |
| [config/boot/config.txt.extra.example](../config/boot/config.txt.extra.example) | Отключение радужной заставки firmware | Дополнение к `/boot/firmware/config.txt` |
| [config/plymouth/mirrorblack.plymouth](../config/plymouth/mirrorblack.plymouth) | Описание темы загрузки `mirrorblack` | `/usr/share/plymouth/themes/mirrorblack/mirrorblack.plymouth` |
| [config/plymouth/mirrorblack.script](../config/plymouth/mirrorblack.script) | Чёрный фон загрузочной заставки | `/usr/share/plymouth/themes/mirrorblack/mirrorblack.script` |
| [config/labwc/autostart](../config/labwc/autostart) | Поворот изображения и запуск Chromium с интерфейсом зеркала | `~/.config/labwc/autostart` |
| [config/journald/size.conf](../config/journald/size.conf) | Ограничение объёма и срока хранения системного журнала | `/etc/systemd/journald.conf.d/size.conf` |
| [config/storage/fstab.tmpfs.example](../config/storage/fstab.tmpfs.example) | Запись для размещения `/tmp` в tmpfs | Строка в `/etc/fstab` |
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

В автозапуске labwc используются две команды: поворот выхода `HDMI-A-1` на 90 градусов и открытие `http://localhost:8080` в Chromium в режиме киоска.

MagicMirror² обслуживает информационный интерфейс на порту 8080, а браузер отображает его на экране устройства. Файл автозапуска отвечает за браузер и ориентацию изображения.

1. Создание пользовательской папки настроек labwc:

```bash
mkdir -p ~/.config/labwc
```

2. Добавление строк поворота и запуска браузера из `config/labwc/autostart` в `~/.config/labwc/autostart`. Сохранение остальных нужных записей установленной системы.
3. Применение настроек при следующем входе в графическую сессию.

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
