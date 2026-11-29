CC ?= cc
CFLAGS ?= -O2 -Wall -Wextra -Wpedantic
PYTHON ?= python3
SOURCES = source/image.c source/burn.c source/writer.c

.PHONY: all test compare clean
all: build/libdsflash2.so

build:
	mkdir -p $@

build/libdsflash2.so: $(SOURCES) source/dsflash2.h | build
	$(CC) $(CFLAGS) -std=c99 -fPIC -shared -o $@ $(SOURCES)

test: all
	$(PYTHON) tests/test_decomp.py

compare: all
	$(PYTHON) tests/test_decomp.py --exe "$(EXE)" $(if $(ROM),--rom "$(ROM)")

clean:
	rm -rf build
