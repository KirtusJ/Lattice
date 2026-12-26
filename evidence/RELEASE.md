# Lattice 1.0.0-alpha.2 · distribution record

Open docs/example/Lattice-Tour.html offline to explore. For the editable application, start with README.md. The browser user interface is local to the running Linux application. The tour is read-only.

## Identity

* Published review/volume-time · https://github.com/KirtusJ/Lattice/commit/28eda7b77a9a38bea2eeab7cfbe6e3ce546eb82a
* Included construction branch · 6323ac63300d6252e9da370b9b0fda3ac3361fce
* Git tree shared by both · 16a62f2f2aa151949d3144c8f7f872ef6f4ffe9d

The published branch was fetched after updating. Git diff was empty between its tip and the local bundle tip. The owner’s main branch was left in place. The two histories group changes differently. The bundle includes 57 commits after the assigned control, including intermediate failures. The ZIP contains that exact source tree plus this evidence directory and SHA256SUMS. The extracted-build.log transcript records a second build and test of the unpacked source before adding the transcript and clock receipt. The manifest detects byte differences relative to this copy. It is unsigned.

From the extracted Lattice directory check the unbuilt files with sha256sum --check --quiet SHA256SUMS. For historical source checks, use git clone --branch review/volume-time evidence/Lattice-baselines.bundle ../Lattice-history. This clone was tested by regenerating examples/notebook.json byte for byte and matching the Git source ranges, selections and pins. The application has no Git dependency for normal use.

## Reading the evidence

See audit/volume/README.md for settings, review findings and limits. The application under test was the clean 050ac44 snapshot. Later changes through 6323ac63300d6252e9da370b9b0fda3ac3361fce are documentation, screenshots, the reproducible read-only tour and the project notebook. The authority for an external claim stays with the cited original source. No certification is implied.

* v16 contains selected execution transcripts. The three columns in exit.txt are job label, exit status and approximate elapsed seconds. Jobs overlapped. The second proof pass, generated histories and corrected historical comparison ran separately. build and demo-build succeeded, the latter without stdout.
* The index command used no input ranges. Its empty comparison is retained for diagnosis only. See rc-receipts.log for the corrected comparison to the three archived RC files. It does not reexecute 826 histories against this build.
* history contains two additional generation runs on earlier checkpoints. See v16/generated.log for the last 48 paired cases. The first attempt with the old manifest could not import temporal. The adapter is audit/volume/histories.py.
* canary records compiler verification and reproduction of unchanged checked modules. The full proof replay is in v16/proofs.log. The optional compilers and browser distributions are external.
* Run python3 -B evidence/forwarding-check.py after make all. This final distribution check walks from each selected root independently, compares exact recipient counts and the first ten identities and distances with the native reverse walk, then checks for document changes. Its first draft incorrectly passed sample names to the boolean small-example switch, yielding two 14-revision results. Discarded those two results, switched to the named sample loader and asserted 18 and 2,069 revisions before accepting the corrected output.
* Workstation paths in the transcripts were shortened. Private submissions and the guest disk are intentionally excluded. Their observations are summarized in the review. Browser controls may use invented records even where motivated by a private case.

The commission opened 26 December 2026 at 17:32:21 UTC with a 3,600 second budget. The approved extension was 900 seconds. The construction cutoff was 18:47:21 UTC. The time record, where present, measures the session window, not CPU work or length of each participant's effort.
