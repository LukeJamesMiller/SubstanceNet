"""Native ACS county readers. Values retain publisher spellings; no NA/type inference."""
from contextlib import ExitStack, contextmanager
from pathlib import Path
import csv
import io
import re
import struct
import tarfile
from zipfile import ZIP_STORED, ZipFile

class ArchiveMemberSlice(io.RawIOBase):
    """Seek within a stored ZIP member without scanning its compressed children."""
    def __init__(self, path, offset, size):
        super().__init__()
        self.source = Path(path).open("rb")
        self.offset, self.size, self.position = offset, size, 0

    def readable(self):
        return True

    def seekable(self):
        return True

    def tell(self):
        return self.position

    def seek(self, offset, whence=io.SEEK_SET):
        if whence not in (io.SEEK_SET, io.SEEK_CUR, io.SEEK_END):
            raise ValueError("Invalid seek origin for an ACS archive member.")
        position = offset + (0 if whence == io.SEEK_SET else self.position if whence == io.SEEK_CUR else self.size)
        if position < 0:
            raise ValueError("Negative seek position for an ACS archive member.")
        self.position = position
        return position

    def read(self, size=-1):
        remaining = max(0, self.size - self.position)
        size = remaining if size is None or size < 0 else min(size, remaining)
        self.source.seek(self.offset + self.position)
        data = self.source.read(size)
        self.position += len(data)
        return data

    def close(self):
        self.source.close()
        super().close()


def stored_zip_member(path, archive, name):
    """Open the publisher's uncompressed outer member as a bounded byte view."""
    entry = archive.getinfo(name)
    if entry.compress_type != ZIP_STORED or entry.compress_size != entry.file_size:
        raise ValueError(f"ACS nested sequence ZIP is not a stored outer member: {name}")
    # Let ZipFile validate the local header, name, encryption and overlaps. Do not
    # seek through ZipExtFile: even stored members would be reread to reach EOF.
    with archive.open(name):
        pass
    with Path(path).open("rb") as stream:
        stream.seek(entry.header_offset)
        header = stream.read(30)
    if len(header) != 30 or header[:4] != b"PK\x03\x04":
        raise ValueError(f"ACS nested sequence ZIP has an invalid local header: {name}")
    name_bytes, extra_bytes = struct.unpack_from("<HH", header, 26)
    return ArchiveMemberSlice(path, entry.header_offset + 30 + name_bytes + extra_bytes, entry.file_size)


@contextmanager
def archive_members(path, nested_sequences=False):
    """Read directories and selected members without extracting an archive.

    2017 uses a TAR of state ZIPs; 2018–2020 store those ZIPs in an outer ZIP.
    Nested source names use ``outer.zip!inner.txt`` to retain both member names.
    """
    path = Path(path)
    with ExitStack() as stack:
        if path.suffix.lower() == ".zip":
            archive = stack.enter_context(ZipFile(path))
            names = [entry.filename for entry in archive.infolist() if not entry.is_dir()]
            if len(names) != len(set(names)):
                raise ValueError("ACS ZIP repeats a member name.")
            opener = archive.open
            nested_opener = lambda name: stored_zip_member(path, archive, name)
        else:
            archive = stack.enter_context(tarfile.open(path, "r:*"))
            members = {}
            for member in archive:
                if member.isfile():
                    if member.name in members:
                        raise ValueError("ACS TAR repeats a member name.")
                    members[member.name] = member
            names = list(members)
            opener = lambda name: archive.extractfile(members[name])
            nested_opener = opener
        if not names or any(Path(name).is_absolute() or ".." in Path(name).parts for name in names):
            raise ValueError("ACS archive has an empty or unsafe member directory.")
        nested_members = {}
        if nested_sequences:
            for name in names:
                if not re.search(r"(?:^|/)[^/]+_All_Geographies_Not_Tracts_Block_Groups\.zip$", name, re.I):
                    continue
                raw = stack.enter_context(nested_opener(name))
                nested = stack.enter_context(ZipFile(raw))
                entries = [entry.filename for entry in nested.infolist() if not entry.is_dir()]
                if not entries or len(entries) != len(set(entries)) or any(
                        Path(entry).is_absolute() or ".." in Path(entry).parts for entry in entries):
                    raise ValueError(f"ACS nested ZIP has an empty, repeated or unsafe member directory: {name}")
                for entry in entries:
                    nested_members[f"{name}!{entry}"] = (nested, entry)

        def open_member(name):
            if name in nested_members:
                nested, member = nested_members[name]
                return nested.open(member)
            return opener(name)

        yield names + list(nested_members), open_member


def sequence_member_index(names, year):
    """Require one native E/M pair per jurisdiction/sequence in the same archive."""
    result, pairs, scopes = {}, {}, {}
    for name in names:
        scope, _, member = name.rpartition("!")
        match = re.search(rf"(?:^|/)([em]){year}5([a-z]{{2}})([0-9]{{4}})000\.txt$", member, re.I)
        if not match:
            continue
        kind, state, sequence = match.groups()
        kind, state = kind.lower(), state.lower()
        key = state, sequence
        kinds = pairs.setdefault(key, set())
        if kind in kinds:
            raise ValueError(f"ACS sequence archive repeats a native {kind} member for {state}/{sequence}: {name}")
        if key in scopes and scopes[key] != scope:
            raise ValueError(f"ACS sequence estimate/margin members occur in different nested archives: {state}/{sequence}")
        scopes[key] = scope
        kinds.add(kind)
        result[name] = kind, state, sequence
    missing = [f"{state}/{sequence}: missing {''.join(sorted({'e', 'm'} - kinds))}"
               for (state, sequence), kinds in pairs.items() if kinds != {"e", "m"}]
    if not pairs or missing:
        detail = "; ".join(missing[:5]) if missing else f"no {year} five-year sequence text members; sample members: {names[:5]!r}"
        raise ValueError(f"ACS sequence archive lacks paired estimate/margin members: {detail}")
    return result


