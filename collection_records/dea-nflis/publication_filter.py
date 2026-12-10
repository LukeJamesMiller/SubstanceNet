"""Use the signed-out Publications search form to inventory Public Data Sets."""
import hashlib
import json
import time
import re
from datetime import datetime, timezone
from html.parser import HTMLParser
from http.cookiejar import CookieJar
from urllib.error import HTTPError, URLError
from urllib.parse import urlencode
from urllib.request import HTTPCookieProcessor, Request, build_opener

from probe import (
    CAP, EVIDENCE, HEADER_NAMES, LEDGER, REQUEST_LIMIT, TIMEOUT, USER_AGENT,
    NoRedirect, allowed, guard, history, public_website_copy,
)

ADDRESS = 'https://www.nflis.deadiversion.usdoj.gov/publicationsRedesign.xhtml'
FORM = 'publications_form'
FILTERS = FORM + ':AccordianFilters:'
SEARCH = FORM + ':btnSearch'
TABLE = FORM + ':publications_table'
PUBLIC_DATA = '82'


class Form(HTMLParser):
    """Extract the named signed-out form fields in memory."""
    def __init__(self):
        super().__init__()
        self.form_open = False
        self.fields = []

    def handle_starttag(self, name, attributes):
        """Collect input controls that the signed-out browser submits."""
        attrs = dict(attributes)
        if name == 'form':
            self.form_open = attrs.get('id') == FORM
        if name != 'input' or not self.form_open or 'name' not in attrs:
            return
        field = attrs['name']
        value = attrs.get('value') or ''
        if field == FILTERS + 'pubType' and value != PUBLIC_DATA:
            return
        if attrs.get('type') == 'checkbox' and 'checked' not in attrs:
            return
        self.fields.append((field, value))

    def handle_endtag(self, name):
        """End collection on exit from the named form."""
        if name == 'form':
            self.form_open = False


def signed_out_request(opener, label, method, fields=None, selection=None):
    """Request documentation only; never persist cookies or POST values."""
    records = history()
    assert len(records) < REQUEST_LIMIT and allowed(ADDRESS, records)
    assert all(entry['label'] != label for entry in records)
    headers = {'User-Agent': USER_AGENT, 'Accept-Encoding': 'identity'}
    data = None
    if fields is not None:
        data = urlencode(fields).encode()
        headers.update({'Faces-Request': 'partial/ajax', 'X-Requested-With': 'XMLHttpRequest', 'Referer': ADDRESS})
    metadata = {'label': label, 'method': method, 'url': ADDRESS, 'started_utc': datetime.now(timezone.utc).isoformat()}
    if fields is not None:
        metadata['selection'] = selection or 'Report Type: Public Data Sets only. All program types. No year or title filter.'
        if label == 'inventory-page-two':
            metadata['selection'] += ' Next page from row offset 15.'
    request = Request(ADDRESS, data=data, method=method, headers=headers)
    try:
        try:
            response = opener.open(request, timeout=TIMEOUT)
        except HTTPError as error:
            response = error
        with response:
            metadata['status'] = response.code
            metadata['headers'] = {name: response.headers[name] for name in HEADER_NAMES if name in response.headers and not guard(response.headers[name].encode())}
            if int(response.headers.get('Content-Length') or '0') > CAP:
                raise ValueError('Advertised response exceeds cap')
            raw = response.read(CAP + 1)
            if len(raw) > CAP:
                raise ValueError('Response exceeded cap')
            public = public_website_copy(raw, label, metadata)
            suffix = '.sanitized.body' if 'redactions' in metadata else '.body'
            saved = EVIDENCE / (label + suffix)
            saved.write_bytes(public)
            metadata.update(file='evidence/' + saved.name, bytes=len(public), sha256=hashlib.sha256(public).hexdigest())
            return response.code, raw
    except (URLError, OSError, ValueError) as error:
        metadata['error'] = type(error).__name__
        raise RuntimeError('Inventory request stopped; see requests.json') from None
    finally:
        records.append(metadata)
        LEDGER.write_text(json.dumps(records, indent=2) + '\n')
        print(json.dumps(metadata))


def search_inventory():
    """Perform one page load and one ordinary, anonymous Search submission."""
    opener = build_opener(NoRedirect(), HTTPCookieProcessor(CookieJar()))
    status, body = signed_out_request(opener, 'inventory-paging-form', 'GET')
    assert status == 200, 'Public inventory form did not load'
    form = Form()
    form.feed(body.decode())
    assert (FILTERS + 'pubType', PUBLIC_DATA) in form.fields
    assert any(name.endswith('.ViewState') and value for name, value in form.fields)
    form.fields.extend((
        ('javax.faces.partial.ajax', 'true'),
        ('javax.faces.source', SEARCH),
        ('javax.faces.partial.execute', '@all'),
        ('javax.faces.partial.render', TABLE + ' ' + FORM + ':messages'),
        (SEARCH, SEARCH),
        (FILTERS + 'fromYear', ''),
        (FILTERS + 'toYear', ''),
    ))
    time.sleep(1)
    status, filtered_body = signed_out_request(opener, 'inventory-paging-filter', 'POST', form.fields)
    assert status == 200 and b'1-15 of 16 records' in filtered_body, 'Unexpected filtered table'
    view_pattern = rb'<update\b[^>]*id="[^"]*javax\.faces\.ViewState[^"]*"[^>]*><!\[CDATA\[(.+?)\]\]>'
    view_match = re.search(view_pattern, filtered_body, re.S)
    assert view_match, 'Filtered inventory omitted the updated form state'
    fields = [(name, value) for name, value in form.fields if name == FORM or name.endswith('.ClientWindow')]
    fields.extend((
        ('javax.faces.ViewState', view_match.group(1).decode()),
        ('javax.faces.partial.ajax', 'true'),
        ('javax.faces.source', TABLE),
        ('javax.faces.partial.execute', TABLE),
        ('javax.faces.partial.render', TABLE),
        ('javax.faces.behavior.event', 'page'),
        ('javax.faces.partial.event', 'page'),
        (TABLE + '_pagination', 'true'),
        (TABLE + '_first', '15'),
        (TABLE + '_rows', '15'),
        (TABLE + '_skipChildren', 'true'),
        (TABLE + '_encodeFeature', 'true'),
    ))
    time.sleep(1)
    status, paged_body = signed_out_request(opener, 'inventory-page-two', 'POST', fields)
    assert status == 200 and b'2016 Public Data' in paged_body, 'Final row was not returned' 


if __name__ == '__main__':
    search_inventory()
