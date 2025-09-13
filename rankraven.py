#!/usr/bin/env python3
"""
rankraven.py

A friendly script that logs into Codeforces, gathers contest performance for students,
matches them with levels from `info.html`, and generates a styled PDF report
(`contest_report.pdf`) with summaries and detailed breakdowns.

Usage:
    python3 rankraven.py

Notes:
- The script prompts for your Codeforces password.
- It requires `info.html` in the same directory.
- Output files `contest_report.pdf` and `scraper.log` will be created.
"""

import os
import time
import logging
import getpass
from datetime import datetime, timedelta
from collections import defaultdict

# --- Third-party imports ---
try:
    import undetected_chromedriver as uc
    from selenium.webdriver.common.by import By
    from selenium.webdriver.support.ui import WebDriverWait
    from selenium.webdriver.support import expected_conditions as EC
    from selenium.common.exceptions import TimeoutException
    import requests
    from bs4 import BeautifulSoup
    from reportlab.lib import colors
    from reportlab.lib.pagesizes import A4
    from reportlab.lib.styles import getSampleStyleSheet, ParagraphStyle
    from reportlab.lib.enums import TA_CENTER, TA_LEFT
    from reportlab.lib.units import mm
    from reportlab.platypus import SimpleDocTemplate, Paragraph, Spacer, Table, TableStyle, PageBreak
    from reportlab.pdfbase import pdfmetrics
    from reportlab.pdfbase.ttfonts import TTFont
except ImportError as e:
    print(f"Error: A required library is missing: {e.name}")
    print("Please install the required libraries by running:")
    print("pip install -r requirements.txt")
    exit(1)


# ----------------- CONFIGURATION -----------------
# --- Script Settings ---
CODEFORCES_HANDLE = "Saif_Ahmed008"  # Your Codeforces handle
USER_LIST_URL = "https://codeforces.com/list/6073375feaef765c1ee75396e06028d9"
HTML_INFO_FILE = 'info.html'          # Local file with student info
OUTPUT_PDF_FILE = 'contest_report.pdf'
LOG_FILE = 'scraper.log'
DAYS_TO_FETCH = 30                    # Fetch contests from the last 30 days
API_REQUEST_DELAY = 1.2               # Seconds to wait between API calls to be polite

# --- PDF Styling ---
BASE_FONT = "DejaVuSans"
FALLBACK_FONT = "Helvetica"
PRIMARY_COLOR = colors.HexColor("#0ea5a4")      # Teal
HEADER_BG_COLOR = colors.HexColor("#0f172a")    # Dark Indigo
ALT_ROW_COLOR = colors.HexColor("#F3F4F6")
TABLE_HEADER_TEXT_COLOR = colors.white


# ----------------- LOGGING SETUP -----------------
logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s - %(levelname)s - %(message)s',
    handlers=[
        logging.FileHandler(LOG_FILE),
        logging.StreamHandler()
    ]
)