def sequence_county_keys(geography_path, year, dictionary):
    fields = dictionary["geography"]["fields"]
    positions = {name: fields.index(name) for name in ("STUSAB", "SUMLEVEL", "COMPONENT", "LOGRECNO", "STATE", "COUNTY", "GEOID")}
    result = {}
    with ZipFile(geography_path) as archive:
        names = [name for name in archive.namelist() if re.search(rf"(?:^|/)g{year}5[a-z]{{2}}\.csv$", name, re.I)]
        if not names:
            raise ValueError("ACS geography archive has no expected native jurisdiction CSVs.")
        for name in names:
            with archive.open(name) as raw, io.TextIOWrapper(raw, encoding="latin-1", newline="") as stream:
                for row in csv.reader(stream):
                    if len(row) != len(fields):
                        raise ValueError("ACS geography width differs from its release-specific template.")
                    if (row[positions["SUMLEVEL"]], row[positions["COMPONENT"]]) != ("050", "00"):
                        continue
                    code = row[positions["STATE"]] + row[positions["COUNTY"]]
                    geoid = row[positions["GEOID"]]
                    if not re.fullmatch(r"[0-9]{5}", code) or not geoid.endswith("US" + code):
                        raise ValueError("ACS native county code and GEOID disagree.")
                    key = (row[positions["STUSAB"]].lower(), row[positions["LOGRECNO"]])
                    if not re.fullmatch(r"[a-z]{2}", key[0]) or not key[1].isdigit():
                        raise ValueError("ACS county geography has an invalid jurisdiction or logical record identifier.")
                    if key in result:
                        raise ValueError("ACS county geography repeats a logical record key.")
                    result[key] = code
    if not result:
        raise ValueError("ACS geography has no county records.")
    return result


def iter_sequence_counties(data_path, geography_path, year, dictionary, sequences=None):
    """Yield native county rows with labeled source variables; no NA/type coercion."""
    counties = sequence_county_keys(geography_path, year, dictionary)
    selected = {f"{int(sequence):04d}" for sequence in sequences} if sequences is not None else None
    with archive_members(data_path, nested_sequences=True) as (names, opener):
        for name, (kind, state, sequence) in sequence_member_index(names, year).items():
            if selected is not None and sequence not in selected:
                continue
            fields = dictionary["sequences"][sequence][kind]["fields"]
            seen = set()
            with opener(name) as raw, io.TextIOWrapper(raw, encoding="ascii", newline="") as stream:
                for row in csv.reader(stream):
                    if len(row) < len(fields) or any(row[len(fields):]) or row[:5] != ["ACSSF", f"{year}{kind}5", state, "000", sequence]:
                        raise ValueError("ACS sequence record does not match its native schema.")
                    key = state, row[5]
                    if key not in counties:
                        continue
                    if key in seen:
                        raise ValueError("ACS sequence repeats a county record.")
                    seen.add(key)
                    yield dict(geo_code=counties[key], coverage_start=f"{year - 4}-01-01", coverage_end=f"{year}-12-31",
                               measure_kind="estimate" if kind == "e" else "margin_of_error", sequence=sequence,
                               values=dict(zip(fields[6:], row[6:len(fields)])), source_member=name)
            expected = {key for key in counties if key[0] == state}
            if seen != expected:
                raise ValueError("ACS sequence county coverage differs from its native geography companion.")


def iter_table_counties(archive_path, year, table_ids=None):
    """Yield county rows with native E/M field names and literal missing markers."""
    selected = {table.upper() for table in table_ids} if table_ids is not None else None
    with ZipFile(archive_path) as archive:
        for name in archive.namelist():
            match = re.search(rf"acsdt5y{year}[-_]([a-z][a-z0-9]*)\.dat$", name, re.I)
            if not match or (selected is not None and match.group(1).upper() not in selected):
                continue
            table = match.group(1).upper()
            with archive.open(name) as raw, io.TextIOWrapper(raw, encoding="utf-8-sig", newline="") as stream:
                fields = stream.readline().rstrip("\r\n").split("|")
                if fields[0] != "GEO_ID" or len(fields) != len(set(fields)):
                    raise ValueError("ACS table schema is invalid.")
                seen = set()
                for line in stream:
                    values = line.rstrip("\r\n").split("|")
                    if len(values) != len(fields):
                        raise ValueError("ACS table record width differs from its header.")
                    county = re.fullmatch(r"0500000US([0-9]{5})", values[0])
                    if not county:
                        continue
                    code = county.group(1)
                    if code in seen:
                        raise ValueError("ACS table repeats a county GEO_ID.")
                    seen.add(code)
                    yield dict(geo_code=code, coverage_start=f"{year - 4}-01-01", coverage_end=f"{year}-12-31",
                               table=table, values=dict(zip(fields[1:], values[1:])), source_member=name)
