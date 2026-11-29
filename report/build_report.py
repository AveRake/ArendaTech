## @file build_report.py
#  @brief Сборка отчёта ЛР5 в DOCX и PDF
#  @author Арсланов В.Д.
#  @date 2026-10-05
#  @version 1.0

import subprocess
import sys
from pathlib import Path

from content import build_blocks
from render import render_docx, render_html

ROOT = Path(__file__).resolve().parent.parent
REPORT_DIR = ROOT / "report"
HTML_PATH = REPORT_DIR / "ЛР5_Отчет.html"
DOCX_PATH = REPORT_DIR / "ЛР5_Отчет_командная_работа.docx"
PDF_PATH = REPORT_DIR / "ЛР5_Отчет_командная_работа.pdf"
CHROME = Path("/Applications/Google Chrome.app/Contents/MacOS/Google Chrome")


def build_pdf():
    if not CHROME.exists():
        print("Chrome не найден — PDF не собран", file=sys.stderr)
        return False
    command = [
        str(CHROME), "--headless=new", "--disable-gpu",
        "--no-pdf-header-footer", "--allow-file-access-from-files",
        "--run-all-compositor-stages-before-draw",
        "--virtual-time-budget=8000",
        f"--print-to-pdf={PDF_PATH}",
        HTML_PATH.as_uri(),
    ]
    result = subprocess.run(command, capture_output=True, text=True)
    if result.returncode != 0:
        print(result.stderr[-2000:], file=sys.stderr)
        return False
    return PDF_PATH.exists()


def main() -> int:
    blocks = build_blocks()
    render_docx(blocks, DOCX_PATH)
    render_html(blocks, HTML_PATH)
    ok = build_pdf()
    print(f"DOCX: {DOCX_PATH} ({DOCX_PATH.stat().st_size / 1024:.0f} КБ)")
    print(f"HTML: {HTML_PATH} ({HTML_PATH.stat().st_size / 1024:.0f} КБ)")
    if ok:
        print(f"PDF:  {PDF_PATH} ({PDF_PATH.stat().st_size / 1024:.0f} КБ)")
    return 0 if ok else 1


if __name__ == "__main__":
    raise SystemExit(main())
