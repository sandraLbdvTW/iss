# Count vehicles in your own video

In Поток, you outline the lanes on your video. A dashed line in each lane shows where the app counts vehicle passages.

## Prepare for the first run

You need Windows x64, 64-bit Python 3.11 with the `py` launcher and `pip`, the Поток source archive, and your video file.

1. Extract the source archive.
2. Open PowerShell in the folder that contains both `app.py` and `requirements.txt`.
3. Check your Python version with `py -3.11 --version`. The output should show `Python 3.11` followed by a patch number, for example `Python 3.11.9`.
4. Install the dependencies once by running the following command.

   ```powershell
   py -3.11 -m pip install -r requirements.txt
   ```

## Open your recording

Start Поток from the same folder for each recording. The data directory holds the lane layout and the passages the app records.

1. In the example command below, replace `D:\Видео\Северный мост.mp4` after `--video` with the full path to your video.
2. Replace `D:\Результаты Потока\Северный мост` after `--data-dir` with the path where you want to keep this recording’s results. For a new recording, this should be a new data directory. Поток creates it for you. If you reuse another video’s directory, its passages can appear in your total. <!-- К-1, К-27 -->
3. Run the command in PowerShell with double quotes around both paths.

   ```powershell
   py -3.11 app.py --browser --video "D:\Видео\Северный мост.mp4" --data-dir "D:\Результаты Потока\Северный мост"
   ```

4. Leave the PowerShell window open while you work with this recording.
5. If a tab does not open automatically, open <http://127.0.0.1:8765/> in your browser.
6. Check the filename to the right of **Видеопоток** (Video stream). With the example command, it reads `Северный мост.mp4`. When you see your recording and **Разметить полосы** (Mark lanes), you can draw the first lane. <!-- К-1, К-27 -->

## Draw the lane layout

1. When the video image appears, click the pause button below it. Its tooltip reads **Приостановить видео** (Pause video).
2. Click **Разметить полосы** (Mark lanes) to open the editor. If a layout already exists, the button reads **Изменить полосы** (Edit lanes). The editor opens with **Полоса 1** (Lane 1) selected. <!-- К-1, К-2 -->
3. Click around the edge of the lane to place 3 to 64 points in order. The sides of the outline must not cross. After the third point, the outline closes and a horizontal dashed line appears about 55% of the way from the top of the outline to the bottom.

   The outline should cover a stretch of road where vehicles are visible both before and after they cross the dashed line. You can save a shallow outline even if it leaves too little room to record a passage.

   Each point is a vertex that you can drag to adjust the outline. **Назад** (Undo) reverses the last edit to the selected lane. <!-- К-3, К-4, К-5, К-9, К-10, К-15, К-16, К-18 -->

4. If you need to draw or clear the second lane, select **Полоса 2** (Lane 2).
5. For a two-lane layout, outline lane 2 the same way as lane 1. The outlines can share an edge, but their areas must not overlap.
6. For a one-lane layout, leave lane 2 empty. If you have already placed points in lane 2, **Очистить** (Clear) removes them from the selected lane. With just one or two points in a lane, saving is disabled until you clear that lane or finish its outline. <!-- К-6, К-8, К-9, К-10 -->
7. Click **Сохранить разметку** (Save layout). The editor closes, the outlines stay on the video, and the button now reads **Изменить полосы** (Edit lanes).
8. To resume playback, click the button below the video with the tooltip **Продолжить видео** (Resume video). <!-- К-9 -->

## Read the passage counts

In **Учёт транспорта** (Vehicle counts), the number under **Всего проездов ТС** (Total vehicle passages) is the total across all marked lanes. The counts for individual lanes appear below it.

Поток tracks the midpoint of the bottom edge of the box around an object. It records a passage when that point crosses the dashed line in either direction, inside the lane or on its boundary. On each side of the line, the app must see the point at least two pixels away from the line, measured in the original video frame. A box can appear without adding a passage to the count. <!-- К-17, К-18, К-19, К-28 -->

**The app can record more than one passage even when a vehicle goes through a lane only once.** The label on a vehicle’s box shows the lane number before the dot. The number after the dot is the tracking ID Поток assigned to that vehicle in that lane. On each pass through the video, the app counts only the first crossing of the dashed line for that ID. This limit applies within a single run with the same layout. If the vehicle gets a new ID as it moves through the lane, Поток records one more passage when it detects a crossing under that new ID. <!-- К-17, К-20, К-21, К-22, К-28 -->

**At a shared lane boundary,** Поток tracks movement in each lane separately. If a vehicle is visible in both lanes and crosses the dashed line in each, both lanes can record a passage for that vehicle. <!-- К-23, К-28 -->

1. At the top of the page, click **Статистика** (Statistics). The **Статистика по классам** (Statistics by class) table shows passages for cars, trucks, buses, motorcycles, and bicycles.
2. To include pedestrians and animals in the table, select **Все объекты** (All objects). The vehicle total stays the same when you change the filter. <!-- К-28, К-29 -->

The **Последние проезды** (Recent passages) list shows up to eight events, newest first. Each entry gives the object class, the lane, the playback cycle (**Цикл**), and the time from the start of the video. One cycle is one pass through the recording. <!-- К-24, К-26, К-30 -->

> **Tip.** If you think Поток counted the same crossing twice, you can check the two events against your recording.
>
> 1. Find the frames at the times shown for the two events.
> 2. Compare the vehicle’s movement in the indicated lane between those times. <!-- К-21, К-22 -->

### What happens to earlier counts?

- **When the video repeats.** At the end of the video, playback starts again and the cycle number below the video increases by one. Earlier passages stay in the total. Поток can count the same vehicle again on the next pass. <!-- К-20, К-26 -->
- **When you change the layout.** Saving a change to either lane outline resets the counts for both lanes to zero. Earlier passages stay in the data directory. Saving the layout unchanged preserves the counts. <!-- К-12, К-13 -->
- **When you open a different recording.** If you use the same data directory (`--data-dir`) for another video, Поток loads the saved layout and includes earlier passages recorded with that layout in the total. An empty data directory gives the new recording its own count. <!-- К-1, К-27 -->

## Switch to another recording

1. In the PowerShell window running Поток, press `Ctrl+C` to stop the current run.
2. Run the command in [Open your recording](#open-your-recording) with the paths for the new video and its data directory.
