# RankRaven: Codeforces Contest Reporter

RankRaven is a Python script that generates performance reports for a list of Codeforces users. It logs in, scrapes recent contest data, correlates it with local student information from `info.html`, and produces a professional, styled PDF report.

Important: the script opens a visible Chrome window by default. Headless mode tends to trigger bot detection on Codeforces. Keep the browser visible so you can pass any checks if they appear.

## Features

- Login to Codeforces using your credentials
- Scrape a specified Codeforces user list for handles
- Fetch contests finished in the last 30 days (configurable in code)
- Count solved problems per user per contest via the Codeforces API
- Merge results with student levels from a local `info.html`
- Generate a multi-page, styled PDF (title page, summary, per-level details)
- Real-time progress indicator and robust logging to `scraper.log`

## Requirements

- Python 3.7+
- Google Chrome installed
- Python packages listed in `req.txt`

Install dependencies:

```bash
pip install -r req.txt
```

## Configuration

Open `rankraven.py` and adjust these constants if needed:

- `CODEFORCES_HANDLE`: your Codeforces handle (used for login)
- `USER_LIST_URL`: URL of the Codeforces user list to track
- `HTML_INFO_FILE`: local file with student info (default: `info.html`)
- `OUTPUT_PDF_FILE`: output PDF name (default: `contest_report.pdf`)
- `DAYS_TO_FETCH`: number of days to look back for contests (default: 30)

You'll be prompted for your Codeforces password securely in the terminal when you run the script.

## Usage

1. Place `info.html` next to `rankraven.py` and ensure it follows the format below.
2. Run the script:

```bash
python3 rankraven.py
```

3. Enter your password when prompted.
4. A Chrome window will open; allow it to complete login and scraping.
5. The report will be generated at `contest_report.pdf`.

## `info.html` format

`info.html` must contain an HTML table. The parser expects:

- Column 6 (index 5) = Student Level (integer)
- Column 8 (index 7) = Codeforces handle or profile URL

Notes:

- The first two header rows are skipped.
- If the handle is a full URL, the script extracts the username from it.

Example row snippet:

```html
<tr>
  <td>...</td>
  <td>...</td>
  <td>...</td>
  <td>...</td>
  <td>...</td>
  <td>1</td>        <!-- Level in Column 6 -->
  <td>...</td>
  <td>student_handle</td> <!-- Or a full profile URL -->
</tr>
```

## Output

- `contest_report.pdf` — styled report (summary + detailed breakdown)
- `scraper.log` — execution logs for debugging
- `debug_screenshots/` — screenshots saved on failures (e.g., `login_failure.png`)

## Headless vs non-headless

Headless mode is not recommended here because we need to verify bot detection; non-headless is the default and more reliable. Keep the browser visible to solve any challenges if they appear.

## Troubleshooting

- First run is slow: `undetected-chromedriver` may download/patch a driver; later runs are faster.
- Login failed: Check `debug_screenshots/login_failure.png`. Ensure your handle is correct and complete any on-screen challenges.
- API errors/rate limits: Re-run after a short wait. The script spaces API calls to be polite.
- Fonts on Linux: The PDF uses DejaVu Sans when available; install `fonts-dejavu` (Debian/Ubuntu) for best results.

This project is for educational/personal use. Please respect Codeforces' Terms of Service and avoid excessive requests.
