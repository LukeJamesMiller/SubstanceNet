"""Print text-showing operators for this specific guide and screen its Flate streams."""
from pathlib import Path
import re
import zlib

from probe import PATTERNS

GUIDE = Path(__file__).resolve().parent / 'evidence/developer-guide.pdf'
STREAM = re.compile(rb'(?:\r|\n)(\d+) 0 obj\s*(<<[^\r\n]{5,1000}>>)(?:stream\r?\n|stream\r)')
PAGE = re.compile(rb'/Contents (\d+) 0 R/CropBox')
LITERAL = rb'\((?:\\.|[^\\()])*\)'
SHOW = re.compile(rb'(\[(?:[^()\[\]]|' + LITERAL + rb')*\]TJ|' + LITERAL + rb'Tj)')
ESCAPE = re.compile(rb'\\([0-7]{1,3}|.)')
MAX_STREAM = 10_000_000


def unescape(match):
    """Decode the PDF literal-string escapes used in the guide."""
    value = match[1]
    if value[:1] in b'01234567':
        return bytes([int(value, 8) % 256])
    return value


def main():
    """Extract the guide's known stream structure without changing the original."""
    body = GUIDE.read_bytes()
    pages = PAGE.findall(body)
    assert pages
    streams = {}
    for match in STREAM.finditer(body):
        if b'/FlateDecode' not in match[2]:
            continue
        length = int(re.search(rb'/Length\s+(\d+)', match[2])[1])
        inflater = zlib.decompressobj()
        content = inflater.decompress(body[match.end():match.end() + length], MAX_STREAM)
        assert inflater.eof and not inflater.unused_data
        assert not any(pattern.search(content) for pattern in PATTERNS), 'Credential pattern in PDF stream'
        streams[match[1]] = content
    print(f'{len(streams)} screened Flate streams, {len(pages)} page content streams')
    for page in pages:
        print(f'\nContent stream {page.decode()}')
        for line in streams[page].splitlines():
            fragments = []
            for operator in SHOW.findall(line):
                for literal in re.findall(LITERAL, operator):
                    fragments.append(ESCAPE.sub(unescape, literal[1:-1]))
            text = b''.join(fragments).decode('cp1252', errors='replace')
            if text.strip():
                print(text)


if __name__ == '__main__':
    main()
