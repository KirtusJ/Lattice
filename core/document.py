"""Lattice interchange. The whole portable document is the unit of acceptance."""
from __future__ import annotations

from datetime import datetime, timezone
import hashlib
import json
import math
import re
from typing import Any

VERSION = "1.0.0-alpha.3"
FORMAT = "lattice/v1"
MAX_BYTES = 16 * 1024 * 1024
MAX_RECORDS = 25_000
MAX_LINKS = 200_000
ROLES = ("Seed", "Active", "Catalyst")
SLUG = re.compile(r"[A-Za-z0-9][A-Za-z0-9._-]{0,63}\Z")
LABEL = re.compile(r"[^\x00-\x1f\x7f]{1,160}\Z")
STAMP = re.compile(r"\d{4}-\d\d-\d\dT\d\d:\d\d:\d\d(?:\.\d{1,6})?Z\Z", re.ASCII)
SAFE_INT = 2**53 - 1


class Fault(ValueError):
    def __init__(self, message: str, code="invalid", field=""):
        self.code, self.field = code, field
        super().__init__(message)

    def detail(self):
        return {"code": self.code, "message": str(self), "field": self.field}


def require(ok, message, field="", code="invalid"):
    if not ok:
        raise Fault(message, code, field)


def now():
    return datetime.now(timezone.utc).isoformat(timespec="milliseconds").replace("+00:00", "Z")


def _pairs(pairs):
    out = {}
    for key, value in pairs:
        require(key not in out, "Duplicate JSON key", key[:80].encode("utf-8", "replace").decode())
        out[key] = value
    return out


def _float(token):
    x = float(token)
    require(math.isfinite(x) and (x != 0 or not any(c in "123456789" for c in token.lower().split("e")[0])),
            "Number outside supported range")
    return x


def json_value(value: Any, depth=0):
    require(depth <= 32, "Maximum JSON depth is 32")
    t = type(value)
    if value is None or t is bool:
        return
    if t is str:
        require(not re.search(r"[\ud800-\udfff]", value), "Invalid Unicode scalar")
    elif t is int:
        require(abs(value) <= SAFE_INT, "Use strings for integers outside ±(2^53−1)")
    elif t is float:
        require(math.isfinite(value) and abs(value) <= SAFE_INT, "Unsupported floating point value")
    elif t is list:
        for v in value:
            json_value(v, depth + 1)
    elif t is dict:
        for k, v in value.items():
            require(type(k) is str, "Expected string key")
            json_value(k, depth + 1)
            json_value(v, depth + 1)
    else:
        raise Fault("Value is not JSON")


def loads(data, limit=MAX_BYTES, *, validate_value=json_value):
    size_error = f"Input exceeds {limit // 1048576} MiB"
    require(isinstance(data, (str, bytes)) and len(data) <= limit, size_error)
    try:
        if isinstance(data, bytes):
            data = data.decode("utf-8")
        require(len(data.encode("utf-8")) <= limit, size_error)
        x = json.loads(data, object_pairs_hook=_pairs, parse_float=_float)
        validate_value(x)
        return x
    except Fault:
        raise
    except (ValueError, RecursionError) as exc:
        raise Fault("Invalid UTF-8 JSON: " + str(exc)[:140]) from None


def encoded(x):
    return json.dumps(x, ensure_ascii=False, allow_nan=False, sort_keys=True, separators=(",", ":")).encode()


def digest(x):
    return hashlib.sha256(encoded(x)).hexdigest()


def fields(x, keys, path="", optional=""):
    require(type(x) is dict, "Expected an object", path)
    required = set(keys.split())
    extra = set(x) - required - set(optional.split())
    missing = required - set(x)
    if extra:
        raise Fault("Unknown field", field=path + "/" + sorted(extra)[0][:80])
    if missing:
        raise Fault("Missing field", field=path + "/" + sorted(missing)[0])


def label(x, path):
    require(type(x) is str and LABEL.fullmatch(x) and x.strip() == x, "Expected 1–160 printable characters without outer whitespace", path)
    return x


def slug(x, path="id"):
    require(type(x) is str and SLUG.fullmatch(x), "Expected an ASCII ID of 1–64 characters", path)
    return x


def stamp(x, path):
    require(type(x) is str and STAMP.fullmatch(x), "Expected UTC timestamp ending in Z", path)
    try:
        datetime.fromisoformat(x[:-1])
    except ValueError:
        raise Fault("Invalid UTC date", field=path) from None


def number(x, path, minimum=1):
    require(type(x) is int and minimum <= x <= SAFE_INT, "Expected integer ≥ " + str(minimum), path)
    return x


