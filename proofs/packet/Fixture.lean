/- Finite controls for replay.py. Output 0 cites Guide 1 at v1 and Relay 2.
   Relay cites both Guide revisions. Only Guide v2 cites Later 3.
   Each row is (key, version, guidance depth). -/
def expected (toRelay toSecond : Bool) : List (Nat × Nat × Nat) :=
  [(0, 1, 0), (1, 1, 1)] ++
    (if toRelay then [(1, 2, 2)] else []) ++
    (if toRelay && toSecond then [(3, 1, 3)] else [])
