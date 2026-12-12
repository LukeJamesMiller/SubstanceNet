"""Read the CDC dispensing originals from the collector's retained recovery ZIP."""
from pathlib import Path
from zipfile import ZipFile

import substancenet_census_readers as readers

ARCHIVE = "SubstanceNet_Deferred_Source_Recovery.zip"
NAMES = {f"state-{drug}-dispensing.json" for drug in ("buprenorphine", "naloxone")}


def packed_location(repository, row, asset, descriptors):
    name = asset["path"]
    if row != 15 or name not in NAMES:
        return None
    descriptor = descriptors.get(name + ".sidecar.json", {})
    packed = descriptor.get("packed_original")
    member = f"row_15/{name}"
    if not isinstance(packed, dict) or (packed.get("archive"), packed.get("member")) != (ARCHIVE, member):
        return None
    digest = asset.get("sha256")
    if not digest or digest != packed.get("sha256") or digest != descriptor.get("sha256"):
        return None
    path = Path(repository) / ARCHIVE
    if not path.is_file():
        return None
    stat = path.stat()
    return path, member, (ARCHIVE, member, stat.st_size, stat.st_mtime_ns, stat.st_ctime_ns)


def profile_packed(location, asset, options, budget, cancelled):
    path, member, _ = location
    readers.check(cancelled)
    with ZipFile(path) as archive:
        info = archive.getinfo(member)
        if asset.get("size_bytes") is not None and info.file_size != asset["size_bytes"]:
            raise ValueError(f"Retained member size disagrees with receipt: {member}")
        with archive.open(info) as stream:
            result = readers.json_profile(stream, asset, {**options, "retain_empty_arrays": True}, budget, cancelled,
                                          name=f"{ARCHIVE}#{member}")
    for profile in result["profiles"]:
        profile["archive_member"] = member
        profile["member_uncompressed_size_bytes"] = info.file_size
    return result
