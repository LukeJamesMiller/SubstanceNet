"""Look for indexed first-party attachments for the two CDC CSV controls."""

from datetime import datetime, timezone
from hashlib import sha256
import json
from pathlib import Path
import re
from urllib.error import HTTPError, URLError
from urllib.parse import urlencode
from urllib.request import HTTPRedirectHandler, Request, build_opener

DIRECTORY = Path(__file__).resolve().parent
SEARCH = "https://search.cdc.gov/srch/internet/browse2"
USER_AGENT = "SubstanceNet-collector (research dataset; University of Missouri-Kansas City)"
FIND_EXPORT = '("buprenorphine" OR "naloxone") AND "dispensing" AND (url:*.csv OR "Download Data (CSV)" OR url:*.xlsx)'
MAXIMUM_BYTES = 10_000_000
TIMEOUT_SECONDS = 20
CREDENTIAL_PATTERN = re.compile(rb'sk\.eyJ[A-Za-z0-9_.-]{12,}|gh[pousr]_[A-Za-z0-9]{25,}|github_pat_[A-Za-z0-9_]{25,}|X-Amz-Signature', re.IGNORECASE)


class NoRedirect(HTTPRedirectHandler):
    """Do not follow redirects to unreviewed hosts or retain signed Locations."""

    def redirect_request(self, request, response, code, message, headers, new_address):
        """Return no redirect request so urllib exposes the header status."""
        return None


def main():
    """Save one bounded search response and receipt without opening any search result."""
    parameters = {"wt": "json", "q": FIND_EXPORT, "rows": 20, "fl": "title,url,description"}
    address = f"{SEARCH}?{urlencode(parameters)}"
    receipt = {"address": address, "method": "GET", "utc": datetime.now(timezone.utc).isoformat(),
               "user_agent": USER_AGENT, "kind": "official search documentation", "body_saved": False}
    request = Request(address, headers={"User-Agent": USER_AGENT, "Accept-Encoding": "identity"})
    opener = build_opener(NoRedirect())
    try:
        try:
            response = opener.open(request, timeout=TIMEOUT_SECONDS)
        except HTTPError as error:
            response = error
        with response:
            receipt["status"] = response.code
            receipt["content_type"] = response.headers.get_content_type()
            receipt["content_length"] = response.headers.get("Content-Length")
            if 300 <= response.code < 400:
                receipt["reason"] = "Redirect not followed; destination not retained."
                return
            if receipt["content_length"] and int(receipt["content_length"]) > MAXIMUM_BYTES:
                receipt["reason"] = "Advertised body exceeds access-test limit."
                return
            body = response.read(MAXIMUM_BYTES + 1)
            if len(body) > MAXIMUM_BYTES:
                receipt["reason"] = "Body exceeds access-test limit."
                return
            receipt["bytes"] = len(body)
            receipt["sha256"] = sha256(body).hexdigest()
            if CREDENTIAL_PATTERN.search(body):
                receipt["reason"] = "Potential credential pattern; body withheld."
                return
            (DIRECTORY / "search.body").write_bytes(body)
            receipt["body_saved"] = True
    except (URLError, TimeoutError) as error:
        receipt["reason"] = type(error).__name__
    finally:
        (DIRECTORY / "search.json").write_text(json.dumps(receipt, indent=2) + "\n", encoding="utf-8")


if __name__ == "__main__":
    main()
