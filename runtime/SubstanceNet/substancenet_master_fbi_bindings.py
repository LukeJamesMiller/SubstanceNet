"""Frozen NIBRS archive selectors and their existing collection Parquet parts.

Part ranges are one-based collection positions. Only version 2 includes
explicit native ordinals. Version 1 requires separate member alignment.
"""
import hashlib
from io import BytesIO
import json
from pathlib import PurePosixPath
from typing import NamedTuple
from zipfile import ZipFile


REV = '6dd302787fbf6995ac15d32c2b5fc8e37192d8e3'
PREFIX = 'snapshots/first-2025-12/row_46/'
MEMBER = 'NIBRS_SUSPECTED_DRUG.csv'
NATIVE = ('data_year', 'suspected_drug_type_id', 'property_id', 'est_drug_qty',
          'drug_measure_type_id', 'nibrs_suspected_drug_id')
ORDINARY = NATIVE + (
    'geo_type', 'geo_code', 'geo_vintage', 'period_start', 'period_end', 'variable',
    'value_as_published', 'value', 'value_flag', 'source_release', 'suspected_drug_code',
    'suspected_drug_name', 'drug_measure_code', 'drug_measure_name', 'incident_id',
    'agency_id', 'report_date_flag')
LEGACY = ORDINARY + ('incident_date_as_published',)
NUMBERED = LEGACY + (
    'source_record_number', 'drug_record_key_flag', 'property_context_flag',
    'incident_context_flag', 'agency_context_flag', 'drug_type_context_flag',
    'drug_measure_context_flag', 'incident_date_flag')


class Part(NamedTuple):
    path: str
    sha256: str
    size: int
    blob: str
    first: int
    last: int

    @property
    def name(self):
        return PurePosixPath(self.path).name

    @property
    def rows(self):
        return self.last - self.first + 1


class Binding(NamedTuple):
    asset_id: str
    name: str
    table_id: str
    schema_id: str
    archive_sha256: str
    archive_size: int
    release_id: int
    url: str
    checks_sha256: str
    checks_size: int
    member: str
    version: int
    rows: int
    fields: tuple[str, ...]
    parts: tuple[Part, ...]

    @property
    def label(self):
        return self.name.removesuffix('.zip')

    @property
    def checks(self):
        return PREFIX + self.label + '/checks.json'

    @property
    def source(self):
        return PREFIX + self.name


