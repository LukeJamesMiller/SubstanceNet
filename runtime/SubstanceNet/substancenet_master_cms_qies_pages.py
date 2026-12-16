"""Exact frozen CMS POS QIES publisher pages, not request or QA JSON."""

SOURCE_ROW = 29
FAMILY = 'row-29-qies-publisher-pages'
ASSET_ID = 'row-29-asset-f2ccb339404b0734f0af9114'
SCHEMA_ID = 'row-29-schema-faa6207aba0ef55490b7cadc'
SOURCE = 'snapshots/first-2025-12/row_29/first-2025-12-cms-qies-2025-01-01-api-pages.zip'
CAPTURE_RECEIPT = 'snapshots/first-2025-12/row_29/api-pages/qies-2025-01-01.json'
SHA256 = 'edd86793c6c91ff71840b996aff62b05accfa17dc6d16a9303cd384ec98016bd'
SIZE = 26144710

# One frozen table-ID suffix and decompressed response length per member, in
# page order. The archive digest pins the complete ZIP and all member bytes.
_PAGES = (
    ('17b73cbd1f85c470584b1d7a', 23285623),
    ('ed7359e655c35e5e21008394', 23284548),
    ('1668e281831c096ce31e6786', 23442501),
    ('7d97b9c1f5ddf747bfdee22b', 23312739),
    ('81999db0c8ac6ad123f93f30', 23322194),
    ('276a6db2cad4e5266ef4a7d0', 23264764),
    ('d785ba1f0c8f1cd35acb158b', 23333653),
    ('f9f676f63f0abb1ff0fc9796', 23238169),
    ('77e2d053fd11cf58f22d0a66', 23393247),
    ('1d594176ce8c68684406db70', 23269805),
    ('9aff916b979d2e208224078e', 23403464),
    ('0463466122988431b406a0d8', 23282233),
    ('5865e6aeb99a854840bc0d35', 23369298),
    ('45a1c575ceeda1054e87788b', 23403102),
    ('6c42d91d82627d2fad4f90a3', 23410893),
    ('5e161ecc04ec9754ec1df81f', 23296034),
    ('3d5ee06d488bc427020af20e', 23402789),
    ('5988bb8e652da02beaa3cf0d', 23394246),
    ('7b57de189d71563314bb34d5', 23323015),
    ('61192256feed45f7319c33b2', 23315465),
    ('c5e5ac3c317f8bf7a0d8315a', 23303911),
    ('a63120edb37605e81ffcce14', 23331829),
    ('57df43d4e4a163224e750b8a', 23482578),
    ('af5e7cf84afac9e6856c864b', 23290046),
    ('ece2d1e081c220fa16f61219', 23277894),
    ('2ae4d0003aaca42008de046c', 23402733),
    ('f991bd5112a1c7a1cb8492cd', 23295242),
    ('42126d70c06802771ad0486f', 23357288),
    ('2e2462a5cbab4134cb887f66', 23363582),
    ('100fe8434bab8e7add5c0a74', 23362380),
    ('b8b6ce8a836f4fe31d52d22a', 23393704),
    ('c521ce9686cd76ff5320db28', 23275252),
    ('025d2b93206cded2385f41f2', 23367592),
    ('8690a0f9a889bc78133fcbaa', 23186492),
    ('9bde6c3cc2e691476eddaa70', 23338672),
    ('f7e15087cea1376b865ef515', 23316822),
    ('459e86f2c9fa9afd6b95054d', 23509820),
    ('7cf5e59a964552644d2c2059', 23254695),
    ('8fd36194037c42aa5c649d0b', 23413700),
    ('bcf061387c238427186d74e2', 23305369),
    ('f49ed443ae4dd3c666f6583e', 23428280),
    ('6357408bd91f65b00bc7064b', 23287154),
    ('0fe4bfd220f8b26c27ac3a87', 23271799),
    ('e2a045b153709e079830876e', 23359538),
    ('8bf3b105ed77d0ed1e089ab6', 23337522),
    ('38e82aaf7421958c6fcbdb0f', 23329276),
    ('c18762ce34b5ab900f747740', 23393056),
    ('85c913a6f74ead00910ede34', 23318362),
    ('de7afdde7c8b0c2e10ebc036', 23324392),
    ('2c161fc1955c091eb15bf677', 23342325),
    ('d53f61c55a713c697e7f7f15', 23322711),
    ('2e07b4768e9769034292e988', 23418518),
    ('a3629ee6755e6d23045b9bd9', 23313554),
    ('398a7c5b2556970565fc90e1', 23242372),
    ('86f76976f97231029d487bed', 23363409),
    ('89471e0675b532baabff942c', 23335694),
    ('1059faaafc66dc40140e44b1', 23148314),
    ('38e20fe69acf7b04bdf3c973', 23122729),
    ('c8653999c1ad8720d046533e', 543002),
 )

_PAGES_BY_ID = {
    'row-29-table-' + suffix: (f'pages/page-{page:05d}.json.gz', 2000 if page < 59 else 47, size)
    for page, (suffix, size) in enumerate(_PAGES, 1)
}


def selects(table):
    entry = _PAGES_BY_ID.get(table.get('table_id'))
    return (entry is not None and table.get('row') == SOURCE_ROW
            and table.get('asset_id') == ASSET_ID and table.get('schema_id') == SCHEMA_ID
            and table.get('format') == 'zip' and table.get('schema_complete') is True
            and table.get('name') == table.get('archive_member') == entry[0]
            and table.get('row_count') == entry[1])


def reader(table):
    if not selects(table):
        raise ValueError('Not an exact frozen QIES publisher member')
    member, _, response_bytes = _PAGES_BY_ID[table['table_id']]
    # Root array: one ordinal per publisher row. Without optional field paths,
    # the generic reader rejects missing, additional, and duplicate keys.
    return dict(format='json_array', encoding='utf-8', zip_member=member,
                input_compression='gzip', max_document_characters=response_bytes)
