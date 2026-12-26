# Archipelago · Can all 24 skiffs race?

At dusk on day 15, the Moonwake crews expect to round the glassworks at Lantern Reach. Each skiff needs a silk pennant and a lit beeswax taper from the two lots reserved for the race. The *Night Jar* brought the pennants from Kite Sound yesterday. The *Windfall* unloaded four crates from Wick Atoll this morning. The harbor clerk has just opened the last crate.

Open **Archipelago** in Examples and find **Moonwake regatta**, or run these commands from a built checkout with a fresh database path.

```sh
export LATTICE_DB="$PWD/archipelago.sqlite"
./lattice init --sample archipelago
./lattice --pretty guidance moonwake
./lattice --pretty why moonwake landing-15-lantern-reach
./lattice --pretty diff "Before recount"
./lattice --pretty compare landing-15-lantern-reach 1
./lattice packet moonwake | ./lattice check-packet - --against
unset LATTICE_DB
```

## Which plan needs to change?

Follow **Lights for the skiffs** to the Wick Atoll delivery. The plan cites v1, four crates of six tapers. In v2 the fourth crate holds brass molds. Three crates give 18 lights, leaving **six skiffs short**. The lamp plan has a direct warning and the regatta inherits it. **Colors for the crews** still accounts for 24 pennants.

The *Before recount* lock and revision step 2,068 show the original tally. The last edit, step 2,069, corrects day 15 after the clerk has entered day 30. Only the lock records which versions were selected at that point. The live regatta packet contains the original tally among its 16 inputs. Its warning points to the selected v2. Read that revision in the workspace to learn what changed.

## Where did the pennants go?

Move through days 14, 15 and 16. On race day the pennant plan remains active and yesterday's landing falls outside the view. Its citation survives in the regatta packet. An omitted link in world time and a changed input answer different questions.

| World day | Records | Visible links | Omitted links | Look for |
| ---: | ---: | ---: | ---: | --- |
| 14 | 194 | 362 | 0 | Pennants arrive. Tapers sail from Wick Atoll. |
| 15 | 196 | 366 | 1 | Both plans feed the race. Only the lamp plan cites a superseded tally. |
| 16 | 192 | 360 | 0 | Regular trade continues. The race has ended. |

## Reproduce the ledger

[Taylor's register](../../taylor/ports.csv) supplies 24 port names, cargoes and market customs. The [host generator](../../core/archipelago.py) adds the fleet, routes, quantities, regatta, revision history and illustrative UTC timestamps. One vessel starts at each port. Every sixth sailing crosses between island groups. Each order runs from the day before departure through arrival, each shipment from dusk through the next dawn, and each landing lasts one day. All day bounds are inclusive.

The 672 crossings each have an order, shipment and landing. Adding the ports, vessels, race rule, two plans and regatta gives **2,068 records and 4,735 selected links**. The [sample tests](../../test/test_archipelago.py) compare fresh JSON and SQLite exports byte for byte, check fleet continuity and all 30 days, and verify packets against the source. They also try updating the lamp plan's citation and rolling the regatta forward with it, leaving the plan's text unchanged. The warnings clear, yet six boats still lack lights.

```sh
python3 -B -m unittest test.test_archipelago -v
```
