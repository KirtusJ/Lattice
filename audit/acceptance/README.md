# RC1 objections and B10.1 corrections

The [examiner](rc1.md) built a fresh public archive and exposed two more C4/C5 disagreements outside the existing checks. The [new port tests](../../test/test_ports.py) failed in nine subcases on that application. Their [red lock](https://github.com/KirtusJ/Lattice/commit/354dcbb75fe0644a20be12500a38f61b759470a8) is retained. The original 21-stage candidate run was already underway. A successful run would leave these objections standing.

1. **Five literal queries returned nothing.** An embedded quote, backslash, newline or tab can be escaped in the serialized JSON. The search now checks the original nested strings and field names as well as the canonical text. Tests include a protocol sentence, a component and a structured numeric fragment. The original press exercise returned exactly one result on each of the five queries after correction.
2. **Four deep frames returned a parse error with no request ID.** The MCP envelope had consumed two levels of the tool argument allowance. In the create case, 28 and 29 nested arrays should be admissible. At 30 and 31 both transports should decline the change and keep generation zero. The corrected implementation validates the envelope separately and applies the existing data rules to tool arguments. The latter cases retain the request ID and receive −32602 with a depth-specific explanation. The [JSON-RPC error table](https://www.jsonrpc.org/specification#error_object) distinguishes invalid parameters from parse errors. [RFC 8259 §9](https://www.rfc-editor.org/rfc/rfc8259.html#section-9) permits parser limits. The object-level choice of 32 is specific to this project.

The two new methods failed in 5.219 seconds. After correction all thirteen methods of test_ports passed in 34.415 seconds. The independent press script then retained the same 2,928-byte archive, 1,842-byte canonical packet and 12,324-byte reader sizes. MCP and CLI matched on both stores. The original depth script reported acceptance at 27–29 and refusal at 30 with an unchanged workspace. The depth test counts single-element array wrappers around a scalar in the stated batch, not arbitrary document shapes.

## Replay

Use the CLI and local MCP scripts after building. Each run writes receipts to a fresh directory outside the checkout. Only the executable lookup has been adapted to target a selected build. To replay against another archive set LATTICE_ROOT to its absolute path.

```sh
d="$(mktemp -d)"
python3 -B audit/acceptance/examine.py "$d/press"
python3 -B audit/acceptance/depth.py "$d/depth"
python3 -B -m unittest test.test_ports -v
```

Time stamps in the press exercise vary. The printed nested transport observations are diagnostic. The regression assertions are in test_ports. These are functional probes, with no implied search relevance or throughput guarantee.
