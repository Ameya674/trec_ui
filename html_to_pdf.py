from pathlib import Path
from playwright.sync_api import sync_playwright

def html_to_pdf(html_path, pdf_path="TREC_Report_All.pdf"):
    uri = Path(html_path).resolve().as_uri()
    with sync_playwright() as p:
        browser = p.chromium.launch()  # headless by default
        page = browser.new_page()
        page.goto(uri, wait_until="load")
        page.pdf(
            path=pdf_path,
            print_background=True,
            prefer_css_page_size=True,  # honors your @page size
        )
        browser.close()

# change this to your generated HTML file
if __name__ == "__main__":
    html_to_pdf("TREC_Report_Filled_Improved.html")
