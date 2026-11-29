Kiwa Work Time — обновлённый GUI

1. Распакуйте архив в отдельную папку (сделайте резервную копию старого проекта).
2. Установите wxPython в ваше виртуальное окружение, если ещё не установлен.
3. Запустите: python main.py

В комплекте assets/header_banner.png — декоративная иллюстрация шапки;
assets/app.ico — иконка приложения.
Формат work_days.json и расчётные модули оставлены исходными.

Для PyInstaller добавьте ресурсы:
Linux:   --add-data "assets:assets"
Windows: --add-data "assets;assets"
Иконка Windows: --icon=assets/app.ico

Настройки темы и даты начала периода хранятся в одном settings.json без взаимного затирания.
