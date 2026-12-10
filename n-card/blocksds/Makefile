# Plain make builds the patchable DLDI. No other repository folder is used.
.DEFAULT_GOAL := all
.DELETE_ON_ERROR:

# Override these paths if BlocksDS or Wonderful are installed elsewhere.
export BLOCKSDS ?= /opt/blocksds/core
WONDERFUL_TOOLCHAIN ?= /opt/wonderful
ARM_NONE_EABI_PATH ?= $(WONDERFUL_TOOLCHAIN)/toolchain/gcc-arm-none-eabi/bin

PREFIX  := $(patsubst %/,%,$(ARM_NONE_EABI_PATH))/arm-none-eabi-
CC      := $(PREFIX)gcc
OBJCOPY := $(PREFIX)objcopy
SPECS   := $(BLOCKSDS)/sys/crts/dldi_arm7.specs

BUILD := build

# The ELF and map are useful when debugging. Only the .dldi gets patched into an app.
ELF  := $(BUILD)/nrio.elf
DLDI := $(BUILD)/nrio.dldi
SOURCE_DIRS := dldi card nand ftl
SOURCES := $(foreach dir,$(SOURCE_DIRS),$(wildcard source/$(dir)/*.c))
# The DLDI header must be the first input to .crt0.
OBJECTS := $(addprefix $(BUILD)/,dldi/header.o) \
           $(SOURCES:source/%.c=$(BUILD)/%.o)

# Same ARM7TDMI target and specs as the SDK's DLDI template. The driver is
# freestanding. Linking libgcc allows compiler helpers if a future build
# emits them, without pulling in the SDK runtime.
ARCH := -mcpu=arm7tdmi -mthumb -mthumb-interwork
INCLUDES := -isystem "$(BLOCKSDS)/libs/libnds/include"
OPT := -Os -ffreestanding -ffunction-sections -fdata-sections
# Use the SDK layout plus local size checks. Interworking veneers must still
# work after the loader copies the driver to a different address.
LINK := -nostdlib -T layout-checks.ld -Wl,--pic-veneer,--emit-relocs,-Map,$(BUILD)/nrio.map

# LTO saves space in the FTL.
$(BUILD)/ftl/%.o: MODE_FLAGS := -flto

# Use ARM for the command and bulk FIFO loops, Thumb elsewhere.
$(BUILD)/card/bus.o $(BUILD)/card/fifo.o $(BUILD)/card/nand_transfer.o: MODE_FLAGS := -marm

# Use make VERBOSE=1 (or V=1) to print the full compiler commands.
ifeq ($(filter 1,$(V) $(VERBOSE)),)
Q := @
endif

.PHONY: all clean
all: $(DLDI)

$(BUILD)/%.o: source/%.c Makefile $(SPECS)
	@mkdir -p "$(@D)"
	@echo "  CC      $<"
	$(Q)"$(CC)" $(ARCH) -specs="$(SPECS)" $(INCLUDES) $(OPT) -Wall $(CPPFLAGS) $(CFLAGS) $(MODE_FLAGS) -MMD -MP -c "$<" -o "$@"

$(BUILD)/%.o: source/%.S Makefile $(SPECS)
	@mkdir -p "$(@D)"
	@echo "  AS      $<"
	$(Q)"$(CC)" $(ARCH) -specs="$(SPECS)" $(INCLUDES) $(CPPFLAGS) $(ASFLAGS) -MMD -MP -c "$<" -o "$@"

$(ELF): $(OBJECTS) Makefile layout-checks.ld $(BLOCKSDS)/sys/crts/dldi.ld
	@echo "  LD      $@"
	$(Q)"$(CC)" $(ARCH) -specs="$(SPECS)" $(LINK) $(LDFLAGS) -Os -flto -o "$@" $(OBJECTS) -lgcc

# Export the loadable image. The zero-filled BSS is reserved at runtime, not stored.
$(DLDI): $(ELF)
	@echo "  OBJCOPY $@"
	$(Q)"$(OBJCOPY)" -O binary "$<" "$@"

clean:
	$(RM) -r "$(BUILD)"

# Rebuild objects when a header they include changes.
-include $(OBJECTS:.o=.d)
