BASE ?= http://localhost:8000/
.PHONY: test build serve
test:   ; pip install -q -r navgen/requirements.txt && python navgen/tests/test_build.py
build:  ; python navgen/build.py --base $(BASE)
serve: build ; cd navgen/dist && python -m http.server 8000
