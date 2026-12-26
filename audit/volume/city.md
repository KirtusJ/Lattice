# Nine Knocks · which lamps count?

By the fifth tide era the streets can float. Each street has one vote on where to take the city next. Some lamps mark the doors of houses lost to the water. Should those lamps move too?

Open **Nine Knocks** in Examples or run these commands from a built checkout with a fresh database path.

```sh
export LATTICE_DB="$PWD/city.json"
./lattice init --sample nine-knocks
./lattice --pretty slice --step 2
./lattice --pretty slice --tick 5
./lattice --pretty compare dives 2 --to 3
./lattice --pretty guidance vote --lock "Sunken doors"
./lattice --pretty guidance vote
./lattice packet vote | ./lattice check-packet - --against
unset LATTICE_DB
```

## Three ways through the city

**Writing order.** The author sketches an ending at step 2. Only pilots vote. Step 3 goes back to the kilns that made the first signal jars. Both *Lantern Dives* and *The Light Vote* have two children of v1. Compare v2 with v3 to see where each story forked.

**Saved choices.** Follow the pin from *The Light Vote* to *Lantern Dives*. The last two baselines share a revision prefix. A rollback and a decision to withhold canon leave no new revision for a step slider to show.

| Selection | Step | Vote | Selected dives | What happens to the lamps |
| --- | ---: | --- | --- | --- |
| Pilots only | 14 | v1 | v1 | The pilots set their own lights afloat. The vote has no pin to the divers. |
| A lamp per raft | 16 | v2 | v2 | Each raft cuts a lamp free. Its citation agrees. |
| Sunken doors | 17 | v2 | v3 | The divers now tie memorials to doors. The ballot still cites the order to cut the cords in v2. |
| Disputed lights | 17 | v2 | v2 | The pin matches again. With no canon for the dives, the warning remains. |
| Live | 18 | v3 | v3 | Streets launch separate ballots from the square. The red cords stay tied. |

**World time.** Each tick includes both endpoints of a record's interval. At tick 5 the divers remain and the jars have fallen silent. The divers' pin to the jars survives in the full workspace. An omitted link here has a visible source and an input outside the era.

| Tick | Visible records | Visible links | Omitted links | Change to look for |
| ---: | ---: | ---: | ---: | --- |
| 1 | 5 | 6 | 0 | Children carry the signal from the jars to the weir. |
| 2 | 8 | 12 | 0 | The sisters levy a toll in jars. |
| 3 | 10 | 16 | 0 | Doors become rafts. The quay takes shape. |
| 4 | 9 | 12 | 5 | The council and divers arrive. The last jars still sing. |
| 5 | 9 | 14 | 5 | The square and vote replace the jars and weir. |

## Source and review

[Taylor's table](../../taylor/nine-knocks.csv) supplies all 14 selected titles, IDs, sentences, intervals and 27 ordered dependencies. The [host conversion](../../taylor/nine_knocks.py) adds the roles, facts, relation labels, guidance, alternate drafts, selections and illustrative UTC stamps. The square is a Seed because its design is a prototype. The loom is Active. The council is a Catalyst because its representation rule governs the final vote through the square. Roles express editorial choices.

**Adverse case.** Recreate *Sunken doors* on a copy and repair only the vote's pin. The packet verifies with zero warnings. The ballot still says “cut its red cord” while the divers say “Leave the red cords tied.” The live fork rewrites the ballot and changes its inputs. Checking pins cannot settle the story.

**ACR QA · supported in this scope.** The same builder wrote the [six sample tests](../../test/test_nine_knocks.py). The replay checks fixture bytes, active IDs and edges against the CSV at ticks 0–6, both forks, the rollback, the adverse repair and five vote packets against their source. The live packet contains all 13 inputs. It carries guidance from the divers and council. The old knocking signal reaches the quay but stops short of the ballot. The [geometry checks](layout.md) also pass on 24 city projections covering steps 4–18, five eras and four locks. These checks cover the initial pose. Rotation, browser readability and user performance need separate evidence.

```sh
make all
python3 -B taylor/nine_knocks.py --check
python3 -B -m unittest test.test_nine_knocks test.test_examples test.test_temporal -v
```

All 15 tests passed locally, including JSON and SQLite sample round trips. Run the generator without `--check` to rebuild [the fixture](../../samples/nine-knocks.json). Repeat the checks after edits to the table, generation script, time projection, layout or handoff rules.
