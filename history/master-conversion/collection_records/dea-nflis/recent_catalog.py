"""Inventory the public NFLIS-Drug publication categories, not the registered DQS."""
import json
import re
import time
from html import unescape
from http.cookiejar import CookieJar
from pathlib import Path
from urllib.parse import quote, urlsplit
from urllib.request import HTTPCookieProcessor, build_opener

from publication_filter import ADDRESS, FILTERS, FORM, SEARCH, TABLE, Form, signed_out_request
from probe import NoRedirect

PUBLIC_PROGRAM = '1'
START_PUBLICATION_YEAR = '2023'
END_PUBLICATION_YEAR = '2026'
SELECTION = f'Program: NFLIS-Drug only. Publication years {START_PUBLICATION_YEAR}–{END_PUBLICATION_YEAR}. All report categories.'
PAGE_SIZE = 15
VIEW = re.compile(rb'<update\b[^>]*id="[^"]*javax\.faces\.ViewState[^"]*"[^>]*><!\[CDATA\[(.+?)\]\]>', re.S)
PAGE_COUNT = re.compile(rb'(\d+)-(\d+) of (\d+) records')
ROW = re.compile(r'<tr\b[^>]*\bdata-ri="\d+"[^>]*>(.*?)</tr>', re.S)
CELL = re.compile(r'<td\b[^>]*>(.*?)</td>', re.S)
TAG = re.compile(r'<[^>]+>')
LINK = re.compile(r"window.open\('([^?'\n]+)")
OUTPUT = Path(__file__).resolve().parent / 'recent-catalog.json'


def parse_rows(body):
    """Keep each publisher title, type, release month and public document address."""
    records = []
    for row_body in ROW.findall(body.decode('utf-8')):
        cells = CELL.findall(row_body)
        assert len(cells) >= 4, 'Incomplete catalog row'
        values = [unescape(TAG.sub('', cell)).strip() for cell in cells[:4]]
        link = LINK.search(row_body)
        address = None
        if link:
            literal = unescape(link.group(1)).replace(r'\/', '/').replace(r'\-', '-')
            parts = urlsplit(literal)
            assert parts.netloc == urlsplit(ADDRESS).netloc and parts.scheme == 'https'
            assert parts.path.startswith('/nflisdata/docs/'), 'Unexpected publication path'
            address = quote(literal, safe=':/%()')
        records.append(dict(zip(('program', 'category', 'title', 'publication_month', 'address'), (*values, address))))
    return records


def run():
    """Submit the ordinary signed-out search and traverse its returned pages."""
    opener = build_opener(NoRedirect(), HTTPCookieProcessor(CookieJar()))
    status, body = signed_out_request(opener, 'recent-form', 'GET')
    assert status == 200
    # Retain all publication categories using their checked inputs from the same form.
    class AllCategoriesForm(Form):
        """Keep the other publisher category controls skipped by the ZIP-only parser."""
        def handle_starttag(self, name, attributes):
            """Collect each checked publication category and ordinary form field."""
            attrs = dict(attributes)
            if name == 'input' and self.form_open and attrs.get('name') == FILTERS + 'pubType' and 'checked' in attrs:
                self.fields.append((attrs['name'], attrs['value']))
                return
            super().handle_starttag(name, attributes)

    form = AllCategoriesForm()
    form.feed(body.decode())
    fields = [(name, value) for name, value in form.fields if name != FILTERS + 'pgmType' or value == PUBLIC_PROGRAM]
    assert sum(name == FILTERS + 'pubType' for name, _ in fields) == 10
    assert (FILTERS + 'pgmType', PUBLIC_PROGRAM) in fields
    assert any(name.endswith('.ViewState') and value for name, value in fields)
    fields.extend((
        ('javax.faces.partial.ajax', 'true'), ('javax.faces.source', SEARCH),
        ('javax.faces.partial.execute', '@all'), ('javax.faces.partial.render', TABLE + ' ' + FORM + ':messages'),
        (SEARCH, SEARCH), (FILTERS + 'fromYear', START_PUBLICATION_YEAR), (FILTERS + 'toYear', END_PUBLICATION_YEAR),
    ))
    time.sleep(1)
    status, body = signed_out_request(opener, 'recent-filter', 'POST', fields, SELECTION)
    assert status == 200
    paginator = PAGE_COUNT.search(body)
    assert paginator, 'No catalog paginator in response'
    first, last, total = map(int, paginator.groups())
    records = parse_rows(body)
    assert first == 1 and len(records) == last, 'First-page row count mismatch'
    cursor_fields = [(name, value) for name, value in fields if name == FORM or name.endswith('.ClientWindow')]
    for offset in range(last, total, PAGE_SIZE):
        view = VIEW.search(body)
        assert view, 'The page omitted updated form state'
        fields = cursor_fields + [
            ('javax.faces.ViewState', view.group(1).decode()), ('javax.faces.partial.ajax', 'true'),
            ('javax.faces.source', TABLE), ('javax.faces.partial.execute', TABLE), ('javax.faces.partial.render', TABLE),
            ('javax.faces.behavior.event', 'page'), ('javax.faces.partial.event', 'page'), (TABLE + '_pagination', 'true'),
            (TABLE + '_first', str(offset)), (TABLE + '_rows', str(PAGE_SIZE)), (TABLE + '_skipChildren', 'true'),
            (TABLE + '_encodeFeature', 'true'),
        ]
        time.sleep(1)
        status, body = signed_out_request(opener, f'recent-offset-{offset}', 'POST', fields, f'{SELECTION} Offset {offset}.')
        assert status == 200
        page = parse_rows(body)
        assert len(page) == min(PAGE_SIZE, total - offset), 'Page row count mismatch'
        records.extend(page)
    assert all(record['program'] == 'NFLIS-Drug' for record in records), 'Program filter not applied'
    assert len({(record['title'], record['publication_month']) for record in records}) == total, 'Duplicate publication rows'
    OUTPUT.write_text(json.dumps(records, indent=2, ensure_ascii=False) + '\n')


if __name__ == '__main__':
    run()