# ----------------- CODEFORCES SCRAPER -----------------
class CodeforcesScraper:
    """
    Handles all interactions with Codeforces, from logging in to fetching data.
    """
    BASE_URL = "https://codeforces.com"

    def __init__(self, handle, password, driver_version=139):
        self.handle = handle
        self.password = password
        self.driver_version = driver_version
        self.driver = None
        self.session = requests.Session()
        if not os.path.exists('debug_screenshots'):
            os.makedirs('debug_screenshots')

    def setup_driver(self):
        logging.info("Setting up the web driver...")
        try:
            options = uc.ChromeOptions()
            options.add_argument("--no-sandbox")
            options.add_argument("--disable-dev-shm-usage")
            options.add_argument("--disable-gpu")
            self.driver = uc.Chrome(version_main=self.driver_version, options=options)
            self.driver.implicitly_wait(15)
        except Exception as e:
            logging.error(f"Failed to initialize the Chrome driver: {e}")
            raise

    def login(self):
        self.setup_driver()
        logging.info(f"Attempting to log in as '{self.handle}'...")
        try:
            self.driver.get(f"{self.BASE_URL}/enter")
            WebDriverWait(self.driver, 20).until(
                EC.presence_of_element_located((By.ID, "handleOrEmail"))
            ).send_keys(self.handle)
            self.driver.find_element(By.ID, "password").send_keys(self.password)
            self.driver.find_element(By.CLASS_NAME, "submit").click()
            WebDriverWait(self.driver, 20).until(
                EC.presence_of_element_located((By.XPATH, f"//a[contains(@href, '/profile/{self.handle}')]"))
            )
            logging.info("Login successful.")
            return True
        except TimeoutException:
            logging.error("Login timed out or failed. Saving screenshot for debugging.")
            self.driver.save_screenshot('debug_screenshots/login_failure.png')
            return False
        except Exception as e:
            logging.error(f"An unexpected error occurred during login: {e}")
            return False

    def get_users_from_list(self, list_url):
        logging.info(f"Fetching user list from: {list_url}")
        try:
            self.driver.get(list_url)
            WebDriverWait(self.driver, 30).until(EC.visibility_of_element_located((By.CLASS_NAME, "userlist-table")))
            time.sleep(1.5)  # Let dynamic content settle
            soup = BeautifulSoup(self.driver.page_source, 'html.parser')
            user_links = soup.select('table.userlist-table a[href*="/profile/"]')
            usernames = sorted(list(set(link['href'].split('/')[-1] for link in user_links)))
            logging.info(f"Found {len(usernames)} unique users in the list.")
            return usernames
        except TimeoutException:
            logging.error("Timed out waiting for user list page to load.")
            self.driver.save_screenshot('debug_screenshots/user_list_timeout.png')
            return []
        except Exception as e:
            logging.error(f"Failed to fetch users from list: {e}")
            return []

    def get_recent_contests(self, days=30):
        logging.info(f"Fetching contests from the last {days} days...")
        try:
            resp = self.session.get(f"{self.BASE_URL}/api/contest.list", timeout=10)
            resp.raise_for_status()
            data = resp.json()
            if data.get('status') != 'OK':
                logging.error(f"Codeforces API returned non-OK status: {data.get('comment')}")
                return []
            
            limit_ts = (datetime.now() - timedelta(days=days)).timestamp()
            recent_contests = [
                {'id': c['id'], 'name': c['name']}
                for c in data['result']
                if c.get('phase') == 'FINISHED' and c.get('startTimeSeconds', 0) >= limit_ts
            ]
            logging.info(f"Found {len(recent_contests)} recent contests.")
            return recent_contests
        except requests.exceptions.RequestException as e:
            logging.error(f"Failed to fetch contest list via API: {e}")
            return []

    def get_solved_problems_for_user(self, username, contest_ids):
        logging.debug(f"Fetching submissions for user: {username}")
        try:
            time.sleep(API_REQUEST_DELAY)  # Rate limiting
            resp = self.session.get(f"{self.BASE_URL}/api/user.status?handle={username}", timeout=20)
            resp.raise_for_status()
            data = resp.json()
            if data.get('status') != 'OK':
                logging.warning(f"API issue for {username}: {data.get('comment')}")
                return {}
            
            solved_in_contests = defaultdict(set)
            for sub in data.get('result', []):
                if sub.get('verdict') == 'OK' and sub.get('contestId') in contest_ids:
                    solved_in_contests[sub['contestId']].add(sub['problem'].get('index'))
            
            return {cid: len(problems) for cid, problems in solved_in_contests.items()}
        except requests.exceptions.RequestException as e:
            logging.error(f"Error fetching submissions for {username}: {e}")
            return {}

    def run(self, list_url):
        if not self.login():
            return None
        
        users = self.get_users_from_list(list_url)
        if not users:
            return None
        
        contests = self.get_recent_contests(days=DAYS_TO_FETCH)
        if not contests:
            return None

        contest_map = {c['id']: c['name'] for c in contests}
        contest_ids = contest_map.keys()
        
        detailed_results = []
        total_users = len(users)
        
        print("Fetching user submission data...")
        for i, user in enumerate(users, 1):
            # Simple progress bar
            progress = i / total_users
            bar_length = 30
            filled_length = int(bar_length * progress)
            bar = '█' * filled_length + '-' * (bar_length - filled_length)
            print(f'\rProgress: |{bar}| {i}/{total_users} ({progress:.1%}) - {user}', end='', flush=True)

            solved_counts = self.get_solved_problems_for_user(user, contest_ids)
            for cid, count in solved_counts.items():
                if count > 0:
                    detailed_results.append({
                        'username': user,
                        'contest_id': cid,
                        'contest_name': contest_map.get(cid, "Unknown Contest"),
                        'solve_count': count
                    })
        print("\nFetching complete.")
        return detailed_results

    def close(self):
        if self.driver:
            self.driver.quit()
            logging.info("Web driver quit.")