# The URL is the historical catalog location. Resolve downloads using the
# release asset ID and the pinned archive digest if the release tag changed.
BINDINGS = {b.asset_id: b for b in (
    Binding('row-46-asset-fac27bc9314434837f864018', 'CA-2024.zip',
            'row-46-table-65118dc7e914411370e7ada5', 'row-46-schema-051982ab26ac41d759f812d4',
            '95de37c26e80d5bf40717c4def0f7aa26a186b3af9d84fc019cd386411184324', 109411047, 861280432,
            'https://github.com/LukeJamesMiller/SubstanceNet/releases/download/untagged-cbf71ca4bf8a0b2442ef/CA-2024.zip',
            '9ab1749f758ba0c6d86d5b9e7a170fea5d987c299020b4d594e42d9e3290b279', 9305,
            'NIBRS_SUSPECTED_DRUG.csv', 2, 91687, NUMBERED, (
                Part('snapshots/first-2025-12/row_46/CA-2024/suspected-drugs-wide-00000.parquet',
                     '8b787fe0864290952e05ff97979db3874d704064d359b9ebd6c13f751ef55fa9', 2645433,
                     '4c64a4591b27296c6d5a06c3aa26a83ebb9c934d', 1, 91687),
            )),
    Binding('row-46-asset-b5f2b733a2d0abd3f84e663c', 'CA-2025.zip',
            'row-46-table-59a54f8f143d7b2ee957ad0e', 'row-46-schema-051982ab26ac41d759f812d4',
            'd7962df1af9c08025552718387ec43f9221e0d3e409229698cafd90a06f4b9a7', 117371209, 861913091,
            'https://github.com/LukeJamesMiller/SubstanceNet/releases/download/untagged-f885372f5fd75b69a733/CA-2025.zip',
            'c795aea378026469030574eb0d2f6ca7c0f17bbaf0399f2f88a1aa6a62fbf706', 9501,
            'NIBRS_SUSPECTED_DRUG.csv', 2, 105031, NUMBERED, (
                Part('snapshots/first-2025-12/row_46/CA-2025/suspected-drugs-wide-00000.parquet',
                     '29e012f3fbf0eacc6fd1401602bd4e4753293e08929081822b632dd8ddfc03e5', 2793633,
                     'fa21f0ccf6f68d09ec2ef0ae4ff80b753fecf9d5', 1, 100000),
                Part('snapshots/first-2025-12/row_46/CA-2025/suspected-drugs-wide-00001.parquet',
                     '8db40f26745aa4fb1324a67ab2e2339475cb1f27f63c00eb7f14059515263074', 147771,
                     'd407707536e87d65c9160251771167cb39148e51', 100001, 105031),
            )),
    Binding('row-46-asset-63a11a764ef63a004ce8c3a6', 'TX-2020.zip',
            'row-46-table-c34ab4ed67b23160b95fa0a8', 'row-46-schema-e0a7c62033bb2ed854c4ad19',
            'f8a4d0e6a62ec63dbe8a7491fbb7997526c32bc490d8548fe25b5d7a09fa6ad9', 103070564, 861246823,
            'https://github.com/LukeJamesMiller/SubstanceNet/releases/download/untagged-d9d8eccbf31a40f4b9d7/TX-2020.zip',
            '4c113b6355ce7bd12364461b026651f620f0f2479a71e05bffe1df615508c676', 4396,
            'TX/NIBRS_SUSPECTED_DRUG.csv', 1, 116812, LEGACY, (
                Part('snapshots/first-2025-12/row_46/TX-2020/suspected-drugs-wide-00000.parquet',
                     '17e4a1141f9b69782c7947e8a7b1fb2197657ccc962a5a3b6637bb05e2c30662', 2923385,
                     '5875b7c326c8ced1c7efcca9c7e8af8c80d995e9', 1, 100000),
                Part('snapshots/first-2025-12/row_46/TX-2020/suspected-drugs-wide-00001.parquet',
                     '45608f043b2a0c7e24d0a912508901f144088f9d363cfab4e83c9275325456b7', 484138,
                     '82037c8fefb37a4f78ffd0fdedaefdc4466262e0', 100001, 116812),
            )),
    Binding('row-46-asset-ab3956c6dc66d6c75d9888a8', 'TX-2021.zip',
            'row-46-table-40f4bbe1baf6b662770ff03e', 'row-46-schema-ae99f11d0cb04a7c774d0bb5',
            '70e81b1a08ed287ab093d2b4ca183ebf7303b6488e2f0770ebbe02b4e36697e3', 130524301, 861248172,
            'https://github.com/LukeJamesMiller/SubstanceNet/releases/download/untagged-6c19e42f4e6f4b8b9890/TX-2021.zip',
            '5e39c8bf102a46b23635aa29c8510f3394d175db32966038e0cce8996c8953f2', 4301,
            'NIBRS_SUSPECTED_DRUG.csv', 1, 153756, ORDINARY, (
                Part('snapshots/first-2025-12/row_46/TX-2021/suspected-drugs-wide-00000.parquet',
                     '989d077c18a2d2d06a6915035416e347f19bc59e3b1baf3aabd0f46ec220a70e', 2677867,
                     '0771b09a652de621aa372f454963452e64964f6f', 1, 100000),
                Part('snapshots/first-2025-12/row_46/TX-2021/suspected-drugs-wide-00001.parquet',
                     'dacfa10fb2554842dadc0986e4bee4306f8a7b8bd1bc5c5d1323dc07395cf52d', 1391968,
                     '7d88816feb7861b30afce364c611c4d2d33699ae', 100001, 153756),
            )),
    Binding('row-46-asset-5a9d087c5aa80ad20b428c33', 'TX-2022.zip',
            'row-46-table-6ce5c4c60049ba03a3f3e59c', 'row-46-schema-ae99f11d0cb04a7c774d0bb5',
            '9c2632330fda16ca292f3b32574174a5c92bb89c505661a4dcb9d3b717481224', 134834288, 861251961,
            'https://github.com/LukeJamesMiller/SubstanceNet/releases/download/untagged-0c2f45da39fddfb09a51/TX-2022.zip',
            'ac880daf6b4a8236da4b8f4c99ed785687cbc79e83273faf4689f35f1fef11a2', 4301,
            'NIBRS_SUSPECTED_DRUG.csv', 1, 156494, ORDINARY, (
                Part('snapshots/first-2025-12/row_46/TX-2022/suspected-drugs-wide-00000.parquet',
                     'd1494aca39ba59933c31d055d00807c4dcf8cd6b9584760411ad986e411f8954', 2690625,
                     '14f59fa3d0e8e8127a1058cb8091a5be1a786991', 1, 100000),
                Part('snapshots/first-2025-12/row_46/TX-2022/suspected-drugs-wide-00001.parquet',
                     'a812203d55685a4bba6771d1b297ebc021825a2019ab34ea705ad051a22e6909', 1434097,
                     'ff47be0eb6efcd2274e83c119df967add9df04cd', 100001, 156494),
            )),
    Binding('row-46-asset-bf203de54012d2eee8d3ab42', 'TX-2023.zip',
            'row-46-table-77f3e67c560cae064e48b3cb', 'row-46-schema-051982ab26ac41d759f812d4',
            '895e708876005299e0e376c599e8f74971f17b5447fcf8776443c62d709d0b70', 128089362, 861262180,
            'https://github.com/LukeJamesMiller/SubstanceNet/releases/download/untagged-a2adde3fc300e3255016/TX-2023.zip',
            '5185248ecc854b9ad79e5d11082e6dd1e29530b9e958b8bd55a9f2fb894139ee', 9587,
            'TX/NIBRS_SUSPECTED_DRUG.csv', 2, 156998, NUMBERED, (
                Part('snapshots/first-2025-12/row_46/TX-2023/suspected-drugs-wide-00000.parquet',
                     '1578cfd7ade005bbe492026501a7add53671f10b6768801bcc1b2478ccee109f', 2759114,
                     '7fc135e3f73ef6ca2e844d3fc440eb4d01e76246', 1, 100000),
                Part('snapshots/first-2025-12/row_46/TX-2023/suspected-drugs-wide-00001.parquet',
                     'a390d277bb65d578d19b18034bec125aee53c5dd26cfddc3344d547f70a408c6', 1510303,
                     'e641211deae68daab1ca0859b540f36a535b3a04', 100001, 156998),
            )),
    Binding('row-46-asset-7e234cff7164d94b52581fb2', 'TX-2024.zip',
            'row-46-table-cc80d44a86550e6560c3bea7', 'row-46-schema-051982ab26ac41d759f812d4',
            '7ff27bddd371d03efbb9c9877bb42926fd828b639b8b28fefd3767c296a62d4f', 122331744, 861619586,
            'https://github.com/LukeJamesMiller/SubstanceNet/releases/download/untagged-262cdca9821606078d24/TX-2024.zip',
            '8f16ee61ddb3f14f551636aeb39e9314415f51ba4a4c0771062724491a7c9b7e', 9508,
            'NIBRS_SUSPECTED_DRUG.csv', 2, 160320, NUMBERED, (
                Part('snapshots/first-2025-12/row_46/TX-2024/suspected-drugs-wide-00000.parquet',
                     '23569f45a05b4e415d4e54cc8061acedadbde05ff29a59cf3ec106361122573a', 2731084,
                     'b00637027ba7fbf54202ab453085503cf33dbbff', 1, 100000),
                Part('snapshots/first-2025-12/row_46/TX-2024/suspected-drugs-wide-00001.parquet',
                     'a7c34325c90450a4acbcd954b59834d7ad8447457f3c3cbe13be32cb2cadb310', 1556906,
                     '7b519b5c188df50ccfc5a4bab29cba1938eca060', 100001, 160320),
            )),
    Binding('row-46-asset-0c0fefec6c010ffa53f3ee04', 'TX-2025.zip',
            'row-46-table-217d3ea8e468c95fe2223620', 'row-46-schema-051982ab26ac41d759f812d4',
            '6e7513a0b7094b04f107ddb7d68dc3ba1fd4ea503969e2f12280216c52841d4a', 115659398, 861969707,
            'https://github.com/LukeJamesMiller/SubstanceNet/releases/download/untagged-9375ec155c0464bf848f/TX-2025.zip',
            '38470ff85e965399fbf54ab9fcd116dc5798c5b1d3fb8ad2b2569813b53b6b2a', 9478,
            'NIBRS_SUSPECTED_DRUG.csv', 2, 162125, NUMBERED, (
                Part('snapshots/first-2025-12/row_46/TX-2025/suspected-drugs-wide-00000.parquet',
                     '560fef89d860e8c9f17c78c6aecf178225b37a9f4d830641cb0016db2248d2e1', 2705047,
                     '6fb3a45a230fe387dca7ae341b3e1e0badc2d4e1', 1, 100000),
                Part('snapshots/first-2025-12/row_46/TX-2025/suspected-drugs-wide-00001.parquet',
                     '3f30722195a0f1a1f8c1f1149e53ac98e7f8116e8c9169abc05a71f71a07f08f', 1595413,
                     '20cc08617d0213d801dd122f458b97b8cba916bf', 100001, 162125),
            )),
)}


