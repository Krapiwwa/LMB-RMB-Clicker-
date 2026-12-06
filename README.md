# LCM / PCM Clicker

Простой кликер: сначала **ЛКМ**, затем **ПКМ**. Задержки настраиваются в миллисекундах. Вкл/выкл — **F6**.

## Установка на другой ПК

Запустите мастер: **`LCM_PCM_Clicker_Setup.exe`**

1. Нажмите «Далее»
2. Выберите папку установки
3. Дождитесь копирования файлов
4. При желании отметьте «Добавить ярлык на рабочий стол» и нажмите «Готово»

Также создаётся ярлык в меню Пуск.

## Портативный запуск (без установки)

Запустите `LCM_PCM_Clicker.exe` или `start.bat`.

## Из исходников

```bash
pip install -r requirements.txt
python clicker.py
```

## Пересборка

```bash
# Программа
pyinstaller --noconfirm --onefile --windowed --name LCM_PCM_Clicker --hidden-import=pynput.keyboard._win32 --hidden-import=pynput.mouse._win32 clicker.py
copy dist\LCM_PCM_Clicker.exe .

# Установщик (внутри уже лежит exe программы)
pyinstaller --noconfirm --onefile --windowed --name LCM_PCM_Clicker_Setup --add-data "LCM_PCM_Clicker.exe;." installer.py
copy dist\LCM_PCM_Clicker_Setup.exe .
```

## Использование

1. Укажите задержку после ЛКМ (мс)
2. Укажите задержку после ПКМ (мс)
3. Нажмите **F6** или кнопку «Старт»
4. Клики идут по текущей позиции курсора
5. Снова **F6** — остановка
