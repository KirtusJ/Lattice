SPLENDIDA_DIR ?= ../../tools-local/splendida
LEAN ?= lean
RUSTC ?= rustc
PYTHON ?= python3

.PHONY: test clean
test:
	@$(PYTHON) -B replay.py "$(SPLENDIDA_DIR)" "$(LEAN)" "$(RUSTC)"

clean:
	rm -rf build
