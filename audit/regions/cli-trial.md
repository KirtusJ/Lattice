# Coast CLI trial A

I could not establish a visit-to-visit change from the cited records. Tide window says the team entered the cove only once. First dive says a missed visit is a gap, never zero. Only plots with recorded visits qualify under the current counting rule. The questions supply no survival count or location of demonstrated recovery.

## What I found

- At the root, Can we compare visits? (`summary` v1) has three direct `uses` pins, all v1. First dive (`notebook`) and Tide window (`tide`) are visible. Canopy recovery (`survey-0`) is inside Pacific coast. The single omitted outgoing pin is that third citation, confirmed with `show summary`. Tide also uses First dive.
- Canopy recovery asks “Where is kelp recovering?” Its single input is Bay survey, which leads through Young kelp and Recruit density to Winter survival (`survey-1` through `survey-4`, all v1). Winter asks “How many survived winter?” Find it at Pacific coast → Monterey Bay → South reef → Transect B → Quadrat 7. Its empty edge list hides a pin to Counting rule v1 outside this frame.
- The only changed selection since First survey is Counting rule (`method`) v1 → v2. The earlier text asked to compare the same plots across visits. The new text explicitly requires a recorded visit and treats a missed visit as unknown. The former text did not say to use zero. Neither Winter survival nor First dive was revised. Both still cite v1.
- The packet warns that the cited v1 differs from the selected v2. This calls for review. It does not establish a false claim or missing canon. Per docs/integration.md, risk measures proximity to a direct warning. Winter and First dive have 1, Tide and the summary have 2 via First dive, and Canopy recovery has 5 via four links to Winter. All five had 0 at First survey. Winter's omitted count remains 1 in both views. Omission and warning are independent here.

## Command log

Built in isolation. No workspace write commands. No failed commands. The combined README and help display was clipped in the middle by the output limit. I used the available CLI help and targeted documentation excerpts. I found Winter by title and located it directly before reading the public operator walkthrough. I did not traverse each child key manually.

```sh
mkdir rPilotA && git -C Lattice archive 623f51c | tar -x -C rPilotA && cd rPilotA && make all && ls
head -90 README.md
./lattice --help
```

Each line below was run with the prefix `./lattice --db examples/Coast.json`.

```text
summary
regions --help
regions
search "Can we compare visits?"
show summary
dependencies summary
search recovery
search winter
diff "First survey"
diagnostics
regions --locate survey-0
regions --locate survey-4
show survey-0
show survey-4
show notebook
show tide
versions method
trace summary
show --help
show method
show method --version 1
show survey-1
show survey-2
show survey-3
regions --locate survey-4 --lock "First survey"
regions --lock "First survey"
regions --locate survey-0 --lock "First survey"
packet summary | python3 -c 'import json,sys; p=json.load(sys.stdin); print(p.keys(),p.get("warnings"))'
```

Public documentation checks interleaved with the last reads

```sh
grep -inE "risk|omitted|warning" docs/{sections,operator}.md README.md
head -50 docs/operator.md
sed -n '107,122p' docs/sections.md
grep -in "risk" docs/*.md | head -15
sed -n '103,111p' docs/sections.md
```

## First-use friction

Search and locate worked together well. The root returns numeric edge pairs and an aggregate omitted count. I needed a separate read to identify the missing target. Node order changed under the lock, so I compared by ID. The numeric risk scale required looking up the integration guide. A short help reference would help. The live dependencies list showed method v2 while trace showed v1. Reading both and checking the packet resolved which version the summary actually relied on.
