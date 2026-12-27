# Choosing what stays visible

For absolute distances and sizes, use [Atlas](atlas.md). Field positions express placement in the normalized cube.

Open **Workspace data → Examples → Strata**. Keep **Field** on. The outlined hexagons in the opening view collect nearby positions. Click one to look closer or Shift-click it to list just that group. With the graph focused, press **G** to list every record whose center was in view when the list opened. This includes hidden members of groups. The compass offers the same list. Search by title or ID when two marks occupy the same place.

![Looking into Crown Rim. Only a portion of the field is on screen.](screens/strata-zoom.webp)

## Explore without editing

* Select **Settings → Field detail → Spatial groups**. Automatic considers more than 650 points, the number of links and the available area. **Group at any size** permits groups even on small surveys when the geometry allows. **Off** keeps each point separate. On a dense field Off can cost substantial time to draw.
* Zoom toward a group. Its children appear as their projections become distinguishable. The frame counter reports the number of underlying centers inside the view. A group is a camera-dependent summary. It confers no shared role, truth value or new edge. Check the inspector, Records and exact pins for evidence.
* **Label priority** favors review warnings, connection count or Catalysts. Your current selection and browser pins have priority. Use exact pins to keep a particular revision visible when it is displayed. A priority point can still be behind a cut, outside the window, directly beneath another point or without room for text. Use the list to recover it.
* At 300% or closer in a sufficiently wide live Field, up to eight captioned points can show excerpts. When the view settles, Lattice requests at most 96 characters each for those exact revisions. Leaving the view drops those entries. Turn this off under **Field detail** when screen sharing. The time viewer and offline tour do not fetch excerpts.
* **Labels → auto** is the recommended setting. Explicitly showing all labels in a small local or flat view can obscure markers. **None** preserves the selection. Large Field views always limit text.

The cube stays fixed. The spatial index, IDs, titles, anchors and working links stay in memory. The renderer can skip whole branches, discard offscreen drawing work and fetch details on demand. This design still has an initial loading and indexing cost. The workspace limits remain in force.

## Save a location

1. Choose **Revise → Placement**. Enter X, Y and Z in the closed interval from −1 to 1. Positive Y points down before rotation. Choose **Use current point** to copy a visible location when available.
2. In 2D, drag a point to try a position, then use **Revise → Placement → Use current point** before leaving the view. This takes X and Y, preserving the saved Z or starting at zero. A drag by itself is temporary. Locations outside the cube require manual entry.
3. Optionally choose **Keep visible outside groups**. This also works with an automatic position. Save the revision. A previous baseline keeps the previous coordinates. Merely inspecting an earlier revision does not change the live selection on the graph.
4. Name your axes under **Settings → Placement**. Names apply to fixed coordinates. Save the physical units, origin, direction and conversion rule in exported record facts or a Protocol if others need them. A label alone does not transform the data. The [Strata example](../audit/adaptive/strata.md) gives a reversible mapping to centimetres.

Position and featured status travel with each revision in the workspace and exact payloads. Browser preferences, pins and custom axis names do not. Recheck the local names and pins after restoring different contents under the same workspace name and path. Toggle **Use saved coordinates and featured records** to compare with the automatic layout without editing history.

## Interchange

Use one optional object in the revision's `components` array.

```json
{"type":"lattice/placement/v1","xyz":[-0.1,0.25,0],"featured":true}
```

All three coordinates must be numbers. Booleans are invalid. The only allowed alternative to a triple is `null` with `featured: true`. Omit the component for the ordinary automatic case. Unknown keys, missing keys, malformed values or duplicate placement components disable this interpretation. The editor asks you to repair the raw component. No repair is performed on read. Edit either the placement fields or raw components in a single revision. The [parser](../core/placement.py) is shared by placement indexing and the editor.

The automatic layout still derives anchors from the graph. In a mixed survey an automatic neighbor may fall close to a measured point without having a measured location. In 2D, records with the same X and Y share a point even when Z differs. Shift-click the point to cycle through them, or use Tab and Enter to choose a record. A drag moves only the chosen record. Use Field and the picker to investigate depth. Keep confidence judgments and measured units explicit.
