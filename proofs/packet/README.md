# Which revisions belong in an output packet?

A packet contains one output and the exact revisions cited from it, recursively. Its citations may form cycles. Guide v1 and Guide v2 are distinct vertices of one concept. The [packet checker](../../core/handoff.py) can inspect a packet alone or compare it with a projection of a supplied workspace.

## What the proof establishes

[Packet.lean](Packet.lean) uses directed relations on exact keys. A zero-step walk visits the output. A step follows a pin, never a parent pointer. Forwarding uses the subset of links with `propagate` set.

| Theorem | Statement |
| --- | --- |
| `paths` | If the packet contains the root and every target it cites, and outgoing citations agree with the workspace at included keys, the two graphs have the same walks by endpoint and length from that root. Each such endpoint is included. |
| `exactVertices` | Under that agreement, root inclusion, closure and reachability of every included vertex are together equivalent to equality with the workspace's reachable vertex set. |
| `omittedLink` | A root-only packet with no citations can pass the internal graph checks even though the workspace root cites another revision. A source comparison supplies evidence for the agreement premise. |
| `certify` | A distance table gives shortest walks if the root alone has depth zero, each positive depth has a predecessor one step closer, and every edge from a reached vertex ends at a reached vertex at most one step farther away. |
| `directOrForwarded` | Given closure, agreement on citations, forwarding and Protocol classification at included keys, and correct forwarding distances, the minimum guidance candidate gives exactly the shortest permitted depth for a Protocol. |

[View.trace](../../core/workspace.py) and the checker consider each Protocol reached by forwarding and each Protocol one citation away from a forwarding-reachable vertex. The theorem relates this computation to the [policy](../../docs/contract.md). A Protocol root qualifies at zero. On any positive-length route, all links before the last must permit forwarding. A final link can supply guidance without authorizing another step.

The proof concerns key membership and depth. Multiplicity, output order, metadata, warning accuracy, rule content, JSON, digests and the implementation of graph traversal fall outside the theorem. The general proof imports no project modules. Its assumptions about the running programs are tested on the finite examples below.

## Replay

From the repository root with Lean 4.19.0 on PATH, run

```sh
lean -DwarningAsError=true proofs/packet/Packet.lean
make all
python3 -B proofs/packet/replay.py "$(command -v lean)"
```

Only the first line is needed for the proof. The full replay uses the Linux x86-64 build and Python 3.11+. It repeats the proof, checks each axiom report and regenerates all observations in memory.

The fixture has six links. Output cites itself, Relay and Guide v1. Relay cites both Guide versions. Guide v2 cites Later. Every included revision except Relay is a Protocol. Guide v1 always qualifies at depth one. Guide v2 qualifies at two if Output forwards to Relay. Later qualifies at three if that link and Relay's link to Guide v2 both forward. The last link's flag cannot block Later's own rules.

The 26 December 2026 replay checked all 64 flag assignments. It compared packet keys and links with the fixture, used source comparison, and checked the local distance conditions on both the full and forwarding-only Canary and Humboldt results. Lean checked all 64 observed guidance lists against [the finite expectation](Fixture.lean) and rejected an altered depth of two for the direct Guide v1. All five theorem reports listed no axioms. Initial elaboration had failed on structure syntax and an induction hypothesis. The corrected induction proves endpoint inclusion along the walk.

Two bad distance tables failed the local checks. With fresh checksums the receiver rejected a missing target, an unrelated extra input and a longer guidance depth. Removing both Guide v2's citation and Later from the projection passed internal checks and failed comparison with the original workspace. These are deterministic controls over one graph family. The Python harness and both native programs remain outside the Lean kernel.

The host also implements local distance conditions after the two implementations agree. In [test_handoff.py](../../test/test_handoff.py) both are replaced by the same inaccurate table. Invalid origin, impossible jump and unsupported reachable vertex each block acceptance. This exercises three controls on the checker. Refinement of Python to Lean remains unproved.
