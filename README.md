# Winter Island

Снимок сборки для Minecraft 1.21.1 и NeoForge 21.1.268. В Git хранятся [конфиги и метаданные Packwiz](modpack/), [дизайн сборки](GAME_DESIGN.md), исходники [Звонаря](BellKnight/), [Свечного воина](CandleWarrior/) и [интерфейса](WinterUI/).

## Установка с автообновлением

Скачайте ZIP и импортируйте его через **Добавить экземпляр → Импорт** в Prism Launcher или ElyPrismLauncher. При каждом запуске Packwiz проверяет `main` и применяет опубликованные изменения модов, конфигов, KubeJS, ресурспаков и шейдеров перед запуском Minecraft. [Скачать ZIP с автообновлением](https://github.com/Engeneer-man/winter-island-modpack/releases/download/v0.3.0/Winter-Island-Prism-AutoUpdate.zip)

Для уже установленной копии закройте Minecraft и лаунчер. Скачайте скрипт и запустите его с путём к папке экземпляра, где лежит `instance.cfg`. Для этой разовой настройки нужен Python 3.11 или новее. [Скачать скрипт подключения](https://raw.githubusercontent.com/Engeneer-man/winter-island-modpack/main/tools/prism-autoupdate.py)

```powershell
python prism-autoupdate.py enable --instance "C:\путь\к\экземпляру"
```

Packwiz обновляет файлы своего индекса. Миры в `saves/`, их `serverconfig` и личный `options.txt` сохраняются. Новая установка получает настройки клиента из сборки. [Документация Packwiz Installer](https://packwiz.infra.link/tutorials/installing/packwiz-installer/)

## Локальная резервная копия

Закройте Minecraft и выполните команду из корня проекта. Скрипту нужен Python 3.11 или новее.

```powershell
python tools/export-instance.py
```

Скрипт читает профиль `1.21.1` из ElyPrismLauncher и создаёт ZIP в `dist/`. В архив входят установленные моды, включая отключённые, конфиги, KubeJS, ресурспаки, шейдеры и настройки профиля. Архив исключает миры, данные игроков, журналы и кэши. Для восстановления выберите **Добавить экземпляр → Импорт** в Prism или ElyPrismLauncher и укажите ZIP.

Параметр `--instance` принимает папку профиля с `mmc-pack.json`, а `--output` задаёт путь к архиву. Каждый ZIP хранится локально, поскольку он содержит сторонние моды в исходном виде.

## Новый снимок Git

После правок в игровом профиле обновите снимок. Любой отправленный в `main` снимок становится обновлением для подключённых копий. Для новых сторонних модов используйте загрузку через Modrinth или CurseForge в лаунчере, чтобы сохранились метаданные точной версии.

Для собственного мода опубликуйте JAR в GitHub Releases. Если лаунчер не добавил метаданные, положите файл `.pw.toml` с именем JAR, ссылкой на конкретный релиз и контрольной суммой в `tools/packwiz-pins/mods/` перед генерацией снимка.

```powershell
python tools/snapshot-pack.py --version 0.3.0
python tools/verify-pack.py
git status --short
git diff --stat
git add -- modpack
git commit -m "Update Winter Island modpack"
git push
```

В [списке файлов](modpack/files.lock.json) указаны точные имена, SHA-256, источники и состояние архивов. Подключённые копии получают активные файлы по закреплённым версиям. Локальная резервная копия содержит также отключённые моды.
