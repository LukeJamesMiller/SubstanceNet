"""Look up previously validated manifests for one output root at a time."""
import json
from pathlib import Path


# The journal owns the only copy of the payload. SQLite builds this partial
# index once and maintains it in the transaction that changes each job.
_KEY = "json_array(family,json_extract(payload,'$.output_root'))"
_MANIFEST = "json_extract(payload,'$.manifest')"
_VALID = f"state='validated' AND {_MANIFEST}<>''"
_INDEX = "jobs_validated_output_manifest_v1"
_CREATE = f"CREATE INDEX IF NOT EXISTS {_INDEX} ON jobs({_KEY},{_MANIFEST}) WHERE {_VALID}"
_NEXT = f"""SELECT {_KEY} FROM jobs INDEXED BY {_INDEX}
            WHERE {_VALID} AND {_KEY}>? ORDER BY 1 LIMIT 1"""
_LOOKUP = f"""SELECT {_MANIFEST} FROM jobs INDEXED BY {_INDEX}
              WHERE {_VALID} AND {_KEY}=?"""


class ReadyIndex:
    """Prepare a recovery pass under the existing workspace coordinator lock.

    Use the dispatcher's root resolver for legacy jobs, private staging, moved
    output and cross-family adoption. The coordinator still checks every ready
    pointer against its own registry. No pointer is skipped on journal evidence
    alone, and roots absent from the journal are still fully recovered.
    """

    def __init__(self, connection, work, receipt_root):
        self.connection = connection
        self.roots = {}
        connection.execute(_CREATE)
        # Seek past a complete group of receipts at once. Distinct output names
        # can point to the same physical root. Merge their manifests on lookup.
        prior = ""
        while True:
            row = connection.execute(_NEXT, (prior,)).fetchone()
            if row is None:
                break
            prior = row[0]
            family, location = json.loads(prior)
            root = receipt_root(work, family, {"output_root": location}).resolve()
            if not root.is_relative_to(work):
                raise ValueError("Retained output root escapes its workspace")
            self.roots.setdefault(str(root), []).append(prior)

    def get(self, output, default=None):
        groups = self.roots.get(str(Path(output).resolve()))
        if not groups:
            return default
        # Release this set when the coordinator moves on to the next root.
        return {row[0] for key in groups for row in self.connection.execute(_LOOKUP, (key,))}
