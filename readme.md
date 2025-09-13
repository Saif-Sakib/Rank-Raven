RankRaven: Codeforces Contest Reporter
!(https://www.google.com/search?q=https://i.imgur.com/8aZ3V2g.png)

RankRaven is a Python script that automates the process of generating performance reports for a list of Codeforces users. It logs in, scrapes recent contest data, correlates it with local student information, and produces a professional, styled PDF report perfect for tracking progress.

Features
Automated Login: Securely logs into Codeforces using your credentials.

User Scraping: Fetches a list of users from a specified Codeforces list.

Contest Fetching: Gathers data on all contests finished in the last 30 days.

Performance Analysis: Counts the number of solved problems for each user in recent contests.

Local Data Integration: Merges scraped data with student levels from a local info.html file.

Styled PDF Reports: Generates a multi-page PDF with a title page, summary table, and detailed breakdowns by level.

User-Friendly: Provides a real-time progress bar during data fetching.

Robust Logging: Creates a scraper.log file to help with debugging any issues.

Requirements
Python 3.7+

Google Chrome browser installed

The Python packages listed in requirements.txt.

Setup and Installation
Clone the repository or download the files.

Install the required Python packages:
Open your terminal or command prompt and run:

pip install -r requirements.txt

Configuration
Before running the script, you may need to configure a few settings inside rankraven.py:

Codeforces Credentials:

CODEFORCES_HANDLE: Set this to your Codeforces username.

You will be prompted to enter your password securely in the terminal when you run the script.

User List:

USER_LIST_URL: The URL of the Codeforces list containing the users you want to track.

Student Info File:

HTML_INFO_FILE: The name of the local HTML file containing student data. Defaults to info.html.

Usage
Prepare your info.html file.
Make sure the info.html file is in the same directory as the script and is formatted correctly (see below).

Run the script from your terminal:

python3 rankraven.py

Enter your password when prompted.

The script will then log in, fetch the data (showing a progress bar), and generate the report.

Input File: info.html
The script requires an info.html file to map Codeforces handles to student levels. This file should contain an HTML table where:

Column 6 (index 5) contains the student's level.

Column 8 (index 7) contains the student's Codeforces handle.

The script is designed to skip the first two header rows of the table.

Example Table Row:

<tr>
  <td>...</td>
  <td>...</td>
  <td>...</td>
  <td>...</td>
  <td>...</td>
  <td>1</td> <!-- Level in Column 6 -->
  <td>...</td>
  <td>student_handle</td> <!-- Handle in Column 8 -->
  <td>...</td>
</tr>

Output Files
contest_report.pdf: The final, styled PDF report.

scraper.log: A log file containing detailed information about the script's execution, useful for debugging.

debug_screenshots/: A directory created to store screenshots if the script encounters errors during login or user list fetching.

Troubleshooting
Slow Web Driver Setup: The first time you run the script, undetected-chromedriver may take a minute or two to download and patch the correct driver for your version of Chrome. Subsequent runs will be much faster.

Login Failure: If login fails, a screenshot named login_failure.png will be saved in the debug_screenshots directory. This can help diagnose the issue.

Missing Libraries: If you see an ImportError, make sure you have installed all the packages from requirements.txt.

This script is for educational and personal use. Please be mindful of the Codeforces terms of service and do not spam their servers with requests.
