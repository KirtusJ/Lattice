"""One canonical Lattice workspace per BSON document. No update or delete path."""
from __future__ import annotations

from hashlib import sha256
from pathlib import Path
import re

from bson import BSON, Int64
from bson.errors import BSONError
from pymongo.errors import DuplicateKeyError

from core.document import SAFE_INT, Fault, digest, encoded, loads, require, slug, validate
from core.storage import Store, publish


SCHEMA = "lattice-snapshot/v1"
COLLECTION = "lattice_snapshots_v1"
MAX_BSON = 16 * 1024 * 1024
HEX = re.compile(r"[0-9a-f]{64}\Z")
META = {"_id", "schema", "archive", "generation", "sha256", "bytes", "records",
        "revisions", "locks"}


def key(archive, generation):
    """Fixed-width suffix gives one sortable, unique address per generation."""
    slug(archive, "archive")
    require(type(generation) is int and 0 <= generation <= SAFE_INT, "Invalid generation")
    return f"L1:{archive}:{generation:016d}"


def metadata(archive, doc, body):
    return {
        "_id": key(archive, doc["generation"]),
        "schema": SCHEMA,
        "archive": archive,
        "generation": Int64(doc["generation"]),
        "sha256": sha256(body).hexdigest(),
        "bytes": len(body),
        "records": len(doc["heads"]),
        "revisions": len(doc["revisions"]),
        "locks": len(doc["locks"]),
    }


def snapshot(archive, doc):
    validate(doc)
    body = encoded(doc)
    item = dict(metadata(archive, doc, body), payload=body)
    require(len(BSON.encode(item)) <= MAX_BSON, "Snapshot exceeds BSON capacity", code="capacity")
    return item


def capture(archive, source):
    """Check the store and detect a change between verification and capture."""
    store = Store(source)
    prior = store.verify()
    doc = store.read()
    require(prior["sha256"] == digest(doc), "Source changed during capture", code="conflict")
    return snapshot(archive, doc)


def summary(item):
    meta = {k: item[k] for k in META}
    # Size of the empty binary envelope plus the payload. Listing never fetches
    # the actual payload, so its sizes are advertised, not independently measured.
    size = len(BSON.encode(dict(meta, payload=b""))) + meta["bytes"]
    require(size <= MAX_BSON, "Invalid declared size", code="damaged")
    return {**{k: item[k] for k in ("archive", "generation", "sha256", "records", "revisions",
                                    "locks", "bytes")}, "bson_bytes": size}


def _validate_metadata(row, archive):
    require(type(row) is dict and set(row) == META, "Invalid metadata", code="damaged")
    require(type(row["generation"]) is Int64 and row["schema"] == SCHEMA and
            row["archive"] == archive and row["_id"] == key(archive, int(row["generation"])) and
            type(row["sha256"]) is str and HEX.fullmatch(row["sha256"]) and
            all(type(row[k]) is int and 0 <= row[k] <= MAX_BSON
                for k in ("bytes", "records", "revisions", "locks")),
            "Inconsistent metadata", code="damaged")


def unpack(item, *, address=None, expected=None):
    """Verify identity, digest, canonical bytes and every Lattice invariant."""
    require(type(item) is dict and set(item) == META | {"payload"}
            and type(item["payload"]) is bytes, "Incomplete snapshot", code="damaged")
    meta = {k: item[k] for k in META}
    _validate_metadata(meta, item["archive"])
    if address is not None:
        require(item["_id"] == address, "Wrong snapshot", code="damaged")
    body = item["payload"]
    require(len(body) == item["bytes"] and len(BSON.encode(item)) <= MAX_BSON,
            "Wrong size", code="damaged")
    doc = validate(loads(body))
    require(body == encoded(doc) and meta == metadata(item["archive"], doc, body),
            "Snapshot contents disagree", code="damaged")
    if expected is not None:
        require(expected == item["sha256"], "Different expected digest", code="conflict")
    return doc


def write_bson(item, destination):
    unpack(item)
    publish(Path(destination), BSON.encode(item))
    return dict(summary(item), state="packed")


def read_bson(source):
    path = Path(source)
    require(path.is_file() and not path.is_symlink(), "Expected a local file")
    with path.open("rb") as stream:
        data = stream.read(MAX_BSON + 1)
    require(len(data) <= MAX_BSON, "BSON file is too large", code="capacity")
    try:
        item = BSON(data).decode()
        # This rejects duplicate field names collapsed by ordinary BSON decoding.
        require(BSON.encode(item) == data, "Ambiguous BSON", code="damaged")
    except (BSONError, ValueError, TypeError, OverflowError, RecursionError) as exc:
        raise Fault("Invalid BSON document", "damaged") from exc
    unpack(item)
    return item


def restore(item, destination, expected=None):
    doc = unpack(item, expected=expected)
    store = Store(destination)
    store.init(doc)  # Existing paths are never replaced.
    require(store.verify()["sha256"] == item["sha256"] and
            encoded(store.read()) == item["payload"], "Restore readback differs", code="damaged")
    return dict(summary(item), state="restored", driver=store.driver)


def insert(collection, item):
    """Only insert. Resolve an existing key by reading back the complete body."""
    unpack(item)
    state = "stored"
    try:
        response = collection.insert_one(item)
        require(response.acknowledged and response.inserted_id == item["_id"],
                "No insert receipt", code="uncertain")
    except DuplicateKeyError:
        state = "unchanged"
    observed = collection.find_one({"_id": item["_id"]})
    if observed is None:
        raise Fault("No readback for snapshot", "uncertain")
    unpack(observed, address=item["_id"])
    require(item == observed, "Generation already has different data", code="conflict")
    return dict(summary(item), state=state)


def fetch(collection, archive, generation):
    address = key(archive, generation)
    item = collection.find_one({"_id": address})
    require(item is not None, "Unknown snapshot", code="missing")
    unpack(item, address=address)
    return item


def listing(collection, archive, limit=20, before=None):
    """Read only projected metadata. Use --before for exclusive pagination."""
    require(type(limit) is int and 1 <= limit <= 100, "Expected a limit from 1 to 100")
    bounds = {"$gte": key(archive, 0)}
    if before is None:
        bounds["$lte"] = key(archive, SAFE_INT)
    else:
        bounds["$lt"] = key(archive, before)
    cursor = collection.find({"_id": bounds}, {"payload": 0}).sort("_id", -1).limit(limit + 1)
    rows = []
    with cursor:
        for row in cursor:
            _validate_metadata(row, archive)
            rows.append(summary(row))
    more = int(rows[limit-1]["generation"]) if len(rows) > limit else None
    return {"items": rows[:limit], "next_before": more, "verification": "metadata-only"}
