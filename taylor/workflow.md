# How Taylor participated

The project director handled the final product, language bindings, source control and release judgment. A disposable Tailorbird guest coordinated a sequence of bounded artifacts. The guest ran its own compiler, trial and Checkweighman. Fresh model participants answered the guest's requests through the home model relay. Other reviewers inspected the resulting products. This is an account of a particular run. Running Lattice itself needs none of this infrastructure.

## Reproduction boundaries

| Supplied input | SHA-256 |
| --- | --- |
| Tailorbird image | 9a5b4ad71c541850e6d7aa1842c4cd9eb84dcb3229ed2ce57de9b032a9d2e571 |
| Taylor harness ZIP | 8c14383f973fe09a386458fe9a4879ac8e21e4495b1292ff729257561d43f3b0 |

The private source image and harness remained outside this repository. Starting from that harness, the director removed the automatic clock start and supplied a separate host monotonic timer. The same VM lived across successive tasks. The first construction wish started the 10,800-second window. Real elapsed time includes guest pauses, setup after that point, independent tests and publication.

1. Copy the raw image onto a disposable working volume. Use a fresh OVMF 4M variables file, read-only firmware code, QEMU 10.0.13, q35, TCG, one CPU, 3,072 MiB, virtual USB storage and virtio networking. Run the serial and monitor channels privately. Only the working copy receives guest writes.
2. Forward guest `10.0.2.15:7332` to host loopback port 17332. Confirm guest reachability using MCP at `/mcp` and the session credential read from the guest itself. The commissioning checks included status, available tools and valid and malformed Humboldt programs. A stale credential failed before the successful check.
3. Select the home model in the Taylor application. A second, isolated local service receives the guest's streamed model requests. It pauses the VM while the director delegates one structured request. This service never receives the guest MCP credential. The assistant participant supplies one reply in the guest's requested format. The director reviews it for scope, then the relay resumes the guest and returns it via the model stream.
4. Capture actual guest results. Where Checked produces a separate examiner request, supply that request to a fresh participant. A review verdict never installs a file by itself. Inspect the guest dialog and decide separately whether to admit the result on the disposable machine.
5. Preserve only the synthetic, reviewed product and digests. Rebuild and test separately on the Linux host. Record any changes to Taylor's artifact or its interpretation. Keep execution logs, private settings, relay traffic and disks out of project history. End the VM after the exercise.

The checked relay process isolates work by assignment, with shared infrastructure. It does not enforce blinding or establish independent model lineages. An on-screen token count does not measure the host participants. The original model response is a proposal. The [record of adoption](README.md) identifies which parts made it into Lattice.
