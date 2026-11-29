.DEFAULT_GOAL := all
.DELETE_ON_ERROR:

BLOCKSDS ?= /opt/blocksds/core
WONDERFUL_TOOLCHAIN ?= /opt/wonderful
ARM_NONE_EABI_PATH ?= $(WONDERFUL_TOOLCHAIN)/toolchain/gcc-arm-none-eabi/bin/
CC := $(ARM_NONE_EABI_PATH)arm-none-eabi-gcc
OBJCOPY := $(ARM_NONE_EABI_PATH)arm-none-eabi-objcopy
SRC := source
BUILD := build
HOST_CC ?= cc
PYTHON ?= python3

ARCH := -mcpu=arm7tdmi -mthumb -mthumb-interwork
CPPFLAGS += -DARM9
CPPFLAGS += -isystem "$(BLOCKSDS)/libs/libnds/include"
CFLAGS += $(ARCH) -std=gnu99 -Os -Wall -ffreestanding -fPIC -ffunction-sections -fdata-sections
ASFLAGS += $(ARCH)
LDFLAGS += $(ARCH) -nostdlib -Wl,-T,dldi.ld,--gc-sections,-Map,$(BUILD)/nrio.map -Os -flto

DIRS := $(addprefix $(SRC)/,dldi card nand ftl system)
C_SOURCES := $(foreach dir,$(DIRS),$(wildcard $(dir)/*.c))
ASM_SOURCES := $(SRC)/dldi/header.S $(SRC)/system/data.S
OBJECTS := $(patsubst $(SRC)/%.c,$(BUILD)/%.o,$(C_SOURCES)) \
           $(patsubst $(SRC)/%.S,$(BUILD)/%.o,$(ASM_SOURCES))

.PHONY: all test clean
all: $(BUILD)/nrio.dldi

# Optimize the mapping and cache code together. Keep the NAND bus routines
# separate so the register-level tests can exercise those exact entry points.
$(BUILD)/ftl/%.o: CFLAGS += -flto

$(BUILD)/%.o: $(SRC)/%.c Makefile
	@mkdir -p "$(@D)"
	"$(CC)" $(CPPFLAGS) $(CFLAGS) -MMD -MP -c "$<" -o "$@"

$(BUILD)/%.o: $(SRC)/%.S Makefile
	@mkdir -p "$(@D)"
	"$(CC)" $(ASFLAGS) -c "$<" -o "$@"

$(BUILD)/nrio.elf: $(OBJECTS) Makefile dldi.ld
	"$(CC)" $(LDFLAGS) -o "$@" $(OBJECTS) -lgcc

$(BUILD)/nrio.dldi: $(BUILD)/nrio.elf
	"$(OBJCOPY)" -O binary "$<" "$@"

HOST_FORMAT := ../udisk/format-native.c ../udisk/runtime.c ../udisk/payload.c ../nrioTool/sector-zero.c
$(BUILD)/format-host.so: $(HOST_FORMAT) ../udisk/runtime.h ../udisk/format-native.h ../nrioTool/sector-zero.h Makefile
	@mkdir -p "$(@D)"
	$(HOST_CC) -std=c11 -O2 -shared -fPIC -Wall -Wextra -Werror $(HOST_FORMAT) -o "$@"

ifneq ($(wildcard ../unified/test_bus_wait.py),)
test: $(BUILD)/nrio.dldi $(BUILD)/format-host.so
	PYTHONDONTWRITEBYTECODE=1 $(PYTHON) ../unified/test_format_roundtrip.py $(BUILD)/nrio.elf $(BUILD)/format-host.so
	PYTHONDONTWRITEBYTECODE=1 $(PYTHON) ../unified/test_bus_wait.py $(BUILD)/nrio.elf $(BUILD)/format-host.so

else
test:
	@echo "Host tests require the full DLDI REA Decomp checkout." >&2
	@exit 2
endif

clean:
	$(RM) -r "$(BUILD)"

-include $(OBJECTS:.o=.d)