# ----------------- STUDENT INFO PARSING -----------------
def parse_student_info(html_file_path):
    logging.info(f"Parsing student information from '{html_file_path}'...")
    try:
        with open(html_file_path, 'r', encoding='utf-8') as f:
            soup = BeautifulSoup(f.read(), 'html.parser')
        
        handle_to_level = {}
        rows = soup.find_all('tr')
        # Skip header rows, be robust to table structure changes
        for row in rows[2:]:
            cols = row.find_all('td')
            if len(cols) < 8:
                continue
            
            level_str = cols[5].text.strip()
            handle = cols[7].text.strip()
            if 'codeforces.com' in handle:
                handle = handle.split('/')[-1]
                
            if handle and level_str.isdigit():
                handle_to_level[handle.strip()] = int(level_str)
                
        logging.info(f"Parsed {len(handle_to_level)} student handles from {html_file_path}.")
        return handle_to_level
    except FileNotFoundError:
        logging.error(f"The info file '{html_file_path}' was not found.")
        return None
    except Exception as e:
        logging.error(f"Error parsing student info file: {e}")
        return None


# ----------------- PDF REPORT GENERATION -----------------
class ReportGenerator:
    """Handles the creation of the styled PDF report."""
    
    def __init__(self, output_filename):
        self.output_filename = output_filename
        self.font_name = self._register_font()
        self.styles = self._create_styles()
        self.elements = []

    def _register_font(self):
        font_paths = [
            "/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf",
            "C:\\Windows\\Fonts\\DejaVuSans.ttf",
        ]
        for path in font_paths:
            if os.path.exists(path):
                try:
                    pdfmetrics.registerFont(TTFont(BASE_FONT, path))
                    logging.info(f"Registered font '{BASE_FONT}' from {path}")
                    return BASE_FONT
                except Exception as e:
                    logging.warning(f"Could not register font at {path}: {e}")
        logging.info(f"Using fallback font '{FALLBACK_FONT}'.")
        return FALLBACK_FONT

    def _create_styles(self):
        styles = getSampleStyleSheet()
        styles.add(ParagraphStyle(name='CustomTitle', fontName=self.font_name, fontSize=26, leading=30, alignment=TA_CENTER, spaceAfter=12))
        styles.add(ParagraphStyle(name='CustomSubTitle', fontName=self.font_name, fontSize=12, leading=14, alignment=TA_CENTER, textColor=colors.grey))
        styles.add(ParagraphStyle(name='CustomHeading', fontName=self.font_name, fontSize=16, leading=18, alignment=TA_LEFT, spaceAfter=6))
        styles.add(ParagraphStyle(name='LevelHeader', fontName=self.font_name, fontSize=14, leading=16, spaceBefore=6, spaceAfter=6))
        styles.add(ParagraphStyle(name='TableCell', fontName=self.font_name, fontSize=9, leading=11))
        return styles

    def _add_page_number(self, canvas, doc):
        page_num = canvas.getPageNumber()
        text = f"Page {page_num}"
        canvas.saveState()
        canvas.setFont(FALLBACK_FONT, 8)
        canvas.drawRightString(200*mm, 12*mm, text)
        canvas.restoreState()

    def _create_table(self, data, col_widths, header_bg_color):
        tbl = Table(data, colWidths=col_widths, repeatRows=1)
        style = TableStyle([
            ('BACKGROUND', (0, 0), (-1, 0), header_bg_color),
            ('TEXTCOLOR', (0, 0), (-1, 0), TABLE_HEADER_TEXT_COLOR),
            ('FONTNAME', (0, 0), (-1, -1), self.font_name),
            ('FONTSIZE', (0, 0), (-1, -1), 10),
            ('ALIGN', (2, 0), (-1, -1), 'CENTER'),
            ('VALIGN', (0, 0), (-1, -1), 'MIDDLE'),
            ('GRID', (0, 0), (-1, -1), 0.25, colors.HexColor("#E6E7E9")),
            ('BOTTOMPADDING', (0, 0), (-1, 0), 8),
            ('TOPPADDING', (0, 0), (-1, 0), 8),
        ])
        for i, _ in enumerate(data[1:], 1):
            bg = ALT_ROW_COLOR if i % 2 == 0 else colors.white
            style.add('BACKGROUND', (0, i), (-1, i), bg)
        tbl.setStyle(style)
        return tbl
        
    def generate(self, detailed_results, summary_list):
        logging.info(f"Generating PDF report: {self.output_filename}")
        doc = SimpleDocTemplate(self.output_filename, pagesize=A4, topMargin=18*mm, bottomMargin=18*mm, leftMargin=18*mm, rightMargin=18*mm)

        # 1. Title Page
        self.elements.extend([
            Spacer(1, 20 * mm),
            Paragraph("Codeforces Contest Report", self.styles['CustomTitle']),
            Spacer(1, 4 * mm),
            Paragraph(f"Activity from the Last {DAYS_TO_FETCH} Days ({datetime.now().strftime('%B %d, %Y')})", self.styles['CustomSubTitle']),
            PageBreak()
        ])
        
        # 2. Summary Table
        self.elements.append(Paragraph("Summary — Total Solves", self.styles['CustomHeading']))
        summary_data = [["Level", "Username", "Total Solves"]]
        for item in summary_list:
            summary_data.append([str(item.get('level', 'N/A')), item['username'], str(item['total_solves'])])
        self.elements.append(self._create_table(summary_data, [30*mm, 90*mm, 30*mm], PRIMARY_COLOR))
        self.elements.append(PageBreak())

        # 3. Detailed Breakdown
        self.elements.append(Paragraph("Detailed Contest Breakdown", self.styles['CustomHeading']))
        results_by_level = defaultdict(list)
        for res in detailed_results:
            results_by_level[res.get('level', 'Uncategorized')].append(res)

        def level_sort_key(level):
            """Custom key to sort integers before strings."""
            if isinstance(level, int):
                return (0, level)  # Sort numbers first, by value
            return (1, level)      # Sort strings after numbers, alphabetically

        for level in sorted(results_by_level.keys(), key=level_sort_key):
            self.elements.append(Paragraph(f"Level {level}", self.styles['LevelHeader']))
            level_group = sorted(results_by_level[level], key=lambda x: (x['username'].lower(), -x.get('solve_count', 0)))
            
            detail_data = [["Username", "Contest Name", "Solved"]]
            for r in level_group:
                contest_para = Paragraph(r['contest_name'], self.styles['TableCell'])
                detail_data.append([r['username'], contest_para, str(r.get('solve_count', 0))])
            
            self.elements.append(self._create_table(detail_data, [45*mm, 100*mm, 25*mm], HEADER_BG_COLOR))
            self.elements.append(Spacer(1, 6*mm))
            
        try:
            doc.build(self.elements, onFirstPage=self._add_page_number, onLaterPages=self._add_page_number)
            logging.info(f"PDF report created successfully: {self.output_filename}")
        except Exception as e:
            logging.error(f"Failed to build PDF: {e}")
            raise


