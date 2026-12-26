# Explore three worlds offline

Build a single HTML file in a fresh destination. Open it in a current browser with JavaScript and gzip DecompressionStream support. No server, login or internet connection is used while viewing.

```sh
make all
python3 -B demo/build.py Lattice-Tour.html
```

**Start at zero** rewinds the floating city to its empty volume. On smaller screens choose Revisions and drag to the beginning. Press Play to see the mesh appear. Orbit, zoom, change the depth cut, hide Details, select a record and compare two states. To see the full 2,068-record trade network, choose Archipelago and then Baselines.

This is a sample-only reader. It captures data and coordinates from the actual application during the build. The page reuses its compiled Humboldt interface and the same browser modules for projection, picking and time. The browser does not execute the native stack. The guide distinguishes the live product from the tour. Editing, arbitrary ticks, user workspaces, packet exchange and CLI operations require the application.

* Nine Knocks has 19 revision frames including zero, five baseline frames including live and five world ticks. It supports both the local volume and Field. A single full set of local positions is captured for this fixture. The live application can lay out a different ordering when opened from another selection.
* Archipelago has two baseline frames including live and 30 world ticks. It uses the field renderer. Its 2,069 revision steps are omitted from this portable build to avoid duplicating the growing history thousands of times.
* Strata has three baseline frames including live and 24 shifts. Open the two survey captures and inspect Quartz crown. Which height should the exhibit show? Its 2,318 records have authored coordinates. Zoom inside the groups to see individual marks. The revision axis is available in the installed application.

Use `python3 -B demo/check.py Lattice-Tour.html` in a built checkout with Playwright and Chromium to compare the saved frames with the live model and exercise the file offline.
