"""Read one approved public geography or population page for the access test. Never follow redirects implicitly."""

import argparse
import hashlib
import json
import re
import sys
from datetime import UTC, datetime
from html.parser import HTMLParser
from pathlib import Path
from urllib.error import HTTPError
from urllib.parse import urljoin, urlsplit
from urllib.request import HTTPRedirectHandler, Request, build_opener
from urllib.robotparser import RobotFileParser

EVIDENCE = Path(__file__).resolve().parent / "evidence"
EVIDENCE_BY_ROW = {
    1: EVIDENCE,
    2: EVIDENCE.parents[1] / "row_02" / "evidence",
    3: EVIDENCE.parents[1] / "row_03" / "evidence",
    4: EVIDENCE.parents[1] / "row_04" / "evidence",
    6: EVIDENCE.parents[1] / "row_06" / "evidence",
}
ROBOTS = {
    "www.census.gov": EVIDENCE / "census-robots.txt",
    "www2.census.gov": EVIDENCE / "files-robots.txt",
}
OMB_HOST = "www.whitehouse.gov"
ROW_THREE_ROBOTS = {
    "www.census.gov": EVIDENCE_BY_ROW[3] / "census-robots.txt",
    "www2.census.gov": EVIDENCE_BY_ROW[3] / "files-robots.txt",
    OMB_HOST: EVIDENCE_BY_ROW[3] / "whitehouse-robots.txt",
}
HUD_HOST = "www.huduser.gov"
HUD_POLICY_HOST = "www.hud.gov"
HUD_CATALOG_ADDRESSES = {"https://www.hud.gov/sites/dfiles/Main/documents/HUDPUBLICDATASET.JSON",
                         "https://data.hud.gov/data.json"}
HUD_TITLE_TERMS = ("zip code", "crosswalk", "usps")
HUD_PRODUCT_LINKS = re.compile(r"https?://(?:www\.)?huduser\.gov/portal/[a-zA-Z0-9_./-]*crosswalk[a-zA-Z0-9_./-]*")
HUD_OPEN_DATA_HOST = "data.hud.gov"
HUD_CATALOG_PATHS = {"/", "/open_data.html", "/datasets.html", "/data.json"}
HUD_HOSTS = {HUD_HOST, HUD_POLICY_HOST, HUD_OPEN_DATA_HOST}
ROW_FOUR_ROBOTS = {
    HUD_OPEN_DATA_HOST: EVIDENCE_BY_ROW[4] / "hud-data-robots.txt",
    HUD_POLICY_HOST: EVIDENCE_BY_ROW[4] / "hud-policy-robots.txt",
    "www.census.gov": EVIDENCE_BY_ROW[4] / "census-robots.txt",
    "www2.census.gov": EVIDENCE_BY_ROW[4] / "files-robots.txt",
    HUD_HOST: EVIDENCE_BY_ROW[4] / "hud-robots-reply.txt",
}
ROBOTS_BY_ROW = {1: ROBOTS, 2: ROBOTS, 3: ROW_THREE_ROBOTS, 4: ROW_FOUR_ROBOTS,
                 6: {host: ROW_FOUR_ROBOTS[host] for host in ROBOTS}}
ROBOTS_ONLY = {"api.census.gov"}
HOSTS = set(ROBOTS) | ROBOTS_ONLY | {OMB_HOST} | HUD_HOSTS
LIMIT = 10_000_000
TIMEOUT_SECONDS = 45
USER_AGENT = "SubstanceNet/1.0 (public data access test)"
HEADERS = {"User-Agent": USER_AGENT, "Accept-Encoding": "identity"}
SKIP_TAGS = {"script", "style"}


class NoRedirect(HTTPRedirectHandler):
    """Let the operator check the new address against robots before requesting it."""

    def redirect_request(self, req, fp, code, msg, headers, newurl):
        """Return no redirect request."""
        return None


class PageReader(HTMLParser):
    """Render visible text and same-source links for local inspection."""

    def __init__(self, address):
        """Use the fetched address to resolve relative links."""
        super().__init__()
        self.address = address
        self.skip = False

    def handle_starttag(self, tag, attrs):
        """Display only approved host links. Ignore page scripts."""
        if tag in SKIP_TAGS:
            self.skip = True
        if tag == "a":
            href = dict(attrs).get("href")
            if href:
                target = urljoin(self.address, href)
                parts = urlsplit(target)
                if parts.netloc in HOSTS and not parts.query:
                    print("LINK", target)

    def handle_endtag(self, tag):
        """Resume rendering text after a skipped element."""
        if tag in SKIP_TAGS:
            self.skip = False

    def handle_data(self, data):
        """Show nonblank text outside scripts and styles."""
        if not self.skip and data.strip():
            print(data.strip())


def describe_hud_listing(body):
    """Read only the crosswalk entry in the agency's public metadata inventory."""
    catalog = json.loads(body.decode("utf-8-sig"))
    items = catalog["dataset"]
    print("Dataset descriptions:", len(items))
    for item in items:
        title = item["title"].lower()
        links = HUD_PRODUCT_LINKS.findall(json.dumps(item))
        if any(term in title for term in HUD_TITLE_TERMS) or links:
            print("Title:", item["title"])
            for link in sorted(set(links)):
                print("Publisher crosswalk reference:", link)



