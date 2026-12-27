"""Local command bridge. Never put a connection string on the command line."""
import argparse
from contextlib import contextmanager
import json
import logging
import os
import sqlite3
import sys
import warnings

from core.document import Fault


class Parser(argparse.ArgumentParser):
    def __init__(self, *args, **kwargs):
        kwargs["allow_abbrev"] = False
        super().__init__(*args, **kwargs)

    def error(self, message):
        # Do not echo unexpected arguments, which could include connection data.
        raise Fault("Invalid command", "usage")


def parser():
    root = Parser(prog="python3 -m adapters.mongo",
                  description="Carry a Lattice workspace as one immutable MongoDB snapshot.")
    commands = root.add_subparsers(dest="command", required=True)
    routes = [
        ("pack", "archive source file", "Create a single BSON file offline"),
        ("inspect", "file", "Read and verify a local BSON snapshot offline"),
        ("unpack", "file destination", "Restore a BSON file to a fresh .json or SQLite path"),
        ("archive", "archive source", "Insert a workspace into the configured MongoDB database"),
        ("upload", "file", "Insert an offline BSON snapshot into MongoDB"),
        ("list", "archive", "List MongoDB metadata in descending generation order"),
        ("restore", "archive generation destination", "Read a remote snapshot into a fresh local path"),
    ]
    for name, fields, help_text in routes:
        cmd = commands.add_parser(name, help=help_text, description=help_text)
        for field in fields.split():
            cmd.add_argument(field, type=int if field == "generation" else str)
        if name in ("restore", "unpack"):
            cmd.add_argument("--sha256", help="Require the digest in a prior trusted receipt")
        if name == "list":
            cmd.add_argument("--before", type=int, help="Only generations below this value")
            cmd.add_argument("--limit", type=int, default=20, help="1 through 100 (default 20)")
    return root


@contextmanager
def connected():
    from pymongo import MongoClient, ReadPreference
    from pymongo.errors import ConfigurationError, PyMongoError
    from pymongo.read_concern import ReadConcern
    from pymongo.write_concern import WriteConcern
    from .archive import COLLECTION

    uri = os.environ.get("LATTICE_MONGO_URI")
    if not uri or not uri.startswith(("mongodb://", "mongodb+srv://")):
        raise Fault("Missing database configuration", "config")
    try:
        with MongoClient(uri, connect=False, retryWrites=False, appname="lattice-snapshot",
                         serverSelectionTimeoutMS=5000, connectTimeoutMS=5000,
                         socketTimeoutMS=15000) as client:
            db = client.get_default_database()
            if db.name in ("admin", "local", "config"):
                raise Fault("Expected a dedicated database", "config")
            yield db.get_collection(COLLECTION, read_preference=ReadPreference.PRIMARY,
                                    read_concern=ReadConcern("majority"),
                                    write_concern=WriteConcern(w="majority", j=True, wtimeout=10000))
    except (ConfigurationError, UserWarning) as exc:
        raise Fault("Invalid database configuration", "config") from exc
    except PyMongoError as exc:
        raise Fault("Database result uncertain", "database") from exc


def run(args):
    from . import archive as a
    name = args.command
    if name == "pack":
        return a.write_bson(a.capture(args.archive, args.source), args.file)
    if name == "inspect":
        return dict(a.summary(a.read_bson(args.file)), state="verified")
    if name == "unpack":
        return a.restore(a.read_bson(args.file), args.destination, args.sha256)
    if name in ("archive", "upload"):
        # Validate and enforce the full BSON size before contacting any server.
        item = a.read_bson(args.file) if name == "upload" else a.capture(args.archive, args.source)
        with connected() as collection:
            return a.insert(collection, item)
    with connected() as collection:
        if name == "list":
            return a.listing(collection, args.archive, args.limit, args.before)
        return a.restore(a.fetch(collection, args.archive, args.generation),
                         args.destination, args.sha256)


MESSAGES = {
    "usage": "Invalid arguments. Run python3 -m adapters.mongo --help.",
    "dependency": "Install the optional dependencies in adapters/mongo/requirements.txt.",
    "config": "Set LATTICE_MONGO_URI with a dedicated database in the environment.",
    "missing": "The local workspace or requested snapshot was not found.",
    "conflict": "Existing destination, generation conflict, changed source or digest mismatch.",
    "capacity": "Complete BSON snapshot exceeds 16 MiB. Keep a Lattice JSON export.",
    "damaged": "Snapshot or workspace failed integrity checks.",
    "invalid": "Invalid snapshot, workspace or argument.",
    "uncertain": "No confirmed result. Inspect the generation or destination before retrying.",
    "database": "Database operation failed. Check configuration and inspect the generation before retrying.",
    "unexpected": "Unexpected adapter failure. Verify the destination before retrying.",
    "file": "Local operation failed. Check paths and verify the destination before retrying.",
}


def main():
    # This is a dedicated process. Even driver warnings can quote secret URI options.
    logging.disable(logging.CRITICAL)
    with warnings.catch_warnings():
        warnings.simplefilter("ignore")
        warnings.simplefilter("error", UserWarning)
        try:
            result = run(parser().parse_args())
        except Fault as exc:
            code = exc.code if exc.code in MESSAGES else "invalid"
        except ImportError:
            code = "dependency"
        except (OSError, sqlite3.Error):
            code = "file"
        except Exception:
            # Never echo a server message, connection string, payload or traceback.
            code = "unexpected"
        else:
            print(json.dumps(result, ensure_ascii=False, separators=(",", ":")))
            return 0
    print(json.dumps({"error": {"code": code, "message": MESSAGES[code]}}), file=sys.stderr)
    if code == "conflict":
        return 3
    return 1 if code in {"file", "database", "uncertain", "unexpected"} else 2


if __name__ == "__main__":
    raise SystemExit(main())
