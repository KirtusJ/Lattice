# Reading a changing mesh

A Catalyst can be useful for one period, lose support and later become useful again. An editor needs to see which inputs came together and which earlier decision still cites them. This is why the volume and the clock are separate. Turning the camera disambiguates crossings. Advancing time changes the records under inspection. Neither operation edits the document.

![An empty workspace with a centered cloud inside a gridded cube.](screens/empty-dark.webp)

The grain is a depth cue with no IDs, links or hit targets. Turn it off in Settings. Only records count. Automatic coordinates have no units. Add [revision-specific coordinates and axis meanings](placement.md) for a measured survey. Distance, direction on the screen and color saturation cannot establish support or causality. Inspect a link to see which revision it cites.

## Move through space

| Action | Pointer or touch | Keyboard or controls |
| --- | --- | --- |
| Orbit | Drag the cube | Shift + arrows on the canvas or compass buttons |
| Scale | Wheel or pinch | + and − |
| Translate | Shift-drag or middle drag | Arrow keys |
| Find one record | Select it and use the circle beside Fit | Search with Ctrl/⌘ K, then Locate |
| Look behind a layer | Open the axis compass and adjust depth | Focus the slider and press arrows |
| Recover | Fit the current angle in the compass, or reset | 0 returns to the opening angle and scale |

Locate clears the cut and keeps the selected point in place as you turn. During free rotation a corner can leave the window. Fit this angle recenters that orientation. An arrow runs from a dependent record to its input. Impact traverses backwards. Amber dashes indicate changed pins or a missing canon choice. Overlap can still hide a point. Use Records, the inspector or the frame picker for exact identity.

The local volume relaxes springs around stable ID anchors. It shows up to the configured count, at most 180, and can reduce a dense neighborhood to center links. Field places the entire selected set with a separate Humboldt layout. A live workspace over 180 records opens in Field. It samples at most 2,100 background edges and emphasizes up to 420 incident links per selected record. The readout indicates sampling. Near and far points can share screen space. Zooming is independent of the storage limits. A small Focus or Impact set receives a local layout. Clear it to return.

A dense Field can show an outlined hexagon for a group of close positions. Click it to zoom, Shift-click it for exact membership or focus the canvas and press **G** for all centers in the viewport. The [placement guide](placement.md) explains grouping, caption priority and temporary versus saved positions.

## Move through time

| View | Meaning | Where it can mislead |
| --- | --- | --- |
| Revisions | After the first N entries, show the latest revision encountered for each ID. Zero is the empty cube. | A prefix can end inside a transaction. Choosing an older version or withdrawing canon can leave no new revision. Canon is unknown here. |
| Baselines | Saved selections and canon choices, then live. | A baseline preserves selections within the archive. It does not capture an entire past file or an original generation number. |
| World | Live selections active at an integer tick. Both endpoints count. | Untimed records remain. An input outside the frame is omitted from that frame’s analysis and still exists in the underlying packet. |

Add an interval under **World time** when authoring. For the exact JSON, malformed-tag policy and CLI examples, see [the contract](integration.md#choose-a-time-view). Large spans use boundary stops. Enter an intermediate tick directly. Playback advances one stop at a time, without assuming a physical duration. It can be paused or stepped manually.

![A one-day slice of the full trade graph. The event, supporting plans and one outside citation are inspectable.](screens/archipelago-time.webp)

**Compare from here** holds one frame within the current axis. The summary counts entrances, departures and changes of revision or canon. The pin summary compares source ID, relationship, target ID, exact version and forwarding flag. A revision can change with no pin movement. Dotted rings identify new or changed visible records. The list shows up to 50 differences. Departed records have no active point. Switching axes clears the comparison. Time uses a stable automatic reference layout within a sweep. A saved position follows the displayed revision. A local recenter or renderer change can re-lay out the set.

Moving the slider can reuse a confirmed frame while membership stays the same. An uncached change can take longer. Check the confirmed frame name during a seek. The previous frame stays visible with its actions disabled until a replacement is ready. Close time and refresh on a workspace conflict. This also applies to export from an open workspace that changed elsewhere.

For two saved states, open **Baselines**, choose **Compare with live**, then select another baseline. A changed selection can involve the same body text. Use the revision pair for the actual changed fields.

## Follow evidence before publishing

In [Archipelago](../audit/volume/archipelago.md), open the lamp plan and choose Review pins. Compare the two counts before changing the citation. For one changed pair the comparison expands automatically. A pin-only successor can clear the warning while still claiming that all boats have lights. Record a reasoned judgment from the subject revision. The review belongs to that exact ID and version. A broken binding anywhere along that assessment's parent branch invalidates its descendants. Create a new assessment on the intended version. The author label tracks the most recent change of reason or outcome. It is self-reported.

Review handoff searches all exact citations by title, ID or version. It displays at most 80 matches. Clearing the search restores the list. A complete source comparison requires the packet and its source. No view or packet decides whether the reasoning is good.