# ----------------- MAIN EXECUTION -----------------
def main():
    """Main pipeline to run the scraper and generate the report."""
    
    try:
        password = getpass.getpass("Enter your Codeforces password: ")
    except Exception as e:
        logging.error(f"Could not read password: {e}")
        return

    scraper = CodeforcesScraper(CODEFORCES_HANDLE, password)
    try:
        detailed_results = scraper.run(USER_LIST_URL)
    finally:
        scraper.close()

    if not detailed_results:
        print("\n--- Scraping finished with no data. Check 'scraper.log' for details. ---")
        return

    student_data = parse_student_info(HTML_INFO_FILE)
    if student_data is None:
        print(f"\n--- Could not parse '{HTML_INFO_FILE}'. Aborting. ---")
        return

    # Process and enrich data
    total_solves = defaultdict(int)
    for r in detailed_results:
        r['level'] = student_data.get(r['username'], 'N/A')
        total_solves[r['username']] += r.get('solve_count', 0)

    summary_data = [
        {'username': u, 'total_solves': t, 'level': student_data.get(u, 'N/A')}
        for u, t in total_solves.items()
    ]
    
    # Sort for reporting
    sorted_summary = sorted(summary_data, key=lambda x: (str(x['level']), -x['total_solves']))
    sorted_detailed = sorted(detailed_results, key=lambda x: (str(x['level']), x['username'].lower(), -x['solve_count']))

    # Generate PDF
    try:
        report_generator = ReportGenerator(OUTPUT_PDF_FILE)
        report_generator.generate(sorted_detailed, sorted_summary)
        print(f"\n--- Report generation complete! File: {OUTPUT_PDF_FILE} ---")
    except Exception as e:
        print(f"\n--- Failed to generate PDF report. Check {LOG_FILE} for details. ---")


if __name__ == "__main__":
    main()