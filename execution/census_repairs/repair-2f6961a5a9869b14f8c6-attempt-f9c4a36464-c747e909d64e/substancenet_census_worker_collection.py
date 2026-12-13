"""Prepare the closed source list through the checked census worker bundle."""
import json
from pathlib import Path

from substancenet_census_inventory import discover_sources


def prepare_collection(task, emit, cancelled):
    repository, snapshot = Path(task["repository"]), task["snapshot"]
    path = repository / "collection_records/execution/collection-closeout.json"
    if cancelled():
        raise InterruptedError("Collection preparation stopped")
    emit("Reading the retained collection closeout", stage="A", operation="prepare source inventory")
    if not path.is_file():
        return {"state": "blocked", "owner_action_required": True,
                "reason": "The closed collection receipt is missing: " + str(path), "evidence": [str(path)]}
    collection = json.loads(path.read_text())
    if not collection.get("collection_closed") or collection.get("remaining_rows"):
        return {"state": "blocked", "owner_action_required": True,
                "reason": "The saved collection is not closed. Resolve its recorded collection disposition before the census can proceed.",
                "evidence": [str(path)]}
    if collection.get("snapshot") != snapshot:
        return {"state": "blocked", "owner_action_required": True,
                "reason": "The saved collection closeout belongs to a different snapshot.", "evidence": [str(path)]}
    sources = discover_sources(repository, snapshot)
    expected = collection.get("counts", {}).get("selected")
    if not sources or len({source["row"] for source in sources}) != len(sources):
        raise ValueError("The selected-source inventory is empty or contains duplicate rows")
    if expected is not None and len(sources) != expected:
        raise ValueError(f"Source denominator mismatch: inventory {len(sources)}, collection closeout {expected}")
    emit("Closed source list prepared", stage="A", done=len(sources), total=len(sources), unit="sources")
    return {"state": "complete", "sources": sources, "collection": collection}