def blank(name):
    return {"format": FORMAT, "name": label(name, "name"), "generation": 0,
            "revisions": [], "heads": {}, "unsettled": [], "locks": []}


MUTABLE = "title kind role body author facts components payload links rules"


def check_snapshot(r, p, targets):
    fields(r, "id version parent created " + MUTABLE, p[:-1])
    key = slug(r["id"], p + "id")
    ver = number(r["version"], p + "version")
    par = r["parent"]
    require((ver == 1 and par is None) or (type(par) is int and 0 < par < ver),
            "Invalid parent version", p + "parent")
    for k in ("title", "kind", "author"):
        label(r[k], p + k)
    stamp(r["created"], p + "created")
    require(r["role"] in ROLES, "Unknown role", p + "role")
    require(type(r["body"]) is str, "Expected text", p + "body")
    require(type(r["facts"]) is dict, "Expected a fact map", p + "facts")
    require(type(r["components"]) is list and all(type(c) is dict for c in r["components"]),
            "Expected an array of component objects", p + "components")
    rules = r["rules"]
    fields(rules, "use avoid", p + "rules")
    for k in rules:
        require(type(rules[k]) is list and all(type(s) is str and s.strip() for s in rules[k]),
                "Expected nonempty guidance strings", p + "rules/" + k)
        require(not rules[k] or r["kind"] == "Protocol", "Only Protocol records supply guidance", p + "rules/" + k)
    require(type(r["links"]) is list, "Expected a list of links", p + "links")
    seen = set()
    for j, link in enumerate(r["links"]):
        q = p + f"links/{j}"
        fields(link, "to version type propagate", q)
        dest = slug(link["to"], q + "/to")
        v = number(link["version"], q + "/version")
        rel = label(link["type"], q + "/type")
        require(type(link["propagate"]) is bool, "Expected true or false", q + "/propagate")
        require((dest, rel) not in seen, "Duplicate relation to target", q)
        seen.add((dest, rel))
        targets.append((dest, v, q))
    return key, ver


def validate(doc):
    """Reject the whole import on any error, including invisible historical pins."""
    json_value(doc)
    fields(doc, "format name generation revisions heads unsettled locks")
    require(doc["format"] == FORMAT, "Unsupported format", "format")
    label(doc["name"], "name")
    number(doc["generation"], "generation", 0)
    revs = doc["revisions"]
    require(type(revs) is list and len(revs) <= MAX_RECORDS, "Expected ≤25,000 revisions", "revisions")
    latest, targets, count = {}, [], 0
    by_key = {}
    for i, r in enumerate(revs):
        p = f"/revisions/{i}/"
        key, ver = check_snapshot(r, p, targets)
        require(ver == latest.get(key, 0) + 1, "Non-consecutive version", p + "version")
        latest[key] = ver
        by_key[key, ver] = r
        count += len(r["links"])
        require(count <= MAX_LINKS, "Maximum 200,000 links", p + "links")
    for key, v, path in targets:
        require(v <= latest.get(key, 0), "Missing pinned snapshot", path)
    require(type(doc["locks"]) is list and len(doc["locks"]) <= 1000, "Expected ≤1,000 locks", "locks")
    names = set()
    for i, lock in enumerate(doc["locks"]):
        p = f"/locks/{i}"
        fields(lock, "name created heads unsettled", p)
        name = label(lock["name"], p + "/name")
        require(name not in names, "Duplicate lock", p)
        names.add(name)
        stamp(lock["created"], p + "/created")
        check_heads(lock["heads"], latest, p + "/heads")
        check_unsettled(lock, p)
        for key, v in lock["heads"].items():
            require(all(link["to"] in lock["heads"] for link in by_key[key, v]["links"]),
                    "Lock omits a dependency", p)
    check_heads(doc["heads"], latest, "/heads")
    check_unsettled(doc, "")
    require(set(doc["heads"]) == set(latest), "Every concept must have a selected head", "/heads")
    require(len(encoded(doc)) <= MAX_BYTES, "Document exceeds 16 MiB")
    return doc


def check_heads(heads, latest, path):
    require(type(heads) is dict, "Expected a head map", path)
    for key, v in heads.items():
        require(number(v, path) <= latest.get(key, 0), "Head points to missing revision", path)


def check_unsettled(obj, path):
    x = obj["unsettled"]
    require(type(x) is list and all(type(k) is str and k in obj["heads"] for k in x)
            and len(x) == len(set(x)), "Invalid list of concepts with no canon", path + "/unsettled")
