# A passing suite and an incomplete recommendation

What would a reader know with only a Lattice handoff? Open [proposal.html](proposal.html) from the downloaded source. The recommendation has no pin warnings. Its measurements include the remaining dense-graph problem. It carries the applicable review rule. **RC2 was superseded.** This packet deliberately freezes the proposal before the [reader objection](../acceptance/rc2.md) entered the argument.

## Follow the choices

From the repository root, use a fresh filename.

```sh
make all
./lattice --db inquiry.sqlite import audit/decision/review.json
./lattice --db inquiry.sqlite check-packet audit/decision/proposal.packet.json --against
./lattice --db inquiry.sqlite --pretty show action --lock "RC1 objections"
./lattice --db inquiry.sqlite --pretty compare action 1 --to 2
./lattice --db inquiry.sqlite serve --open
```

- Open **Recommendation** and follow **Full run**. Both candidates passed 21 stages. Open Payload on each version to see the different input manifests and commit IDs.
- Follow **Press archive**. The [initial examination](../acceptance/rc1.md) found two issues outside that first suite. The [later run](../qualification/stages/functional.txt) included regression tests for both. The decision added a third input, **Dense view**, even though the suite already passed.
- Choose **RC1 objections** under Baselines. The earlier decision to hold still cites the old measurements. A packet of the successor says nothing about the original failed queries beyond what its author chose to include.

## Rebuild the handoff

```sh
python3 -B audit/decision/replay.py
```

[The replay](replay.py) reads archived qualification results and the examiner's account, applies three batches, checks the earlier decision and reproduces the [workspace](review.json), [exact packet](proposal.packet.json) and HTML. It also tries a shortcut on a separate copy. After replacing the old pins, the recommendation still says to hold RC1. Every drift warning clears and the dense case remains outside the argument. Updating evidence, choosing relevant evidence and interpreting it are three different actions.

The two recommendations are an illustrative reconstruction of the review, with a fixed fixture clock. The underlying observations are from this project. Their actual run times are in the payloads. The replay does not rerun the suite or grant release approval. The packet itself was transmitted to the disposable Tailorbird guest for a separate critique.

## Taylor challenges the proposal

The 3,625-byte [CLI packet](proposal.packet.json) went to proposal.txt via MCP. The readback matched the file SHA-256 bb6e5a4e647104ac1560992a0c534cb2c3d3f342bb267399b902b362744ad00d. The director attached it to the guest request for two fresh model participants through the [local relay](../../taylor/workflow.md). Neither participant received repository access for this task. The critic accepted the [note](taylor.txt) while pointing out that RC2 had already passed the two named tests. The useful extra step was to apply the **same** tests on the old and new code. The director accepted the 682-byte text into the disposable guest only.

| Guest turn | Request SHA-256 | Returned SHA-256 |
| --- | --- | --- |
| 11 | 9f8a5e4aa4fddee37567571111e7ef0b0383ef68576a6bdc7f4c4cf60931171d | 0f090a3770b6373cb17ad66f0dfae5937d14eacf7d6fd767fa06ff8b435f4f06 |
| 12 | c67f3fe4604d18f938e8e1585c94de7b4630348c8c101d40424e6bca73ca7653 | c056f1898e9cd8c35f124c3315ea425c2b7595bbef1866f430b1104271f8c750 |

### First request · match the cases

Fresh copies of three built archives used the same [test file](../../test/test_ports.py), SHA-256 47fad767b5fe1e90e8cc130a682d8a011ebd12f09d4f89cd4c78b2f2617fb101. The two methods had to be added to the test file in the RC1 copy. No application file was replaced. The failing transcript substitutes a placeholder for the checkout location and omits trailing spaces.

| Application | Methods passed | Failed subcases | Transcript |
| --- | ---: | ---: | --- |
| [RC1](https://github.com/KirtusJ/Lattice/tree/b3ae65359a36208b4e44d8502cf18e3dccc6e6f4) | 0/2 | 5 searches and 4 depths | [RC1](rc1.txt) |
| [RC2](https://github.com/KirtusJ/Lattice/tree/4e6a5202e4c1257b61b9682ebf9980b090cf42b6) | 2/2 | 0 | [RC2](rc2.txt) |
| [RC3](https://github.com/KirtusJ/Lattice/tree/b4b4171e30613fd7de982dfc814968a3496d66ea) | 2/2 | 0 | [RC3](rc3.txt) |

```sh
python3 -B -m unittest -v test.test_ports.PortTests.test_literal_and_encoded_search test.test_ports.PortTests.test_batch_depth_excludes_transport_fields
```

### Second request · follow obscured dependencies

The nine reported contacts concern sampled caption rectangles. Inspector pagination demonstrated enumeration. Tracing a particular affected record from that list is a different test. Human comprehension would require evaluation with users. No participant study is implied.

The [follow-up on RC3](../contacts/README.md) reproduced the nine contacts. Using named inspector controls, the examiner traced each affected route and all five unrelated caption records, then compared their complete payloads. The visual defect remains.