def _require(allowed, reason):
    if not allowed:
        raise ValueError(reason)


def selects(table):
    """Match only the eight whole-archive NIBRS selectors in the retained catalog."""
    if not isinstance(table, dict) or not isinstance(table.get('asset_id'), str):
        return False
    b = BINDINGS.get(table['asset_id'])
    return bool(b and table.get('row') == 46 and table.get('format') == 'zip'
                and table.get('name') == b.name and table.get('table_id') == b.table_id
                and table.get('schema_id') == b.schema_id and table.get('schema_complete') is True
                and table.get('edition') == b.label[-4:] and table.get('row_count') == b.rows
                and table.get('archive_member') is None and table.get('evidence') == [b.checks])


def _original(asset, asset_id, name, sha, size):
    return (isinstance(asset, dict) and asset.get('asset_id') == asset_id
            and asset.get('row') == 46 and asset.get('format') == 'zip'
            and asset.get('role') == 'original' and asset.get('registered') is True
            and asset.get('logical_original') is True and asset.get('acquired') is True
            and asset.get('path') == name and asset.get('evidence_reference') == PREFIX + name
            and PREFIX + name + '.sidecar.json' in (asset.get('evidence') or ())
            and asset.get('sha256') == sha and asset.get('size_bytes') == size)


def bind(table, asset):
    _require(selects(table), 'Unexpected FBI archive table')
    b = BINDINGS[table['asset_id']]
    _require(_original(asset, b.asset_id, b.name, b.archive_sha256, b.archive_size)
             and asset.get('edition') == b.label[-4:] and b.url in (asset.get('locations') or ())
             and asset.get('recorded_table_ids') == [b.table_id],
             'FBI source archive differs from the retained catalog for ' + b.name)
    return b


