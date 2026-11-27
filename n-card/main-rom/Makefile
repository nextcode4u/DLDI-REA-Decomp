CC ?= cc
CFLAGS ?= -O2 -std=c99 -Wall -Wextra -Werror
CPPFLAGS += -Iinclude
SRC = source/bootstrap.c source/arm9.c source/arm7.c source/xmenu.c

.PHONY: all test clean
all: build/test-main-rom

build/test-main-rom: $(SRC) tests/test.c include/ncard_boot.h
	mkdir -p build
	$(CC) $(CPPFLAGS) $(CFLAGS) $(SRC) tests/test.c -o $@

test: all
	./build/test-main-rom

clean:
	rm -rf build
