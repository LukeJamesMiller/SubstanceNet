"""Verify what the public documentation establishes about the two state maps, offline."""

import json

from access_test.row_10.probe import reviewed_body
from access_test.row_15.probe import RESOURCES, ROOT

MEDICINES = ('buprenorphine', 'naloxone')
REQUESTS = ROOT / 'requests'
MAP_STATEMENTS = ('each of the 50 states and the District of Columbia', 'per 100 persons per year',
                  '2019–2024', 'corresponding data table', 'Note: Data are subject to change with future updates.')
POLICY_STATEMENTS = ('or have been licensed by a third party.', 'You may not change the substantive content',
                     'You must state that the material is otherwise available on the agency website for no charge.')
CALIFORNIA_TITLE = 'Medication-Assisted Treatment in Medi-Cal for Opioid Use Disorders, by County'
STUDY_TITLE = 'Vital Signs: Pharmacy-Based Naloxone Dispensing — United States, 2012–2018'
SYNDICATION_TITLES = {'buprenorphine': [], 'naloxone': [STUDY_TITLE]}


def saved_json(resource):
    """Use only the original, hash-verified reply to this named request."""
    return json.loads(reviewed_body(ROOT, resource, RESOURCES))


def excerpt(resource, page):
    """Select the exact page's public search excerpt and remove its search-term highlighting."""
    entry = saved_json(resource)
    address = RESOURCES[page][1]
    assert any(document['url'] == address for document in entry['response']['docs'])
    passages = entry['highlighting'][address]['strippedContent']
    return ' '.join(passages).replace('<b>', '').replace('</b>', '')


def check_map(medicine):
    """Verify state, period and route statements. Do not interpret any excerpt as a data export."""
    page = medicine + '-map'
    text = excerpt(medicine + '-search', page)
    assert all(statement in text for statement in MAP_STATEMENTS)
    assert 'county' not in text.lower() and 'counties' not in text.lower()
    assert 'Click on a state' in text and 'State ' + medicine + ' dispensing rates.' in text
    reply = json.loads((REQUESTS / (page + '.json')).read_bytes())
    assert reply['address'] == RESOURCES[page][1] and reply['method'] == 'HEAD'
    assert reply['status'] == 403 and reply['bytes'] == 0 and not reply['body_saved']


def check_catalogs(medicine):
    """Distinguish unrelated catalog records from alternate routes to the state maps."""
    for name in ('portal-' + medicine, 'portal-' + medicine + '-broad'):
        result = saved_json(name)
        assert result['resultSetSize'] == 0 and result['results'] == []
    result = saved_json('hhs-' + medicine)
    assert result['resultSetSize'] == len(result['results']) == 1
    assert result['results'][0]['resource']['name'] == CALIFORNIA_TITLE
    result = saved_json('syndication-' + medicine)
    titles = [item['name'] for item in result['results']]
    assert result['meta']['pagination']['total'] == len(titles)
    assert titles == SYNDICATION_TITLES[medicine]


def main():
    """Check both medicines independently and verify the extra conditions in the policy excerpt."""
    for medicine in MEDICINES:
        check_map(medicine)
        check_catalogs(medicine)
        print(medicine + ': state coverage, years, revision note and route discovery verified.')
    policy = excerpt('notice-rights', 'cdc-materials')
    assert all(statement in policy for statement in POLICY_STATEMENTS)
    print('CDC policy excerpt verified. No state table requested.')


if __name__ == '__main__':
    main()
