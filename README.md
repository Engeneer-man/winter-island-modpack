# Winter Island

Снимок сборки для Minecraft 1.21.1 и NeoForge 21.1.268. В Git хранятся [конфиги и метаданные Packwiz](modpack/), [дизайн сборки](GAME_DESIGN.md), исходники [Звонаря](BellKnight/), [Свечного воина](CandleWarrior/) и [интерфейса](WinterUI/).

## Локальный экспорт и импорт

Закройте Minecraft и выполните команду из корня проекта. Скрипту нужен Python 3.11 или новее.

```powershell
python tools/export-instance.py
```

Скрипт читает профиль `1.21.1` из ElyPrismLauncher и создаёт ZIP в `dist/`. В архив входят установленные моды, включая отключённые, конфиги, KubeJS, ресурспаки, шейдеры и настройки профиля. Архив исключает миры, данные игроков, журналы и кэши. Для восстановления выберите **Добавить экземпляр → Импорт** в Prism или ElyPrismLauncher и укажите ZIP.

Параметр `--instance` принимает папку профиля с `mmc-pack.json`, а `--output` задаёт путь к архиву. Каждый ZIP хранится локально, поскольку он содержит сторонние моды в исходном виде.

## Новый снимок Git

После правок в игровом профиле обновите снимок. Подставьте новую версию, если готовите релиз.

```powershell
python tools/snapshot-pack.py --version 0.2.0
python tools/snapshot-pack.py --version 0.2.0 --check
git status --short
git diff --stat
git add -- modpack
git commit -m "Update Winter Island modpack"
git push
```

В [списке файлов](modpack/files.lock.json) указаны точные имена, SHA-256, источники и состояние установленных архивов. Packwiz скачивает включённые сторонние моды, ресурспаки и шейдеры по закреплённым версиям. Полный состав профиля, включая отключённые моды, восстанавливается из локального ZIP.

Для установки из Git используйте `modpack/pack.toml` с нужного тега в Packwiz Installer. Для снимка `v0.2.0` добавьте в `mods/` точный файл `bellknight-0.2.0-neoforge-1.21.1.jar` из релиза или локального ZIP. [Релиз Winter Island v0.2.0](https://github.com/Engeneer-man/winter-island-modpack/releases/tag/v0.2.0) · [Документация Packwiz Installer](https://packwiz.infra.link/tutorials/installing/packwiz-installer/)
