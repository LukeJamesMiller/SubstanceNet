#!/usr/bin/env python3
"""Run scoped, once-only archive discovery for HUD's published county selector."""
import argparse
from urllib.parse import urlencode
import hrsa_archive

CDX = 'https://web.archive.org/cdx/search/cdx'
TIMEMAP = 'https://web.archive.org/web/timemap/json'
AVAILABILITY = 'https://archive.org/wayback/available'
PUBLISHER = 'www.huduser.gov/portal/datasets/cp/'
TERMS = ('ia-terms-metadata',)
WINDOWS = ('2017thru2021', '2015thru2019', '2014thru2018', '2013thru2017')


def run(mode):
    """Query exact filenames or one narrow directory prefix, not previously failed requests."""
    hrsa_archive.TIMEOUT = 22
    if mode == 'prefix':
        options = dict(url=PUBLISHER + '201', matchType='prefix', output='json',
                       fl='timestamp,original,statuscode,mimetype,digest,length', limit=50)
        options['filter'] = ['statuscode:200', r'original:.*\/(2017thru2021|201[345]thru201[789])-050-csv\.zip([?].*)?$', '!mimetype:text/html']
        hrsa_archive.fetch('cdx-missing-county-selector', CDX + '?' + urlencode(options, doseq=True), 'robots-wayback', TERMS)
    elif mode == 'timemap':
        target = 'https://' + PUBLISHER + WINDOWS[0] + '-050-csv.zip'
        hrsa_archive.fetch('timemap-2017thru2021', TIMEMAP + '?' + urlencode({'url': target}), 'robots-wayback', TERMS)
    else:
        for edition in WINDOWS[1:]:
            target = 'https://' + PUBLISHER + edition + '-050-csv.zip'
            query = urlencode(dict(url=target, timestamp='20241113'))
            hrsa_archive.fetch(f'available-{edition}', AVAILABILITY + '?' + query, 'robots-archive', TERMS)


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('mode', choices=('prefix', 'timemap', 'availability'))
    run(parser.parse_args().mode)
