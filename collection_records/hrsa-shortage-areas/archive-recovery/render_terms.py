"""Render the Internet Archive legal page using an ephemeral browser context."""
from datetime import datetime, timezone
import hashlib
import json
from pathlib import Path
from urllib.parse import urlsplit
from playwright.sync_api import sync_playwright, Error

LEGAL_URL = 'https://archive.org/legal'
OUTPUT = Path('evidence')


def apply_route(route):
    """Limit browser requests to the canonical Internet Archive legal host."""
    if urlsplit(route.request.url).hostname == 'archive.org':
        route.continue_()
    else:
        route.abort()


def main():
    """Save visible terms text and provenance, including rendering failures."""
    receipt = {'url': LEGAL_URL, 'requested_utc': datetime.now(timezone.utc).isoformat()}
    with sync_playwright() as playwright:
        browser = playwright.chromium.launch()
        page = browser.new_page(user_agent='SubstanceNet-collector (research dataset; University of Missouri-Kansas City)')
        page.route('**/*', apply_route)
        try:
            response = page.goto(LEGAL_URL, wait_until='domcontentloaded', timeout=20000)
            receipt['status'] = response.status
            page.wait_for_timeout(5000)
            payload = page.locator('body').inner_text(timeout=5000).encode()
            (OUTPUT / 'archive-legal-rendered.txt').write_bytes(payload)
            receipt.update(final_url=page.url, bytes=len(payload), sha256=hashlib.sha256(payload).hexdigest())
        except Error as error:
            receipt['error'] = str(error)
        finally:
            browser.close()
    (OUTPUT / 'archive-legal-rendered.json').write_text(json.dumps(receipt, indent=2)+'\n')
    print(receipt)


if __name__ == '__main__':
    main()