def verify_checks(b, raw):
    """Read only the checks.json at REV and require its exact ordered part set."""
    _require(BINDINGS.get(b.asset_id) == b and len(raw) == b.checks_size
             and hashlib.sha256(raw).hexdigest() == b.checks_sha256,
             'FBI collection checks changed for ' + b.name)
    doc = json.loads(raw)
    _require(doc['format'] == f'fbi-suspected-drugs-ordinary-v{b.version}'
             and doc['input_sha256'] == b.archive_sha256 and doc['records'] == b.rows
             and tuple(doc['fields']) == b.fields and doc['member_paths'][MEMBER] == b.member
             and tuple(x.lower() for x in doc['csv_headers'][b.member]) == NATIVE
             and (b.version == 1 or (b.version == 2 and doc.get('source_order_preserved') is True))
             and ('source_record_number' in b.fields) == (b.version == 2),
             'FBI collection layout differs for ' + b.name)
    outputs = doc['outputs']
    _require(set(outputs) == {p.name for p in b.parts}, 'FBI collection output set changed')
    next_row = 1
    for i, p in enumerate(b.parts):
        expected = PREFIX + b.label + f'/suspected-drugs-wide-{i:05d}.parquet'
        _require(p.path == expected and p.first == next_row and p.rows > 0
                 and outputs[p.name]['sha256'] == p.sha256 and outputs[p.name]['bytes'] == p.size,
                 'FBI collection part mismatch for ' + b.name)
        next_row = p.last + 1
    _require(next_row == b.rows + 1, 'Incomplete FBI collection part coverage')
    return doc


