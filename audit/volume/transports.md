# Recovery at the terminal, HTTP and MCP interfaces

## Claim and limits

An author who requests a check should receive a complete answer or an identifiable error. Another request should still work. A dropped connection, a lost request ID, a partial diagnosis, an output schema that rejects real results or a prompt that silently discards the next command would defeat this claim.

This is a local engineering review under the [volume charter](charter.md). The same builder wrote the changes and the [six tests](../../test/test_transports.py). I ran those tests on fresh builds of the original control `abe0b79` with the test file added, the branch before repair `ba35867` and the repair `7e60ddf`. All six methods exposed failures on both controls. All six passed after repair. The only application files that changed between the last two builds were [render.py](../../core/render.py), [mcp_stdio.py](../../core/mcp_stdio.py) and [cli.py](../../core/cli.py).

## M1 · A child exceeds its deadline

Python's [TimeoutExpired](https://docs.python.org/3.12/library/subprocess.html#subprocess.TimeoutExpired) inherits from `SubprocessError`. A handler for the built-in `TimeoutError` misses it. Lattice now raises `RuntimeError` for this failure and retains the original cause. [HTTP 500](https://www.rfc-editor.org/rfc/rfc9110.html#section-15.6.1) fits a local processing failure. [JSON-RPC §5](https://www.jsonrpc.org/specification#response_object) requires a known request ID to survive an error.

I checked the Tide field pack in the CLI and over loopback HTTP. In a temporary directory I substituted a child that ran `sleep 12` for the native program, leaving the eight-second timeout in place. The original HTTP request disconnected and the CLI printed a traceback. After repair HTTP returned 500 with JSON, the CLI returned 1 with JSON on stderr and empty stdout, and restoring the native program gave HTTP 200 on the same server. The fast tests inject the exception during packet checking, reader creation and a browser row request. No failed reader was published.

The MCP packet tool builds a packet through the query path and Canary. The separate CLI and HTTP packet checker invokes Humboldt. I could reproduce the MCP ID loss only by injecting a failing call. A synthetic Humboldt call and a raw timeout at query dispatch both returned a null ID on the controls. Converting the renderer exception alone still lost the second ID. Handling unexpected failures at dispatch now retains `trace-7` and `7` respectively with error `-32603`. A ping with ID zero then succeeds. No natural MCP timeout or client hang was observed.

## L1 · A complete diagnosis at the byte boundary

The [MCP resource contract](https://modelcontextprotocol.io/specification/2025-11-25/server/resources#error-handling) allows protocol errors. The [stdio transport](https://modelcontextprotocol.io/specification/2025-11-25/basic/transports#stdio) carries newline-delimited messages. The 2 MiB payload limit and error `-32010` are Lattice choices. The two workspace resources now share the read tool budget. The tool counts its generation and value together. The resource counts the JSON document inside its text field.

I revised a target cited by 4,096 differently labeled links. Four-byte characters made a character count insufficient. One extra ASCII byte took the payload over the threshold. Both controls returned the oversized resource in a 2,187,405-byte reply. After repair, JSON and SQLite through real stdio pipes agreed on these sizes, excluding the final newline.

| Diagnostics bytes | Reply bytes | Observed result for request 0 |
| ---: | ---: | --- |
| 2,097,152 | 2,187,404 | Complete resource, byte-identical to the CLI document |
| 2,097,153 | 140 | Error `-32010` with CLI guidance, no result |

The diagnostics tool declined both documents because of its extra generation and value fields. The next summary succeeded in each session. Escaping and framing can take a valid reply above 2 MiB. The server still computes and encodes a complete diagnosis before checking length. These tests establish neither a process memory cap nor a wire limit.

## L2 · Tool output declarations

MCP [2025-06-18](https://modelcontextprotocol.io/specification/2025-06-18/server/tools#output-schema) and [2025-11-25](https://modelcontextprotocol.io/specification/2025-11-25/server/tools#output-schema) make output schemas optional and require declared shapes to match structured data. The control omitted the declarations. Each tool now specifies a nonnegative integer generation and an array or object value appropriate to that tool. The text copy remains available. Nested domain fields still need their own checks.

In a separate pipe replay I called every advertised tool on Tide using the required arguments in the regression test. Both protocol versions, both stores and both permission modes yielded 124 successful results. Python jsonschema 4.26.0 checked the schemas and accepted all results under Draft 2020-12. It rejected seven mutations per result, 868 in total. I removed each required field in turn, tried a negative, boolean or string generation, exchanged object and array values, and added an extra field. A missing snapshot in each session produced a tool error without structured content.

## L5 · Empty input

[Text readline](https://docs.python.org/3.12/library/io.html#io.TextIOBase.readline) returns an empty string at EOF. Stripping the line first made pressing Enter on a blank line look like EOF. The controls exited silently before `summary`. The repaired shell skipped blank and whitespace-only lines, returned exactly one summary, then stopped on EOF, `quit` or `exit`. Existing read-only restrictions remained in force.

## Regression replay

Run from a built source tree on the supported Linux host. The first test command passed all 24 methods on Python 3.12.16. The optional MCP Python SDK 1.29.0 client passed four sessions covering the two stores with and without writes. The extra wall-clock and schema observations above supplement the repeatable tests. These are finite recovery checks on a single host.

```sh
make all
python3 -B -m unittest test.test_ports test.test_handoff test.test_transports -v
python3 -B test/sdk_client.py
```
