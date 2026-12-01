# Host tests use fixtures from the full checkout. The standalone build
# above has no dependency on them.
ifneq ($(wildcard ../r20/unified/test_bus_wait.py),)
HOST_CC ?= cc
PYTHON  ?= python3

FORMAT_LIB := $(BUILD)/format-host.so
FORMAT_SRC := ../research/udisk/format-native.c ../research/udisk/runtime.c ../research/udisk/payload.c ../recovery/nrioTool/sector-zero.c
FORMAT_HDR := ../r20/source/card/nand_ecc.h $(wildcard ../research/udisk/*.h) ../recovery/nrioTool/sector-zero.h

$(FORMAT_LIB): $(FORMAT_SRC) $(FORMAT_HDR) Makefile mk/tests.mk
	@mkdir -p "$(@D)"
	@echo "  HOSTCC  $@"
	$(Q)$(HOST_CC) -I../r20/source/card -std=c11 -O2 -shared -fPIC -Wall -Wextra -Werror $(FORMAT_SRC) -o "$@"

ifeq ($(STANDARD_BUILD),1)
$(BUILD)/test-zone-math: bench/test_zone_math.c source/ftl/zone_math.h
	@mkdir -p "$(@D)"
	$(Q)$(HOST_CC) -std=c11 -O2 -Wall -Wextra -Werror "$<" -o "$@"

test: $(BUILD)/test-zone-math
endif

test: $(DLDI) $(FORMAT_LIB)
ifeq ($(STANDARD_BUILD),1)
	"$(BUILD)/test-zone-math"
endif
	$(PYTHON) ../r20/unified/test_dldi_pic.py "$(ELF)" $(if $(STANDARD_BUILD),0x123,0x23) $(if $(filter 1,$(RETAIL_PREVIEW) $(RETAIL_SAVE)),--private)
	PYTHONDONTWRITEBYTECODE=1 $(PYTHON) ../r20/unified/test_dldi_stack.py "$(ELF)" "$(FORMAT_LIB)"
	PYTHONDONTWRITEBYTECODE=1 $(PYTHON) ../r20/unified/test_format_roundtrip.py "$(ELF)" "$(FORMAT_LIB)"
	PYTHONDONTWRITEBYTECODE=1 $(PYTHON) ../r20/unified/test_bus_wait.py "$(ELF)" "$(FORMAT_LIB)" $(if $(STANDARD_BUILD),--direct-aligned-write --check-fifo-ecc)
ifeq ($(TRACE),1)
	PYTHONDONTWRITEBYTECODE=1 $(PYTHON) ../r20/unified/test_bench_trace.py "$(ELF)" "$(FORMAT_LIB)"
endif
else
test:
	@echo "Host tests require the full DLDI REA Decomp checkout." >&2
	@exit 2
endif
