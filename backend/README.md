# Canary graph engine

On Windows x64, [build from the repository root](../docs/platforms.md#windows-x64). The [Win64 bridge](windows.c) uses Clang to call the seven System V functions. Only the `win_` exports take Windows arguments. The build compares the original instruction streams in the DLL against the checked bytes. Source recompilation and ELF inspection below use Linux.

Run from the Lattice repository root on Linux x86-64 with 64-bit Python 3, GNU Make, GNU coreutils, GCC and binutils. The default build works offline.

```sh
make -C backend test
python3 - <<'PY'
from backend.mesh import analyze, path, pins, propagate
edges = [(0, 1), (1, 2), (2, 1), (2, 3)]
print(analyze(5, edges, 0))
# cycles [1, 2], orphans [4], dependencies [0, 1, 2, 3, -1]
print(path(5, edges, 0, 3))        # [0, 1, 2, 3]
print(propagate(5, edges[:3], 0))   # [0, 1, 2, -1, -1]
print(pins([(1, 2, 2), (2, 2, 0), (2, 1, 1)]))  # [2, 0, 1]
PY
```

## What runs

The shipped programs are [Canary](https://github.com/KirtusJ/Canary/tree/c4fff4b2cd0ab9afb8341ff56eb597610a6aa665) modules. The [graph writer](src/lattice.c) and [contracts](src/contracts.json) produce four Lattice functions. The [route writer](src/route.c) and [contract](src/route.json) produce one more. The other two come from Canary's [graph library](https://github.com/KirtusJ/Canary/blob/c4fff4b2cd0ab9afb8341ff56eb597610a6aa665/std/graph.c) under [MIT](checked/LICENSE-Canary).

| Module | Function | Result |
| --- | --- | --- |
| graph | canary_links | Adjacency in compressed sparse row form, once in each direction for analysis |
| graph | canary_reach | Multi-source breadth-first search, here seeded by the selected root |
| lattice | lattice_finish | Nonrecursive depth-first finish order over forward links |
| lattice | lattice_cycles | Exact cycle membership via component searches on the transpose |
| lattice | lattice_degrees | Per-vertex incident counts and orphan flags |
| route | lattice_path | Lexicographically first shortest path, recovered by descending reverse distances |
| lattice | lattice_pins | Explicit role and revision drift classification |

The two [Kosaraju passes](https://cp-algorithms.com/graph/strongly-connected-components.html) avoid confusing a cycle with a tail that depends on it. The first pass has room for one scan and one pop per vertex, plus a step per link. Every nontrivial strongly connected component is cyclic. A singleton needs a self-loop. Work and storage are linear in vertices plus edges for the CSR graphs built here. The [ctypes](https://docs.python.org/3/library/ctypes.html) bridge owns fresh, disjoint buffers per call and refuses invalid data before native conversion. It discards all partial results on a failed native call. No graph algorithm fallback is installed.

## Contract at the Python boundary

- `analyze(count, edges, root)` takes plain integer vertex indices from zero through `count - 1`. Each edge is a pair from consumer to dependency. Repeated links count separately. Self-loops count once in each direction. `cycles` and `orphans` list indices in ascending order. Orphans have no incidents. `incoming` and `outgoing` are degree arrays. `dependencies` and `impact` give minimum forward and reverse hop counts by index, with zero at the root and −1 for unreachable vertices.
- `propagate(count, edges, root)` returns forward hops on the supplied graph. Supply **only** eligible links. A blocked edge cannot be restored by another traversable edge, but a different eligible route can reach the same vertex. Revision identity and interpretation of protocol text belong to the document layer.
- `path(count, edges, root, target)` returns one shortest directed path, including both endpoints. Ties use the smallest sequence of vertex indices, independent of link order. Reverse all edges to explain impact. For a filtered protocol graph, filter **before** tracing. The result is `[]` when unreachable and `[root]` for identical endpoints. For parallel links the result explains the vertex sequence only. The caller can resolve matching link labels using the source document.
- `pins(rows)` accepts triples of pinned revision, current revision and role. The low-level versions have range 0 through 4,294,967,295. The document layer separately requires positive consecutive revisions. Roles are Seed 0, Active 1 and Catalyst 2. Return 0 for equality, 2 for a mismatch with Catalyst, 1 for all other mismatches. The supplied role is never inferred or modified.
- Use lists or tuples. No strings, floats or booleans for integer arguments. Raw graph limits are 1 through 1,000,000 vertices and at most 4,000,000 edges or pin rows. Application data limits are stricter. An empty workspace has no root to analyze. Empty edge and pin arrays are valid. Invalid data raises `ValueError`. A missing engine or native failure raises `RuntimeError`.

## Replay the native checks

```sh
git clone https://github.com/KirtusJ/Canary.git /tmp/lattice-canary
git -C /tmp/lattice-canary checkout --detach c4fff4b2cd0ab9afb8341ff56eb597610a6aa665
cargo build --manifest-path /tmp/lattice-canary/Cargo.toml --locked --offline --release
make -C backend CANARY_DIR=/tmp/lattice-canary verify
make -C backend CANARY_DIR=/tmp/lattice-canary reproduce
make -C backend stress
```

- Default build checks the supplied digests for accidental drift, links only the Canary byte exports and compares all seven linked function bodies with their exports. Use a trusted checkout and local toolchain. A file digest establishes no publisher identity.
- `verify` additionally rechecks all three modules with Canary, regenerates the assembly exports and compares them byte for byte. `reproduce` also rebuilds all three modules and checks exact equality. Reproduction used GCC 14.2.0 on Debian 13 and Canary 0.1.2 built with Rust 1.101.0. Different compilers may select different instructions.
- `test` checks the API and short reference cases. `stress` adds longer checks. See [B1 baseline](qa/B1.md) and [B2 path checks](qa/B2.md).
- Canary's [safety model](https://github.com/KirtusJ/Canary/blob/c4fff4b2cd0ab9afb8341ff56eb597610a6aa665/docs/safety.md) assumes the caller honors the ABI and contracts. The loader, Python bridge and caller remain trusted. The checker is experimental. It cannot establish semantic correctness or human suitability by checking machine-code contracts.
