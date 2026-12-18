"""Extend the installed coverage and outcome readers without replacing private code."""
from hashlib import sha256

COVERAGE = 'runtime/SubstanceNet/substancenet_master_coverage.py'
OUTCOMES = 'runtime/SubstanceNet_Next_Review_04/next_agent/original_outcomes.py'
PUBLIC = '1f7b05057b36db0ec8898d77b158a980577c92bd1c7e809e97b1dc30e5f6b661'
LIVE = 'dd37835655e7fca6cc78fb20776f660f63a82d0d06cf3c944bdc3a3f19b989b2'
COVERAGE_TARGETS = {
    PUBLIC: '2ff9cb58046009cabad949aaee0357ccb73d6fe5ea34897f19f8cfa10adb4f73',
    LIVE: 'fa80e63d47563e37c99ca3eaf0c8900604077d8118dc6b543ca4188e086d8ffd',
}
PUBLIC_OUTCOMES = '48a68ce9fd493428450ceebd5024ab4e844d199fa69c71114b1ff6fdad927bd5'
TARGET_OUTCOMES = 'b44e37e11a547ab669723a4ea26417a5eb6717e485438349ae09aaf953cd5968'
# The earlier ACS installer placed this exact wrapper around the owner's resolver.
# Remove only the reviewed wrapper in memory when checking the original digest.
PRIVATE_RESOLVER = '88727fda5fe4a38f0188b77f15740c6660da15bf1b54968476f8dad7b72e7238'
ENTRY = b'    def resolved('
INNER = b'    def _retained_outcomes('
ACS_WRAPPER = b'''    def resolved(self, ids, validated):
        """Keep installed outcomes and add only missing ACS reference IDs."""
        accepted = self._retained_outcomes(ids, validated)
        if not ids or not any(str(key).startswith('row-47-table-') for key in ids):
            return accepted
        from substancenet_master_acs_references import outcomes
        missing = set(ids).difference(accepted)
        extra = outcomes(self.work, missing, validated)
        return {**extra, **accepted} if extra else accepted

    def _retained_outcomes('''


def _digest(data):
    return sha256(data).hexdigest()


def _replace(data, before, after):
    if data.count(before) != 1:
        raise ValueError('Missing or ambiguous installed anchor for FBI update')
    return data.replace(before, after, 1)


def _coverage(old, public):
    before = _digest(old)
    if _digest(public) != COVERAGE_TARGETS[PUBLIC] or before not in {
            *COVERAGE_TARGETS, *COVERAGE_TARGETS.values()}:
        raise ValueError('Unexpected coverage implementation. Preserved SHA-256 '+before)
    if before in COVERAGE_TARGETS.values():
        return old
    start = public.index(b'def _fbi_links(')
    end = public.index(b'def _refresh_direct_links(')
    stamped = b'import substancenet_master_acs_references as acs\n'
    refresh = b'def _refresh_direct_links(connection, path, occurrences=(), *, acs_refs=None'
    patches = (
        (stamped, stamped+b'import substancenet_master_fbi_links as fbi\n'),
        (refresh+b'):', public[start:end]+refresh+b', fbi_refs=None):'),
        (b', acs_refs=refs)', b', acs_refs=refs, fbi_refs=fbi.references(work))'),
    )
    for anchor, addition in patches:
        old = _replace(old, anchor, addition)
    for anchor, prefix in (
        (b'    _replace_changed_rows(connection, "linked_tables"',
         b'    if fbi_refs is not None:\n        _fbi_links(connection, entries, fbi_refs)\n'),
        (b'        "acs_reference_counts":',
         b'        "fbi_reference_counts": {k:len(v) for k,v in _metadata(connection, "fbi_references", {}).items()},\n'),
        (b'    signatures["catalog"]["acs_templates"] =',
         b'    signatures["catalog"]["fbi_layout_ruleset"] = 1\n'),
        (b'            previous = _metadata(connection, "source_signatures", {})',
         b'            signatures["direct_links"]["fbi"] = [fbi.journal_signature(work), fbi.signature(work, _signature)]\n'),
    ):
        old = _replace(old, anchor, prefix+anchor)
    if _digest(old) != COVERAGE_TARGETS[before]:
        raise ValueError('Unexpected merged coverage module. Kept installed code.')
    return old


def _outcomes(old, public):
    if _digest(public) != TARGET_OUTCOMES:
        raise ValueError('Incorrect FBI outcome module')
    wrapper = public[public.index(ENTRY):public.index(INNER)+len(INNER)]
    found = wrapper if wrapper in old else ACS_WRAPPER
    original = _replace(old, found, ENTRY)
    if (_digest(_replace(original, ENTRY, ACS_WRAPPER)) != PUBLIC_OUTCOMES
            and _digest(original) != PRIVATE_RESOLVER):
        raise ValueError('Unrecognized original resolver. Preserved SHA-256 '+_digest(old))
    merged = _replace(old, found, wrapper)
    if _replace(merged, wrapper, ENTRY) != original:
        raise ValueError('Failed to preserve the installed outcome resolver')
    return merged


def update(key, installed, public):
    """Return the expected installed bytes for either reviewed deployment layout."""
    if not installed or not public or key not in (COVERAGE, OUTCOMES):
        raise ValueError('Expected the installed ACS coverage and outcome modules')
    merged = (_coverage if key == COVERAGE else _outcomes)(installed, public)
    compile(merged, key, 'exec')
    return merged
