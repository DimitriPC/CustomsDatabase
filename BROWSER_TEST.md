# Browser Test: Create Match and OCR Game

Use this guide with a browser automation AI.

## 1. Open the application

Open:

```text
http://localhost:5001
```

Confirm that `customsApp`, `customsFrontend`, and `customsdb` are running in Docker.

If the Flask page does not load:

```powershell
docker compose ps
docker compose up -d --build web
curl.exe -I http://localhost:5001/
```

## 2. Log in

1. Open `http://localhost:5001/login`.
2. Enter a valid real name and password.
3. Confirm login redirects to `http://localhost:5001/matches`.

Do not create a match until the player list is available.

## 3. Create a match

Open:

```text
http://localhost:5001/add-match
```

Fill the form with:

- **Match description:** `OCR browser test`
- **Date:** Today's date
- **Status:** `Ongoing`
- **First To:** `4`
- **Home team:** Add the expected names from the screenshot
- **Away team:** Add the remaining expected names

For `IMG_4002.JPG`, use these names if they exist in the user database:

```text
Home:
Mickimbert
lolo_2727
iLuvUrSister777
Pedrinho_3747
GlgrosQ007

Away:
Bxuynel7
closebasilik37
Mochillla
youprol015
klok0674
```

If a username is not present, select or create the closest existing test player. The OCR name matching works only for match participants.

Select **Create Match**, then confirm that the browser redirects to the match list or add-match page.

## 4. Open the created match

1. Open `http://localhost:5001/matches`.
2. Select or open the newest match, described as `OCR browser test`.
3. Confirm the match page URL is `/matches/<matchId>`.
4. Select **Add Game**.

## 5. Add an OCR test game

Open:

```text
http://localhost:5001/addGame/<matchId>
```

Set:

- **Photo:** Upload `IMG_4002.JPG` or `IMG_3980.JPG`
- **Home team:** Select the home match team
- **Away team:** Select the away match team
- **First To:** `4`
- **Score:** Enter the known final score or leave it for manual review
- **Winner:** Select the team that won
- **R6 Map:** `Clubhouse` for `IMG_4002.JPG`; `Canal` for `IMG_3980.JPG`

Select **Save Game**.

## 6. Open the Game Stats page

On the match page:

1. Find the newly created game.
2. Select **Enter Stats**.
3. Confirm the URL is `/enterStats/<gameId>`.

OCR runs automatically when this page opens.

## 7. Review OCR suggestions

On the Game Stats page:

- Look for the OCR suggestions notice.
- Review every prefilled value.
- Correct the player/username assignment if needed.

Review:

- `kills`
- `assists`
- `deaths`
- `score`
- `position`
- Player/username assignment

OCR values are suggestions and are not guaranteed to be correct.

## 8. Save and verify

Select **Save Stats**.

Confirm:

- The browser redirects back to `/matches/<matchId>`.
- The game remains visible.
- Reopening **Enter Stats** still shows the entered values.

## OCR samples

### Primary test

Use:

```text
HelloFlask/static/uploads/2/IMG_4002.JPG
```

Expected data:

- Map: `Clubhouse`
- 5 players on each team
- `Mickimbert`:
  - Score: `4165`
  - Kills: `9`
  - Assists: `2`
  - Deaths: `0`

### Secondary test

Use:

```text
HelloFlask/static/uploads/2/IMG_3980.JPG
```

This is a harder layout. Report whether multiple player rows are extracted and whether OCR assigned the correct values to the correct names.

## Browser AI report

Report:

1. Whether login succeeded.
2. Whether the match was created.
3. Whether the game photo uploaded.
4. The match and game IDs.
5. Whether `/enterStats/<gameId>` loaded.
6. Whether OCR suggestions appeared.
7. How many player rows were extracted.
8. Any incorrect values or incorrect player assignments.
9. Any screenshots or browser console errors encountered.

Do not assume OCR values are correct. Review every extracted value before saving.
