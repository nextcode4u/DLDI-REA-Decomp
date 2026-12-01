.DEFAULT_GOAL := all
.DELETE_ON_ERROR:

export BLOCKSDS ?= /opt/blocksds/core
WONDERFUL_TOOLCHAIN ?= /opt/wonderful
ARM_NONE_EABI_PATH ?= $(WONDERFUL_TOOLCHAIN)/toolchain/gcc-arm-none-eabi/bin

PREFIX  := $(patsubst %/,%,$(ARM_NONE_EABI_PATH))/arm-none-eabi-
CC      := $(PREFIX)gcc
OBJCOPY := $(PREFIX)objcopy
SPECS   := $(BLOCKSDS)/sys/crts/dldi_arm7.specs

include mk/variants.mk

ELF  := $(BUILD)/nrio.elf
DLDI := $(BUILD)/nrio.dldi
SOURCE_DIRS := dldi card nand ftl system
SOURCES := $(filter-out $(EXCLUDED_SOURCES),$(foreach dir,$(SOURCE_DIRS),$(wildcard source/$(dir)/*.c)))
# The DLDI header must be the first input to .crt0.
OBJECTS := $(addprefix $(BUILD)/,dldi/header.o system/divide.o) \
           $(SOURCES:source/%.c=$(BUILD)/%.o)
BUILD_FILES := Makefile mk/variants.mk

# Same ARM7TDMI target and specs as the SDK's DLDI template. The driver is
# freestanding and uses libgcc arithmetic helpers, not an SDK runtime.
ARCH := -mcpu=arm7tdmi -mthumb -mthumb-interwork
INCLUDES := -isystem "$(BLOCKSDS)/libs/libnds/include"
OPT := -Os -ffreestanding -ffunction-sections -fdata-sections
LINK := -nostdlib -T layout-checks.ld -Wl,--emit-relocs,-Map,$(BUILD)/nrio.map

# LTO saves space in the FTL. Keep low-level I/O callable by host tests.
$(BUILD)/ftl/%.o: MODE_FLAGS := -flto

ifeq ($(filter 1,$(V) $(VERBOSE)),)
Q := @
endif

.PHONY: all clean test
all: $(DLDI)

$(BUILD)/%.o: source/%.c $(BUILD_FILES) $(SPECS)
	@mkdir -p "$(@D)"
	@echo "  CC      $<"
	$(Q)"$(CC)" $(ARCH) -specs="$(SPECS)" $(INCLUDES) $(OPT) -Wall $(VARIANT_CPPFLAGS) $(CPPFLAGS) $(CFLAGS) $(MODE_FLAGS) -MMD -MP -c "$<" -o "$@"

$(BUILD)/%.o: source/%.S $(BUILD_FILES) $(SPECS)
	@mkdir -p "$(@D)"
	@echo "  AS      $<"
	$(Q)"$(CC)" $(ARCH) -specs="$(SPECS)" $(INCLUDES) $(VARIANT_CPPFLAGS) $(CPPFLAGS) $(ASFLAGS) -MMD -MP -c "$<" -o "$@"

$(ELF): $(OBJECTS) $(BUILD_FILES) layout-checks.ld $(BLOCKSDS)/sys/crts/dldi.ld
	@echo "  LD      $@"
	$(Q)"$(CC)" $(ARCH) -specs="$(SPECS)" $(LINK) $(VARIANT_LDFLAGS) $(LDFLAGS) -Os -flto -o "$@" $(OBJECTS) -lgcc

$(DLDI): $(ELF)
	@echo "  OBJCOPY $@"
	$(Q)"$(OBJCOPY)" -O binary "$<" "$@"

clean:
	$(RM) -r "$(BUILD)"

include mk/tests.mk
-include $(OBJECTS:.o=.d)
