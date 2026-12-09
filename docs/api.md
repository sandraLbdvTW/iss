# Local API reference

The default base URL is **`http://127.0.0.1:8765`**. The server listens on the IPv4 loopback address `127.0.0.1` and accepts `127.0.0.1` and `localhost` as hostnames. Neither endpoint requires authentication. If the server was started with `--port`, use that port in the URL. [Startup options](../app.py#L78-L86) · [Listener](../app.py#L101) · [Host configuration](../app.py#L27) · [Requests without credentials](../evidence/api/walkthrough.http)

## GET /api/state

Reads the current layout, playback position and passage counts. There are no path or query parameters. Send an empty request body. The response is `200 OK` with `Content-Type: application/json` and `Cache-Control: no-store`. Read the top-level `revision` before editing the layout. [GET handler](../app.py#L37-L39) · [Response headers](../app.py#L46-L50) · [Captured GET](../evidence/api/walkthrough.http)

| Field | JSON type | Meaning |
| --- | --- | --- |
| `revision` | integer | Current layout revision in this data directory. A fresh database starts at `1`. |
| `zones` | array of objects | Complete saved layout, sorted by lane ID. Each entry contains `id`, `name` and `points` as defined under PUT. `[]` means no lanes are configured. |
| `stats` | object | Passage counts grouped first by lane ID, then by class ID. Each recorded count is a positive integer. An absent lane or class has count zero. `{}` means no passages in this revision. |
| `recent` | array of objects | Up to 20 passages in this revision, newest database entry first. `[]` means there are none. Each entry has the six fields below. |
| `classes` | array of objects | Each entry has an `id` (string key used in the counts), a `name` (localized display string) and a `vehicle` flag (boolean). To reproduce the vehicle total, sum only counts for classes with `vehicle: true`. |
| `detector` | string | Detector name, currently `"YOLOX-Tiny"`. |
| `video` | string | Source video filename, including its extension. |
| `status`, `error` | string, string or null | Worker status is `"loading"`, `"ready"` or `"error"`. On a processing failure, the snapshot still has HTTP status 200 and `error` contains the worker’s message. Otherwise `error` is `null`. |
| `paused` | boolean | Whether playback is paused. |
| `frame`, `loop` | integers | Frame number within the current pass through the video and the number of that pass. The first processed frame is `1` (`0` during startup). The first pass is `1`. |
| `video_time`, `duration` | numbers | Current position from the start of the video and total video length, both in seconds. |
| `width`, `height` | integers | Source frame dimensions in pixels. |
| `source_fps`, `fps` | numbers | Source frame rate and measured processing rate, both in frames per second. |

For example, `{"1":{"car":1}}` in `stats` means one recorded car passage in lane `"1"`. Counts cover the current layout revision in the selected database and can span video loops and application runs. [Initial revision](../storage.py#L44-L45) · [Counts and ordering](../storage.py#L98-L112) · [Counts across loops and runs](../specs/lane-counting/spec.md#события-и-статистика) · [Class catalogue](../engine/detector.py#L15-L39) · [Vehicle total in the UI](../static/app.js#L151-L156)

| Field in `recent[]` | JSON type | Meaning |
| --- | --- | --- |
| `lane_id` | string | Lane that registered the passage, `"1"` or `"2"`. |
| `track_id` | integer | Tracker ID for the recorded object in that lane. |
| `class_id` | string | Classification key, for example `"car"`. Look it up in `classes[].id`. |
| `loop` | integer | Pass through the video in which this event occurred, starting at `1`. |
| `video_time` | number | Position of this passage in the source video, in seconds. |
| `recorded_at` | string | UTC date and time when the database recorded the passage, in ISO 8601 format ending in `Z`. |

The full PUT example below shows the current class catalogue. A database with older passages can also return historical classes recorded in the active revision. [State fields and class selection](../monitor.py#L94-L105) · [Playback timing](../monitor.py#L153-L165) · [Frame updates and worker errors](../monitor.py#L198-L222) · [Event fields and timestamp](../storage.py#L29-L39) · [Captured nonempty event](../evidence/api/counters.http)

## PUT /api/zones

Replaces the **entire** layout. Include every lane you want to keep. Sending one lane removes the other from the current layout. Sending `"zones": []` clears all lanes. There are no path or query parameters. Send a JSON object with `Content-Type: application/json`. The request body limit is 65,536 bytes (64 KiB). [Body size limit](../app.py#L27) · [Request parsing](../app.py#L52-L63) · [One-lane replacement](../evidence/api/walkthrough.http) · [Empty layout](../evidence/api/layout.http)

| Required field | JSON type | Accepted values |
| --- | --- | --- |
| `revision` | integer | Use the revision from the GET that supplied the layout being edited. Send it as a JSON integer. Strings, numbers with a decimal point and booleans fail validation. A valid layout submitted with a different integer gets HTTP 409. |
| `zones` | array | Zero, one or two lane objects. Every object must supply the three fields below. |
| `zones[].id` | string | `"1"` or `"2"`. Each ID can appear once. |
| `zones[].name` | string | 1–64 characters after trimming leading and trailing whitespace. The saved name keeps internal spaces. |
| `zones[].points` | array of coordinate pairs | 3–64 distinct vertices in boundary order. Each pair is exactly two JSON numbers, `[x, y]`, each between `0` and `1` inclusive. |

Coordinates are fractions of the **whole source frame**. The origin `[0, 0]` is the top-left corner. The first coordinate increases to the right, the second increases downward, and `[1, 1]` is the bottom-right corner. For an image `width` pixels wide and `height` pixels high, the server rounds `x × (width − 1)` and `y × (height − 1)` to pixel coordinates. [Coordinate origin and axes](../static/app.js#L305-L307) · [Conversion to source pixels](../zones.py#L116-L119)

List the vertices once, in clockwise or counterclockwise order. The server joins the last vertex to the first. A polygon may be concave and must enclose a positive area. Its edges must not cross, retrace an adjacent edge or touch a nonadjacent edge. Two lanes may share vertices or a border. An overlap of their interiors, including containment, is invalid. The response preserves the order of the vertices and sorts the lanes by ID. [Edge closure](../zones.py#L21-L22) · [Shape checks](../zones.py#L37-L54) · [Overlap](../zones.py#L65-L78) · [Field validation and sorting](../zones.py#L81-L110) · [Layout criteria](../specs/lane-counting/spec.md#сохранение-разметки)

A successful PUT returns `200 OK` with `Content-Type: application/json`. After `monitor.configure()` saves the layout, the PUT handler calls `state()`, the same function that handles `GET /api/state`. It serializes a fresh `monitor.snapshot()` containing the active `revision` and `zones`, `stats` and `recent` for that revision, and the playback and detector fields. If playback advances or another client saves a newer layout before the snapshot is taken, the response reflects that state. [PUT handler](../app.py#L52-L63) · [GET handler](../app.py#L37-L39) · [Saving the layout](../monitor.py#L107-L117) · [Building the snapshot](../monitor.py#L99-L105)

## PowerShell walkthrough

This example starts with two saved lanes and keeps lane `"1"` with its original name and points. From the project directory, start a separate instance with Python 3.11 and the project dependencies. A fresh data directory and the bundled `assets/4.asf` recording give it the two initial lanes. Leave this PowerShell window open. If port `8766` is occupied, choose a free port here and use it in `$base` below. [Windows setup](user-guide.md#подготовьтесь-к-первому-запуску) · [Initial layout selection](../app.py#L96-L97) · [Bundled polygons](../zones.py#L7-L12)

```powershell
$dataDir = Join-Path ([System.IO.Path]::GetTempPath()) ('potok-api-' + [guid]::NewGuid().ToString('N'))
py -3.11 app.py --port 8766 --data-dir "$dataDir"
```

### 1. Read the current revision

Open a second PowerShell window in a directory where you can save `zones.json`. Read the state of the instance on port `8766`. The `-i` option prints the HTTP status line and headers before the body.

```powershell
$base = 'http://127.0.0.1:8766'
curl.exe -sS -i "$base/api/state"
```

The first GET returned `200 OK`. This is a **shortened GET response** showing only `revision` and the complete `zones` array. The revision to put in the file is **`1`**. Both lane IDs are present. JSON examples below are formatted for readability and display Unicode escapes as their original characters. [Full GET request and response, exchange 01](../evidence/api/walkthrough.http)

```json
{
  "revision": 1,
  "zones": [
    {"id": "1", "name": "Полоса 1", "points": [[0.27, 0.31], [0.395, 0.31], [0.625, 0.98], [0.25, 0.98], [0.226, 0.62]]},
    {"id": "2", "name": "Полоса 2", "points": [[0.395, 0.31], [0.63, 0.31], [1.0, 0.84], [1.0, 0.98], [0.625, 0.98]]}
  ]
}
```

### 2. Write the full replacement layout and send it

The text between the here-string delimiters is the complete content of `zones.json`. Use the integer from the preceding GET for `revision`. The capture used `1`. Run this block in the same window to write UTF-8. [Captured zones.json](../evidence/api/zones.json)

```powershell
$json = @'
{
  "revision": 1,
  "zones": [
    {
      "id": "1",
      "name": "Полоса 1",
      "points": [[0.27, 0.31], [0.395, 0.31], [0.625, 0.98], [0.25, 0.98], [0.226, 0.62]]
    }
  ]
}
'@
[System.IO.File]::WriteAllText((Join-Path $PWD 'zones.json'), $json, [System.Text.UTF8Encoding]::new($false))
```

```powershell
curl.exe -sS -i -X PUT -H "Content-Type: application/json" --data-binary "@zones.json" "$base/api/zones"
```

The PUT itself returned **`HTTP/1.1 200 OK`** with `Content-Type: application/json`. Its complete JSON body follows. The server assigned revision `2` and returned one lane. Playback fields such as `frame` will vary on a repeat run. [Full PUT request and response, exchange 02](../evidence/api/walkthrough.http)

```json
{
  "classes": [
    {"id": "car", "name": "Легковой автомобиль", "vehicle": true},
    {"id": "truck", "name": "Грузовик", "vehicle": true},
    {"id": "bus", "name": "Автобус", "vehicle": true},
    {"id": "motorcycle", "name": "Мотоцикл", "vehicle": true},
    {"id": "bicycle", "name": "Велосипед", "vehicle": true},
    {"id": "pedestrian", "name": "Пешеход", "vehicle": false},
    {"id": "animal", "name": "Животное", "vehicle": false}
  ],
  "detector": "YOLOX-Tiny",
  "duration": 121.2,
  "error": null,
  "fps": 0,
  "frame": 10,
  "height": 720,
  "loop": 1,
  "paused": false,
  "recent": [],
  "revision": 2,
  "source_fps": 15.0,
  "stats": {},
  "status": "ready",
  "video": "4.asf",
  "video_time": 0.6,
  "width": 1280,
  "zones": [
    {"id": "1", "name": "Полоса 1", "points": [[0.27, 0.31], [0.395, 0.31], [0.625, 0.98], [0.25, 0.98], [0.226, 0.62]]}
  ]
}
```

### 3. Read back the saved lanes

```powershell
curl.exe -sS -i "$base/api/state"
```

The separate GET returned `200 OK`. This **shortened GET response** shows only `revision` and the complete saved `zones`. Revision `2`, lane ID `"1"`, its name and all five points match the PUT response. Lane `"2"` was omitted from the request and is absent from the saved layout. [Full GET request and response, exchange 03](../evidence/api/walkthrough.http)

```json
{
  "revision": 2,
  "zones": [
    {"id": "1", "name": "Полоса 1", "points": [[0.27, 0.31], [0.395, 0.31], [0.625, 0.98], [0.25, 0.98], [0.226, 0.62]]}
  ]
}
```

## What happens to existing counts?

Saving the same layout keeps its revision, accumulated counts and recent passages. Changing a contour, a saved lane name or the set of lanes starts a new revision for the entire layout. Its counts start at zero and its list of recent passages starts empty. Earlier passages remain in the database under their original revision. [Layout comparison](../storage.py#L72-L83) · [Passages selected by revision](../storage.py#L98-L112)

**Example with playback paused**

| Request | `revision` | `stats` | `recent` |
| --- | --- | --- | --- |
| GET before either save | `2` | `{"1":{"car":1}}` | One car passage |
| PUT the identical lane, then GET | `2` in both replies | `{"1":{"car":1}}` | The same event, including its timestamp |
| PUT with only the first vertex changed from `[0.27, 0.31]` to `[0.28, 0.31]`, then GET | `3` in both replies | `{}` | `[]` |

[Before-and-after HTTP responses, exchanges 05–09](../evidence/api/counters.http) · [Stored passage counts by revision](../evidence/api/run.json) · [Identical layout criterion](../specs/lane-counting/spec.md#к-12-повторное-сохранение-той-же-разметки-сохраняет-её-счёт) · [Changed contour criterion](../specs/lane-counting/spec.md#к-13-изменённый-контур-начинает-новую-ревизию-с-нулевым-счётом)

## Errors and recovery

For the PUT probes, the control was a valid one-lane request with the current revision `3`, submitted while paused. It returned `200 OK`. Each `/api/zones` probe changed one condition from that control. The method check on `/api/state` used a bodyless GET as its control. A final GET after the 400, 405 and 409 probes returned the same revision, layout and counts. JSON errors have a single string field, `error`. The table shows its decoded value exactly as received. [Control, probes and readback, exchanges 10–17](../evidence/api/errors.http)

| Change from a valid request | HTTP status | What the client receives | How to correct the request |
| --- | --- | --- | --- |
| Remove the final `}` from the JSON body | 400 Bad Request | JSON `error` = `Укажите версию редактируемой разметки.` | Restore well-formed JSON and send it with the JSON content type. |
| Keep the valid JSON bytes and change only `Content-Type` to `text/plain` | 400 Bad Request | JSON `error` = `Укажите версию редактируемой разметки.` | Set `Content-Type: application/json` and resend the same bytes. |
| Keep only the first two vertices of the lane | 400 Bad Request | JSON `error` = `Для каждой полосы укажите от 3 до 64 вершин.` | Supply 3–64 distinct vertices forming a valid polygon. |
| Change PUT to POST on `/api/zones`, keeping the headers and body. For `/api/state`, change a bodyless GET to POST. | 405 Method Not Allowed | HTML body shown below. Both replies included an `Allow` header. | Send PUT to `/api/zones` or GET to `/api/state`. |
| Change only `revision` from the current `3` to the stale `2` | 409 Conflict | JSON `error` = `Разметка уже изменилась. Обновите страницу.` | GET the latest state, reapply the intended edit to its complete layout and PUT with that revision. |
| Pad the valid JSON with whitespace to 65,537 bytes | 413 Request Entity Too Large | HTML body shown below. | Keep the request body at or below 65,536 bytes, for example by removing the padding. |

The two JSON-reading failures both returned `Content-Type: application/json` and the decoded body `{"error":"Укажите версию редактируемой разметки."}`. A non-object body and a missing or non-integer `revision` produce the same 400 response. The handler parses silently and then checks for an object with an integer revision. For a valid revision field and invalid lane data, the `error` string identifies the validation failure, such as a duplicate lane ID, an invalid name or a polygon overlap. [JSON parsing and error mapping](../app.py#L52-L63) · [Shape errors](../zones.py#L37-L54) · [Lane field errors](../zones.py#L81-L110) · [Stale revision check](../storage.py#L76-L82)

**405 response body** (`text/html; charset=utf-8`). The captures show `Allow: OPTIONS, PUT` for `/api/zones` and `Allow: HEAD, OPTIONS, GET` for `/api/state`. [Both 405 responses](../evidence/api/errors.http)

```html
<!doctype html>
<html lang=en>
<title>405 Method Not Allowed</title>
<h1>Method Not Allowed</h1>
<p>The method is not allowed for the requested URL.</p>
```

**413 response body** (`text/html; charset=utf-8`). The archived exchange includes the full padded request and the server reply. [Body size limit](../app.py#L27) · [Full 413 exchange (ZIP)](../evidence/api/body-limit.zip)

```html
<!doctype html>
<html lang=en>
<title>413 Request Entity Too Large</title>
<h1>Request Entity Too Large</h1>
<p>The data value transmitted exceeds the capacity limit.</p>
```
