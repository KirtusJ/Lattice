-- Lattice SQL projection. Snapshots are immutable. One transaction per generation.
CREATE TABLE workspace (
  singleton INTEGER PRIMARY KEY CHECK(singleton=1),
  format TEXT NOT NULL, name TEXT NOT NULL, generation INTEGER NOT NULL, unsettled TEXT NOT NULL, sha256 TEXT NOT NULL);
CREATE TABLE revisions (
  seq INTEGER PRIMARY KEY, id TEXT NOT NULL, version INTEGER NOT NULL,
  parent INTEGER, title TEXT NOT NULL, kind TEXT NOT NULL, role TEXT NOT NULL,
  created TEXT NOT NULL, author TEXT NOT NULL, document TEXT NOT NULL,
  UNIQUE (id, version), FOREIGN KEY (id, parent) REFERENCES revisions(id, version));
CREATE TABLE heads (
  id TEXT PRIMARY KEY, version INTEGER NOT NULL, settled INTEGER NOT NULL CHECK(settled IN (0,1)),
  FOREIGN KEY(id, version) REFERENCES revisions(id, version));
CREATE TABLE links (
  source TEXT NOT NULL, revision INTEGER NOT NULL, ordinal INTEGER NOT NULL,
  target TEXT NOT NULL, pin INTEGER NOT NULL, relation TEXT NOT NULL, propagate INTEGER NOT NULL,
  PRIMARY KEY (source, revision, ordinal),
  FOREIGN KEY (source, revision) REFERENCES revisions(id, version),
  FOREIGN KEY (target, pin) REFERENCES revisions(id, version));
CREATE INDEX backlinks ON links(target, pin);
CREATE TABLE locks (seq INTEGER PRIMARY KEY, name TEXT UNIQUE NOT NULL, document TEXT NOT NULL);
CREATE VIEW objects AS SELECT r.*, h.settled FROM revisions r JOIN heads h USING (id, version);
CREATE VIEW dependencies AS
  SELECT l.*, t.version AS head, l.pin<>t.version AS drift, t.settled=0 AS no_canon
  FROM links l JOIN heads h ON h.id=l.source AND h.version=l.revision JOIN heads t ON l.target=t.id;
