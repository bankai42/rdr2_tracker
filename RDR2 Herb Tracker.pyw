# -*- coding: utf-8 -*-
# Запуск без консоли (Windows использует pythonw.exe для .pyw).
# Создайте ярлык на рабочем столе на этот файл — приложение откроется без окна терминала.
import os
import sys

# Рабочая папка = папка с этим файлом (чтобы находить plants.json и progress.json)
app_dir = os.path.dirname(os.path.abspath(__file__))
os.chdir(app_dir)
if app_dir not in sys.path:
    sys.path.insert(0, app_dir)

import app
app.HerbTrackerApp().run()
