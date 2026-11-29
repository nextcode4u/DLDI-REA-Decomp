.DEFAULT_GOAL := all
.DELETE_ON_ERROR:

# SDK paths can be overridden on the command line or in the environment.
BLOCKSDS           ?= /opt/blocksds/core
WONDERFUL_TOOLCHAIN ?= /opt/wonderful
ARM_NONE_EABI_PATH ?= $(WONDERFUL_TOOLCHAIN)/toolchain/gcc-arm-none-eabi/bin

TOOL_PREFIX := $(patsubst %/,%,$(ARM_NONE_EABI_PATH))/arm-none-eabi-
CC      := $(TOOL_PREFIX)gcc
OBJCOPY := $(TOOL_PREFIX)objcopy
LIBNDS  := $(BLOCKSDS)/libs/libnds/include

# Keep instrumentation in its own artifact, and out of normal homebrew builds.
TRACE ?= 0
ifeq ($(TRACE),1)
BUILD := build-trace
TRACE_CPPFLAGS := -DNRIO_BENCH_TRACE
else
BUILD := build
endif
ELF   := $(BUILD)/nrio.elf
DLDI  := $(BUILD)/nrio.dldi

SOURCE_DIRS := $(addprefix source/,dldi card nand ftl system)
C_SOURCES   := $(foreach dir,$(SOURCE_DIRS),$(wildcard $(dir)/*.c))
ASM_SOURCES := source/dldi/header.S source/system/data.S
OBJECTS     := $(C_SOURCES:source/%.c=$(BUILD)/%.o) \
               $(ASM_SOURCES:source/%.S=$(BUILD)/%.o)

# Thumb code targeting ARM7TDMI also runs on the ARM9.
ARCH_FLAGS := -mcpu=arm7tdmi -mthumb -mthumb-interwork
DRIVER_CPPFLAGS := -DARM9 -isystem "$(LIBNDS)"
DRIVER_CFLAGS   := $(ARCH_FLAGS) -std=gnu99 -Os -Wall -ffreestanding -fPIC \
                   -ffunction-sections -fdata-sections
DRIVER_LDFLAGS  := $(ARCH_FLAGS) -nostdlib -Wl,-T,dldi.ld,--gc-sections,--emit-relocs,-Map,$(BUILD)/nrio.map \
                   -Os -flto

# LTO keeps the FTL small enough for the 16 KiB slot. Compile the bus
# separately so its entry points stay available to the register-level tests.
$(BUILD)/ftl/%.o: FTL_FLAGS := -flto

# Use make V=1 to see the full compiler and linker commands.
ifeq ($(V),1)
Q :=
else
Q := @
endif

.PHONY: all clean check-sdk test
all: $(DLDI)

check-sdk:
	@test -x "$(CC)" && test -x "$(OBJCOPY)" || { \
		echo "ARM tools not found. Set WONDERFUL_TOOLCHAIN or ARM_NONE_EABI_PATH." >&2; exit 1; }
	@test -f "$(LIBNDS)/nds/card.h" || { \
		echo "BlocksDS libnds headers not found. Set BLOCKSDS to the SDK core directory." >&2; exit 1; }

$(BUILD)/%.o: source/%.c Makefile | check-sdk
	@mkdir -p "$(@D)"
	@echo "  CC      $<"
	$(Q)"$(CC)" $(DRIVER_CPPFLAGS) $(TRACE_CPPFLAGS) $(CPPFLAGS) $(DRIVER_CFLAGS) $(CFLAGS) $(FTL_FLAGS) -MMD -MP -c "$<" -o "$@"

$(BUILD)/%.o: source/%.S Makefile | check-sdk
	@mkdir -p "$(@D)"
	@echo "  AS      $<"
	$(Q)"$(CC)" $(ARCH_FLAGS) $(ASFLAGS) -c "$<" -o "$@"

$(ELF): $(OBJECTS) Makefile dldi.ld
	@echo "  LD      $@"
	$(Q)"$(CC)" $(DRIVER_LDFLAGS) $(LDFLAGS) -o "$@" $(OBJECTS) -lgcc

$(DLDI): $(ELF)
	@echo "  OBJCOPY $@"
	$(Q)"$(OBJCOPY)" -O binary "$<" "$@"

clean:
	$(RM) -r "$(BUILD)"

# Host tests use fixtures from the full checkout. The standalone build
# above has no dependency on them.
ifneq ($(wildcard ../r20/unified/test_bus_wait.py),)
HOST_CC ?= cc
PYTHON  ?= python3

FORMAT_LIB := $(BUILD)/format-host.so
FORMAT_SRC := ../research/udisk/format-native.c ../research/udisk/runtime.c ../research/udisk/payload.c ../recovery/nrioTool/sector-zero.c
FORMAT_HDR := ../r20/source/card/nand_ecc.h $(wildcard ../research/udisk/*.h) ../recovery/nrioTool/sector-zero.h

$(FORMAT_LIB): $(FORMAT_SRC) $(FORMAT_HDR) Makefile
	@mkdir -p "$(@D)"
	@echo "  HOSTCC  $@"
	$(Q)$(HOST_CC) -I../r20/source/card -std=c11 -O2 -shared -fPIC -Wall -Wextra -Werror $(FORMAT_SRC) -o "$@"

test: $(DLDI) $(FORMAT_LIB)
	$(PYTHON) ../r20/unified/test_dldi_pic.py "$(ELF)"
	PYTHONDONTWRITEBYTECODE=1 $(PYTHON) ../r20/unified/test_dldi_stack.py "$(ELF)" "$(FORMAT_LIB)"
	PYTHONDONTWRITEBYTECODE=1 $(PYTHON) ../r20/unified/test_format_roundtrip.py "$(ELF)" "$(FORMAT_LIB)"
	PYTHONDONTWRITEBYTECODE=1 $(PYTHON) ../r20/unified/test_bus_wait.py "$(ELF)" "$(FORMAT_LIB)"
ifeq ($(TRACE),1)
	PYTHONDONTWRITEBYTECODE=1 $(PYTHON) ../r20/unified/test_bench_trace.py "$(ELF)" "$(FORMAT_LIB)"
endif
else
test:
	@echo "Host tests require the full DLDI REA Decomp checkout." >&2
	@exit 2
endif

-include $(OBJECTS:.o=.d)
