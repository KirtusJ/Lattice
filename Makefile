.PHONY: all native ui run test sdk proofs clean check-layout
PYTHON ?= python3
H = build/humboldt
all: native ui
native:
	$(MAKE) -C backend
ui: $(H) build/layout.hb build/volume.hb build/field.hb build/view.hb build/regions.hb build/atlas.hb build/time.hb build/depth.hb build/report.hb
$(H): runtime/humboldt-linux-x86_64.gz
	@mkdir -p build
	@gzip -dc $< > $@.new
	@echo "c78645390d945f449e1641b918d857e2d8fd304234eccc57c333fe3386611294  $@.new" | sha256sum -c --quiet
	@chmod 755 $@.new && mv -f $@.new $@
build/layout.hb: frontend/layout/layout.txt $(H)
	$(H) make $< --output $@
build/volume.hb: frontend/layout/volume.txt $(H)
	$(H) make $< --output $@
build/field.hb: frontend/layout/field.txt $(H)
	$(H) make $< --output $@
build/report.hb: frontend/report.txt $(H)
	$(H) make $< --output $@
build/time.hb: frontend/time.txt $(H)
	$(H) make $< --output $@
build/atlas.hb: frontend/atlas.txt $(H)
	$(H) make $< --output $@
build/regions.hb: frontend/regions.txt $(H)
	$(H) make $< --output $@
build/view.hb: frontend/view.txt $(H)
	$(H) make $< --output $@
build/depth.hb: taylor/Hops.hn $(H)
	$(H) make $< --output $@
run: all
	./lattice serve --open
test: all
	$(MAKE) -C backend test
	$(PYTHON) -m unittest discover -s test -v
	$(PYTHON) taylor/check.py taylor/Tide.hn $(H)
	$(PYTHON) taylor/challenge.py taylor/Tide.hn $(H)
check-layout: ui
	$(PYTHON) frontend/layout/qa.py --humboldt $(H) --stress
sdk: native
	$(PYTHON) test/sdk_client.py
proofs: all
	$(MAKE) -C proofs test
clean:
	$(MAKE) -C backend clean
	$(MAKE) -C proofs clean
	rm -f build/humboldt build/humboldt.new build/layout.hb build/volume.hb build/field.hb build/view.hb build/regions.hb build/atlas.hb build/time.hb build/depth.hb build/report.hb
