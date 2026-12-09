# Поток · ITS Lane Monitor

«Поток» показывает, сколько машин каждого типа проехало по каждой полосе. В браузере вы размечаете две полосы на видеозаписи. Приложение распознаёт транспорт внутри этих зон и засчитывает проезд, когда машина пересекает контрольную линию.

Детектор YOLOX-Tiny работает на процессоре через OpenVINO. Веса входят в репозиторий. [Исходная модель](https://github.com/Megvii-BaseDetection/YOLOX/releases/download/0.1.1rc0/yolox_tiny.onnx) · [Лицензия](assets/detector/LICENSE-YOLOX.txt)

![Интерфейс «Поток» с видео, разметкой двух полос и статистикой проездов](screen.png)

## Запуск на Windows x64 с Python 3.11

```powershell
py -3.11 -m pip install -r requirements.txt
py -3.11 app.py --browser
```
