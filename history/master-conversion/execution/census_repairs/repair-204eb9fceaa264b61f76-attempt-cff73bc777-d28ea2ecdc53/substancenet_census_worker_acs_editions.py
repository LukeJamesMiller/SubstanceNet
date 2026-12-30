"""Bind edition-specific ACS metadata without opening remote payloads."""
import re
from collections import defaultdict

SIDECAR = re.compile(r'native-originals/(20(?:1[7-9]|2[0-3]))/([^/]+)\.sidecar\.json')
DICTIONARY = re.compile(r'native-originals/(20(?:1[7-9]|20))/sequence-dictionary\.json\.gz')


def bind(assets, documents, schema, table):
    editions = defaultdict(dict)
    for path, (doc, ref) in documents.items():
        if match := SIDECAR.fullmatch(path):
            year, name = match.groups()
            target = assets.get(f'native-{year}/{name}')
            if (target and target.get('sha256') and target['sha256'] == doc.get('sha256')
                    and doc.get('file_name') == name and doc.get('year') == int(year)
                    and doc.get('status') == 'complete'):
                editions[year][name] = target, doc, doc.get('profile', {}), ref
    for year, entries in editions.items():
        template = f'{year}_5yr_Summary_FileTemplates.zip'
        dictionary, dictionary_ref = documents.get(f'native-originals/{year}/sequence-dictionary.json.gz', ({}, None))
        geography = dictionary.get('geography', {})
        geo_schema = None
        if template in entries:
            target, _, profile, ref = entries[template]
            members = profile.get('member_names', [])
            if members and len(members) == profile.get('members'):
                target['census_documentary_disposition'] = {
                    'reason': 'Native workbook templates document this edition, not observation tables.',
                    'evidence': [ref], 'recorded_archive_profile': profile}
                if geography.get('member') in members and geography.get('fields'):
                    geo_schema = schema(geography['fields'], dictionary_ref, labels=geography.get('labels'), default_type='text')
        for name, (target, doc, profile, ref) in entries.items():
            fields = profile.get('fields')
            if name in {f'ACS{year}5YR_Table_Shells.txt', f'Geos{year}5YR.txt'} and fields:
                table(target, schema(fields, ref, default_type='text'), doc, ref,
                      count=profile.get('following_records'), schema_binding='Recorded native pipe-delimited header')
            if name == f'{year}_ACS_Geography_Files.zip' and geo_schema:
                members = profile.get('member_names', [])
                csv = [m for m in members if re.fullmatch(rf'g{year}5[a-z]{{2}}\.csv', m, re.I)]
                if csv:
                    table(target, geo_schema, doc, ref, label='geography CSV partitions', members=csv,
                          recorded_archive_profile=profile, schema_binding='Edition geography workbook named in matched template archive',
                          representation_scope='Documented CSV layout; counts and alternate TXT/XLSX layouts unverified')
            if name not in {'All_Geographies_Not_Tracts_Block_Groups.tar', 'All_Geographies_Not_Tracts_Block_Groups.zip'}:
                continue
            groups = defaultdict(list)
            geo_members = []
            containers = set(profile.get('sequence_containers', []))
            for member in profile.get('member_names', []):
                container, _, leaf = member.rpartition('!')
                base = leaf.rsplit('/', 1)[-1]
                if container in containers and (match := re.fullmatch(rf'([em]){year}5[a-z]{{2}}(\d{{4}})000\.txt', base, re.I)):
                    groups[(match[2], match[1].lower())].append(member)
                elif container in containers and re.fullmatch(rf'g{year}5[a-z]{{2}}\.csv', base, re.I):
                    geo_members.append(member)
            sequences = dictionary.get('sequences', {})
            definitions = {key: sequences.get(key[0], {}).get(key[1], {}) for key in groups}
            if (not groups or sum(map(len, groups.values())) != 2 * profile.get('sequence_pairs', 0)
                    or not all(value.get('fields') for value in definitions.values())):
                continue
            for (sequence, kind), members in groups.items():
                definition = definitions[sequence, kind]
                table(target, schema(definition['fields'], dictionary_ref, labels=definition.get('labels'), default_type='text'),
                      doc, ref, label=f'sequence {sequence} {kind}', members=members,
                      schema_binding='Edition, estimate/margin and sequence matched to recorded archive members',
                      representation_scope='Native sequence partitions; record counts and actual observation coverage unverified')
            if geo_schema and geo_members:
                table(target, geo_schema, doc, ref, label='embedded geography CSV partitions', members=geo_members,
                      representation_scope='Documented CSV layout; counts and alternate layouts unverified')
