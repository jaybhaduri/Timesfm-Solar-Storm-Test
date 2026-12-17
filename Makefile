PY = PYTHONPATH=src python3 -m storm
.PHONY: test smoke snapshot freeze check generate score
test:     ; PYTHONPATH=src python3 -m pytest -q tests
smoke:    ; $(PY) smoke
snapshot: ; $(PY) snapshot
freeze:   ; $(PY) freeze
check:    ; $(PY) check
generate: ; $(PY) generate
score:    ; $(PY) score
