"""Read the regular-sector Workbook stream of the verified FY 2018 CFB file."""
from struct import unpack_from

CFB_SIGNATURE = bytes.fromhex('d0cf11e0a1b11ae1')
END_OF_CHAIN = 0xfffffffe
SECTOR_SIZE = 512
DIRECTORY_SIZE = 128
EOF = 0x000a
BOF = 0x0809


def workbook_stream(body):
    """Extract one regular Workbook stream, rejecting unsupported OLE layouts."""
    if body[:8] != CFB_SIGNATURE or unpack_from('<4H', body, 24) != (62, 3, 65534, 9):
        raise ValueError('Expected CFB version 3 with 512-byte little-endian sectors')
    if len(body) % SECTOR_SIZE:
        raise ValueError('Invalid sector alignment')
    _, fat_count, first_directory, _, mini_cutoff, _, _, _, difat_count = unpack_from('<9I', body, 40)
    if difat_count or not 0 < fat_count <= 109 or mini_cutoff != 4096:
        raise ValueError('Unexpected compound-file FAT layout')
    sector_count = len(body) // SECTOR_SIZE - 1

    def sector(index):
        """Address a physical sector without including the CFB header."""
        if not 0 <= index < sector_count:
            raise ValueError('CFB sector outside file')
        start = (index + 1) * SECTOR_SIZE
        return body[start:start + SECTOR_SIZE]

    fat_sectors = unpack_from(f'<{fat_count}I', body, 76)
    if len(set(fat_sectors)) != fat_count:
        raise ValueError('Duplicate FAT sector')
    fat = []
    for index in fat_sectors:
        fat.extend(unpack_from('<128I', sector(index)))
    if len(fat) < sector_count or any(fat[index] != 0xfffffffd for index in fat_sectors):
        raise ValueError('Invalid sector allocation table')

    def chain(first):
        """Follow a FAT chain and reject cycles and invalid physical positions."""
        visited = set()
        blocks = []
        current = first
        while current != END_OF_CHAIN:
            if current in visited:
                raise ValueError('CFB sector cycle')
            blocks.append(sector(current))
            visited.add(current)
            current = fat[current]
        return b''.join(blocks)

    directory = chain(first_directory)
    streams = {}
    for offset in range(0, len(directory), DIRECTORY_SIZE):
        name_length, kind = unpack_from('<HB', directory, offset + 64)
        if kind not in (2, 5):
            continue
        if not 2 <= name_length <= 64 or name_length % 2:
            raise ValueError('Bad CFB directory entry name')
        name = directory[offset:offset + name_length - 2].decode('utf-16-le')
        if name in streams:
            raise ValueError('Duplicate CFB directory entry name')
        streams[name] = unpack_from('<IQ', directory, offset + 116)
    first, size = streams['Workbook']
    allocated = chain(first)
    if size < mini_cutoff or not 0 <= len(allocated) - size < SECTOR_SIZE:
        raise ValueError('Workbook stream size disagrees with allocated sectors')
    return allocated[:size], streams


def records(stream, start, substream):
    """Yield exact BIFF8 record payloads from the requested substream."""
    offset = start
    if unpack_from('<H2xHH', stream, offset) != (BOF, 0x0600, substream):
        raise ValueError('Unexpected BIFF8 BOF')
    while offset + 4 <= len(stream):
        code, size = unpack_from('<HH', stream, offset)
        begin = offset + 4
        offset = begin + size
        if offset > len(stream):
            raise ValueError('Truncated BIFF8 record')
        yield code, stream[begin:offset]
        if code == EOF:
            if size:
                raise ValueError('Malformed BIFF8 EOF')
            return
    raise ValueError('Missing BIFF8 EOF')



# BIFF8 records used by this edition's one worksheet.
DIMS, LABELSST, NUMBER, RK, MULRK = 0x200, 0xfd, 0x203, 0x27e, 0xbd
SHEET_STRUCTURAL = {0x809, 0x20b, 0xd, 0xc, 0xf, 0x11, 0x10, 0x5f,
                    0x2a, 0x2b, 0x82, 0x80, 0x225, 0x81, 0x14, 0x15,
                    0x83, 0x84, 0xa1, 0x55, 0x208, 0xd7, 0x34, 0x23e, 0x1d, EOF}
EXPECTED_RECORD_COUNTS = {LABELSST: 33403, NUMBER: 4751, RK: 9522, MULRK: 14236}
SHEET = 'FMR18_INFO'
HEIGHT = 4770
WIDTH = 20
WORKBOOK_LENGTH = 1467371


def physical_cells(stream):
    """Read physical cell encodings and style indexes before decoding values."""
    from collections import Counter

    globals_records = list(records(stream, 0, 5))
    sheets = [data for code, data in globals_records if code == 0x85]
    names = [data for code, data in globals_records if code == 0x18]
    formats = [unpack_from('<HH', data)[1] for code, data in globals_records if code == 0xe0]
    sst = [unpack_from('<II', data) for code, data in globals_records if code == 0xfc]
    if len(sheets) != 1 or sheets[0][4:] != bytes((0, 0, len(SHEET), 0)) + SHEET.encode():
        raise ValueError('Expected one visible worksheet with the FY 2018 title')
    if len(names) != 1 or names[0][15:25] != SHEET.encode() or len(formats) != 23 or sst != [(33403, 14781)]:
        raise ValueError('Unexpected defined name, XF table, or shared-string counts')
    if len(stream) != WORKBOOK_LENGTH or any(code == 0x2f for code, _ in globals_records):
        raise ValueError('Unexpected Workbook stream length or encryption')
    cells = {}
    counts = Counter()
    dimensions = []

    def add(row, column, kind, style, bits):
        """Reject duplicate, out-of-bounds or unknown-style cells."""
        if (row, column) in cells or not (0 <= row < HEIGHT and 0 <= column < WIDTH and style < len(formats)):
            raise ValueError(f'Invalid physical coordinate or style: {row}, {column}, {style}')
        cells[row, column] = (kind, style, formats[style], bits.hex())

    offset = unpack_from('<I', sheets[0])[0]
    for code, data in records(stream, offset, 0x10):
        if code == DIMS:
            dimensions.append(unpack_from('<IIHHH', data))
        elif code in EXPECTED_RECORD_COUNTS:
            counts[code] += 1
            if code == MULRK:
                row, first = unpack_from('<HH', data)
                last = unpack_from('<H', data, len(data) - 2)[0]
                if last < first or len(data) != 6 + (last - first + 1) * 6:
                    raise ValueError('Invalid MULRK cell group')
                for column in range(first, last + 1):
                    position = 4 + (column - first) * 6
                    style = unpack_from('<H', data, position)[0]
                    add(row, column, 'MULRK', style, data[position + 2:position + 6])
            else:
                if len(data) != (14 if code == NUMBER else 10):
                    raise ValueError('Invalid scalar BIFF cell record length')
                row, column, style = unpack_from('<HHH', data)
                kind = {LABELSST: 'LABELSST', NUMBER: 'NUMBER', RK: 'RK'}[code]
                add(row, column, kind, style, data[6:])
        elif code not in SHEET_STRUCTURAL:
            raise ValueError(f'Unknown worksheet record: {code:#x}; do not discard cells or formulas')
    if dimensions != [(0, HEIGHT, 0, WIDTH, 0)] or counts != EXPECTED_RECORD_COUNTS:
        raise ValueError('Unexpected worksheet dimensions or cell-record counts')
    return cells, {hex(code): count for code, count in counts.items()}
