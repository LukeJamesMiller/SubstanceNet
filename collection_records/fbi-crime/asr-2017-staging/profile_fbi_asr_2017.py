"""Profile all native record widths, delimiters, shift markers and record types offline."""
from collections import Counter
import json
from pathlib import Path
import sys
from zipfile import ZipFile

WIDTH = 471
PRODUCT_WIDTH = {'ASR12MON': WIDTH, 'ASR1MON': WIDTH, 'ASR6MON': WIDTH, 'ASRMONTHLY': WIDTH}


def profile(path):
    """Read all ZIP members to EOF and measure shape before choosing an adapter."""
    result = {}
    with ZipFile(path) as archive:
        for info in archive.infolist():
            product = info.filename.split('_')[1]
            lengths, shape, markers, months, years, non_ascii = (Counter() for _ in range(6))
            size = 0
            with archive.open(info) as stream:
                for line in stream:
                    size += len(line)
                    delimiter = 'CRLF' if line.endswith(b'\r\n') else 'LF' if line.endswith(b'\n') else 'none'
                    record = line.removesuffix(b'\n').removesuffix(b'\r')
                    width = len(record)
                    lengths[f'{width}:{delimiter}'] += 1
                    if not record.isascii():
                        non_ascii[str(width)] += 1
                    monthly = product == 'ASRMONTHLY'
                    shift = int(monthly and width == PRODUCT_WIDTH[product] + 1)
                    position = 13 + shift
                    if monthly:
                        month = record[position:position + 2]
                        months[month.decode('ascii', 'backslashreplace')] += 1
                        year = record[position + 2:position + 4]
                        kind = 'agency_header' if month == b'00' else 'monthly_header' if record[position+4:position+7] == b'000' else 'offense_detail'
                        if shift:
                            markers[record[12:14].decode('ascii', 'backslashreplace')] += 1
                    else:
                        year = record[13:15]
                        kind = 'agency_header' if record[22:25] == b'000' else 'offense_detail'
                    years[year.decode('ascii', 'backslashreplace')] += 1
                    shape[f'{width}:{kind}'] += 1
            if size != info.file_size:
                raise ValueError(f'Member size mismatch: {info.filename}')
            result[info.filename] = {'bytes': size, 'crc32': f'{info.CRC:08x}', 'lengths': lengths, 'shape': shape,
                                     'shift_markers': markers, 'month_labels': months, 'year_labels': years,
                                     'non_ascii_records': non_ascii}
    return result


if __name__ == '__main__':
    print(json.dumps(profile(Path(sys.argv[1])), indent=2, sort_keys=True))
