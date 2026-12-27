# Run from the repository root with make -C backend. No network needed.
CANARY_DIR ?= ../../tools-local/canary
CANARY ?= $(CANARY_DIR)/target/release/canary
PYTHON ?= python3
WRITER ?= gcc
CFLAGS_WRITER := -std=c11 -O1 -fno-tree-loop-optimize -fno-tree-vectorize \
  -ffreestanding -fno-tree-loop-distribute-patterns -fno-stack-protector \
  -fno-jump-tables -ffunction-sections -fno-ipa-ra -fno-ipa-stack-alignment \
  -fcf-protection=none -mno-red-zone -fno-asynchronous-unwind-tables \
  -Wall -Wextra -Werror
LIB := build/liblattice.so
EXPORTS := checked/graph.s checked/lattice.s checked/route.s
.PHONY: all integrity verify reproduce test stress clean
all: integrity $(LIB)
integrity:
	@test "$$(uname -sm)" = "Linux x86_64" || (echo 'This Makefile targets Linux x86-64. On Windows use python ports/windows.py.' >&2; exit 1)
	@sha256sum --check --strict --quiet checked/SHA256SUMS
$(LIB): $(EXPORTS) Makefile checked/SHA256SUMS | integrity
	@mkdir -p build
	@set -eu; tmp=$$(mktemp -d build/link.XXXXXX); trap 'rm -rf "$$tmp"' EXIT; \
	$(CC) -shared -nostdlib -Wl,-z,noexecstack,-z,relro,-z,now,--build-id=none \
	  $(EXPORTS) -o "$$tmp/liblattice.so"; \
	$(PYTHON) qa/identity.py "$$tmp/liblattice.so"; \
	mv -f "$$tmp/liblattice.so" $@
verify: all
	"$(CANARY)" check --bare checked/graph.canary checked/lattice.canary checked/route.canary
	@set -eu; for name in graph lattice route; do \
	  "$(CANARY)" object checked/$$name.canary -o build/$$name.s; \
	  cmp checked/$$name.s build/$$name.s; \
	done
	$(PYTHON) qa/identity.py $(LIB)
reproduce: verify
	$(WRITER) $(CFLAGS_WRITER) -c src/lattice.c -o build/writer.o
	"$(CANARY)" adopt build/writer.o src/contracts.json -o build/lattice.canary
	$(WRITER) $(CFLAGS_WRITER) -c src/route.c -o build/route.o
	"$(CANARY)" adopt build/route.o src/route.json -o build/route.canary
	"$(CANARY)" pick "$(CANARY_DIR)/std/x86-64.canary" canary_links canary_reach -o build/graph.canary
	cmp checked/lattice.canary build/lattice.canary
	cmp checked/graph.canary build/graph.canary
	cmp checked/route.canary build/route.canary
test: all
	$(PYTHON) qa/identity.py $(LIB)
	$(PYTHON) -m unittest discover -s qa -v
stress: test
	$(PYTHON) qa/stress.py
clean:
	rm -rf build