HELP_ID = 'row-46-asset-ccc1d93fabacfaa674709ab1'
HELP_NAME = 'asr-help.zip'
HELP_SHA256 = 'f66c3ef2e6d70b58509eae83b43ae13351b9b7cccd728babc7b730ddb6ad8a7d'
HELP_SIZE = 196063
HELP_MEMBERS = {
    'help/ASR MONTHLY 1980 to Current.pdf': ('pdf', 161386, 'ca02adb1'),
    'help/Record Description.pdf': ('pdf', 25115, '4424b4cc'),
    'help/ASR 12 month Record Description.doc': ('doc', 49664, '6ba8b27e'),
    'help/ASR 6+months Summarized.doc': ('doc', 49664, '7ecd57af'),
}


def is_help(asset):
    """Recognize just the ASR documentation ZIP with four recorded layout documents."""
    if not _original(asset, HELP_ID, HELP_NAME, HELP_SHA256, HELP_SIZE):
        return False
    inventory = asset.get('archive_inventory')
    if (not isinstance(inventory, dict) or inventory.get('complete_member_inventory') is not True
            or inventory.get('pending_members') != [] or asset.get('recorded_table_ids')
            or asset.get('edition') != 'Arrest Master File layout companion'):
        return False
    members = inventory.get('members')
    return (isinstance(members, list) and len(members) == len(HELP_MEMBERS)
            and all(isinstance(item, dict) and isinstance(item.get('name'), str) for item in members)
            and {item['name']: (item.get('format'), item.get('size_bytes'), item.get('crc32'))
                 for item in members} == HELP_MEMBERS)


def verify_help(asset, raw):
    """Check the exact Git ZIP bytes and directory without extracting documents."""
    _require(is_help(asset) and len(raw) == HELP_SIZE and hashlib.sha256(raw).hexdigest() == HELP_SHA256,
             'ASR documentation does not match the retained inventory')
    with ZipFile(BytesIO(raw)) as archive:
        members = [m for m in archive.infolist() if not m.is_dir()]
        _require(len(members) == len(HELP_MEMBERS) and
                 {m.filename: (m.filename.rsplit('.', 1)[-1], m.file_size, f'{m.CRC:08x}')
                  for m in members} == HELP_MEMBERS, 'Unexpected ASR layout documents')
    return True