def main():
    """Fetch headers, inspect documentation, or preserve one approved small response."""
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("address")
    parser.add_argument("--save", help="New file name inside the evidence directory")
    parser.add_argument("--row", choices=tuple(EVIDENCE_BY_ROW), type=int, default=1,
                        help="Candidate row whose evidence directory receives the file")
    parser.add_argument("--head", action="store_true")
    arguments = parser.parse_args()
    address = urlsplit(arguments.address)
    if address.scheme != "https" or address.netloc not in HOSTS or address.query or address.fragment:
        parser.error("Use a public HTTPS address on an approved host without credentials or a query.")
    if arguments.row == 6 and address.netloc not in ROBOTS:
        parser.error("Only Census Bureau website and file hosts publish the Gazetteer files.")
    if address.netloc in HUD_HOSTS and arguments.row != 4:
        parser.error("Only row 4 may request HUD crosswalk documentation.")
    if address.netloc == OMB_HOST and arguments.row != 3:
        parser.error("Only row 3 may request OMB policy or bulletin pages.")
    if address.netloc in ROBOTS_ONLY and address.path != "/robots.txt":
        parser.error("Only the robots file may be requested on this host.")
    if arguments.save and not re.fullmatch(r"[a-zA-Z0-9_.-]+", arguments.save):
        parser.error("Use a file name, not a path.")
    # Also enforce the saved host policy. Re-read current terms and robots before a rerun.
    if address.path != "/robots.txt":
        policy = RobotFileParser()
        policies = ROBOTS_BY_ROW[arguments.row]
        robots_file = policies[address.netloc]
        catalog_index_only = False
        if address.netloc in HUD_HOSTS:
            # A challenge page or an empty HTTP 202 is evidence, not a usable policy.
            metadata_path = robots_file.with_suffix(robots_file.suffix + ".json")
            if not metadata_path.exists():
                parser.error("No saved robots policy for this HUD host.")
            reply = json.loads(metadata_path.read_text())
            catalog_index_only = (
                address.netloc == HUD_OPEN_DATA_HOST
                and address.path in HUD_CATALOG_PATHS
                and reply["status"] == 404
            )
            if not catalog_index_only and (reply["status"] != 200
                                           or not reply["content_type"].startswith("text/plain")):
                parser.error("No readable robots policy for this HUD host.")
        # A 404 on data.hud.gov supplies no rules. Inspect only its named catalog pages.
        if not catalog_index_only:
            policy.parse(robots_file.read_text().splitlines())
            if not policy.can_fetch(USER_AGENT, arguments.address):
                parser.error("Disallowed by the saved robots file.")
    method = "HEAD" if arguments.head else "GET"
    request = Request(arguments.address, headers=HEADERS, method=method)
    opener = build_opener(NoRedirect())
    try:
        response = opener.open(request, timeout=TIMEOUT_SECONDS)
    except HTTPError as error:
        # A missing robots file or a moved page is itself evidence. Do not retry here.
        response = error
    with response:
        metadata = {
            "address": arguments.address,
            "utc": datetime.now(UTC).isoformat(timespec="seconds"),
            "method": method,
            "status": response.status,
            "content_type": response.headers.get("Content-Type"),
            "content_length": response.headers.get("Content-Length"),
        }
        if response.headers.get("Location"):
            target = urlsplit(response.headers["Location"])
            if target.netloc in HOSTS and not target.query and not target.fragment:
                print("Redirect:", target.geturl(), file=sys.stderr)
            else:
                print("Redirect not followed.", file=sys.stderr)
        if (method == "GET" and metadata["content_length"] is not None
                and int(metadata["content_length"]) > LIMIT):
            raise ValueError("Response exceeds access-test limit. Request headers instead.")
        body = response.read(LIMIT + 1)
        if len(body) > LIMIT:
            raise ValueError("Response exceeded access-test limit. Nothing saved.")
        metadata["bytes"] = len(body)
        metadata["sha256"] = hashlib.sha256(body).hexdigest()
        serialized = json.dumps(metadata, indent=2) + "\n"
        print(serialized, file=sys.stderr)
        # Preserve only the two investigated robots failure modes, never a login page.
        is_robots_failure = address.path == "/robots.txt" and (
            (address.netloc == HUD_HOST and response.status == 202 and not body)
            or (address.netloc == HUD_OPEN_DATA_HOST and response.status == 404)
        )
        if response.status != 200 and not (arguments.save and is_robots_failure):
            raise SystemExit(f"HTTP {response.status}. No evidence file written.")
        if method == "GET" and metadata["content_length"] is not None:
            if int(metadata["content_length"]) != len(body):
                raise ValueError("Incomplete response. Nothing saved.")
        if arguments.save:
            destination = EVIDENCE_BY_ROW[arguments.row] / arguments.save
            with destination.open("xb") as output:
                output.write(body)
            with Path(str(destination) + ".json").open("x") as output:
                output.write(serialized)
        if is_robots_failure:
            raise SystemExit(f"HTTP {response.status}. Saved the failure, not a robots policy.")
        if method == "GET" and metadata["content_type"]:
            media_type = response.headers.get_content_type()
            if arguments.address in HUD_CATALOG_ADDRESSES:
                describe_hud_listing(body)
            elif media_type == "text/html":
                PageReader(arguments.address).feed(body.decode("utf-8", errors="replace"))
            elif media_type.startswith("text/") or media_type == "application/xml":
                print(body.decode("utf-8", errors="replace"))


if __name__ == "__main__":
    main()
