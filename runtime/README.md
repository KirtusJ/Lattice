# Reproducing the frontend runtime

The [Humboldt source](https://github.com/KirtusJ/Humboldt/tree/32e42db79d6a222f8ee434e8cf417022855d6b6c)
and executable are by Kirtus Justus, MIT. Lattice ships a gzip copy of
the Linux x86-64 executable. Its decompressed SHA-256 is
`c78645390d945f449e1641b918d857e2d8fd304234eccc57c333fe3386611294`.
The Makefile verifies that value when it extracts the runtime. No
Emperor installation or remote compiler is required.

The [Windows builder](../ports/windows.py) uses `humboldt.exe` from the same revision. It checks SHA-256
`05aeed9d3b72d90c73aeddfd677cf3e65db0643dcdb33613cab6ffabb36ac270`
on downloads, cached copies and offline inputs. No Windows executable is committed here.
Tailorbird OS uses its own compiler and receiver for the [review program](../ports/tailorbird/README.md).

## Independent execution path

Use a trusted clone and review the pinned upstream build scripts before
running them. The check runs Python from that commit. Use a disposable
environment without credentials. After fetching the repository the check
works offline with Git and Python 3.10 or later.

```sh
git clone https://github.com/KirtusJ/Humboldt.git ../Humboldt
python3 runtime/reproduce.py ../Humboldt
```

The checker reads Git objects into a temporary directory, compares the
local bytes with upstream, then rebuilds both upstream targets with a
second interpreter written in Python. It checks gates, routines and both
executables. It neither runs the shipped executable nor installs anything.
Matching output establishes agreement with the pinned inputs, including
shared compiler sources. It cannot establish their safety or authorship.

## What it runs

The Makefile compiles nine programs for the workbench shell, Regions,
Atlas, time, the offline reader, three layouts and the Hops traversal
check. None requests file, network or command powers. The host owns
storage and the browser owns interaction.

Static frontend assets are local. Inter Variable Latin and IBM Plex Mono Medium Latin come from @fontsource-variable/inter and @fontsource/ibm-plex-mono 6.0.0 under the SIL Open Font License. Icons are a subset of lucide-static 1.96.0. License texts are adjacent to those files.
