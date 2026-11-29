.DEFAULT_GOAL := all
.SUFFIXES:
.DELETE_ON_ERROR:

R20_DIR := $(patsubst %/,%,$(dir $(lastword $(MAKEFILE_LIST))))
SRC_ROOT := $(R20_DIR)/source
R20_MAKE := $(R20_DIR)/Makefile
R20_RULES := $(R20_DIR)/toolchain.mk
R20_LINKER := $(R20_DIR)/dldi.ld
GOT_FIX := $(R20_DIR)/scripts/fix-got.sed
include $(R20_RULES)

ARCH := -march=armv4t -marm -mthumb-interwork -mtune=arm7tdmi
CPPFLAGS += $(R20_INCLUDES)
CFLAGS += $(ARCH) -std=gnu99 -O2 -Wall -ffreestanding -fomit-frame-pointer -fPIC
ASFLAGS += -mcpu=arm946e-s

SRC_DIRS := $(addprefix $(SRC_ROOT)/,dldi card nand ftl system)
C_SOURCES := $(foreach dir,$(SRC_DIRS),$(wildcard $(dir)/*.c))
ASM_SOURCES := $(foreach dir,$(SRC_DIRS),$(wildcard $(dir)/*.S))
C_RECONSTRUCTION := $(addprefix $(SRC_ROOT)/,card/nand_transfer.c nand/page_ops.c ftl/mapping.c ftl/write.c)

# A plain build uses C. Verification defaults to the reference-matching variant.
C_ONLY ?= $(if $(filter verify,$(MAKECMDGOALS)),0,1)
ifeq ($(USB_MOUNT),1)
CPPFLAGS += -DNRIO_USB_MOUNT
endif
ifeq ($(C_ONLY),1)
ifeq ($(UNIFIED),1)
ifneq ($(EXPERIMENTAL),)
$(error Choose either UNIFIED or EXPERIMENTAL)
endif
BUILD := build/unified
CPPFLAGS += -DNRIO_EXPERIMENTAL -DNRIO_USB_MOUNT -DNRIO_UNIFIED
ASFLAGS += --defsym NRIO_UNIFIED=1
else ifeq ($(EXPERIMENTAL),1)
BUILD := build/experimental
CPPFLAGS += -DNRIO_EXPERIMENTAL -DNRIO_USB_MOUNT
ASFLAGS += --defsym NRIO_EXPERIMENTAL=1
else
BUILD := build
endif
ASM_SOURCES := $(SRC_ROOT)/dldi/header.S $(SRC_ROOT)/system/data.S
$(BUILD)/ftl/block_tables.o: CPPFLAGS += -DNRIO_C_ONLY
# Keep the page dispatcher's separate address loads for each switch case.
$(BUILD)/nand/page_ops.o: CFLAGS += -fno-gcse
else
ifneq ($(filter 1,$(EXPERIMENTAL) $(UNIFIED)),)
$(error EXPERIMENTAL and UNIFIED require C_ONLY=1)
endif
BUILD := build/matching
C_SOURCES := $(filter-out $(C_RECONSTRUCTION),$(C_SOURCES))
endif
C_OBJECTS := $(C_SOURCES:$(SRC_ROOT)/%.c=$(BUILD)/%.o)
ASM_OBJECTS := $(ASM_SOURCES:$(SRC_ROOT)/%.S=$(BUILD)/%.o)
OBJECTS := $(C_OBJECTS) $(ASM_OBJECTS)
START_FILES := $(call tool_path,$(GCC_LIBDIR)/crti.o) $(call tool_path,$(GCC_LIBDIR)/crtbegin.o)
END_FILES := $(call tool_path,$(GCC_LIBDIR)/crtend.o) $(call tool_path,$(GCC_LIBDIR)/crtn.o)

.PHONY: all clean verify
all: $(BUILD)/nrio.dldi

# These routines call only ARM code. GCC can then emit a direct tail branch.
$(BUILD)/ftl/sector_read.o: CFLAGS += -mno-thumb-interwork

# Retain the original block-table search loop entry.
$(BUILD)/ftl/block_tables.o: CFLAGS += -fno-tree-ch

$(C_OBJECTS): $(BUILD)/%.o: $(SRC_ROOT)/%.c $(R20_MAKE) $(R20_RULES) $(GOT_FIX)
	@mkdir -p "$(@D)"
	"$(CC)" $(GCC_SEARCH) $(CPPFLAGS) $(CFLAGS) -MMD -MP -MF "$(@:.o=.d)" \
		-MT "$@" -S "$<" -o "$(@:.o=.gcc.s)"
	sed -E -f "$(GOT_FIX)" "$(@:.o=.gcc.s)" > "$(@:.o=.s)"
	"$(AS)" $(ASFLAGS) "$(@:.o=.s)" -o "$@"

$(ASM_OBJECTS): $(BUILD)/%.o: $(SRC_ROOT)/%.S $(R20_MAKE) $(R20_RULES)
	@mkdir -p "$(@D)"
	"$(AS)" $(ASFLAGS) "$<" -o "$@"

$(BUILD)/nrio.elf: $(OBJECTS) $(R20_LINKER) $(R20_MAKE) $(R20_RULES)
	"$(LD)" -T "$(R20_LINKER)" -Map "$(BUILD)/nrio.map" -o "$@" \
		$(foreach file,$(START_FILES),"$(file)") $(OBJECTS) \
		-L"$(call tool_path,$(GCC_LIBDIR))" -lgcc $(foreach file,$(END_FILES),"$(file)")

$(BUILD)/nrio.dldi: $(BUILD)/nrio.elf
	"$(OBJCOPY)" -O binary "$<" "$@"

REFERENCE ?= $(R20_DIR)/reference/nrio.dldi
verify: $(BUILD)/nrio.dldi
	cmp "$(REFERENCE)" "$<"
	sha256sum "$<"

clean:
	rm -r -f "$(BUILD)"

-include $(C_SOURCES:$(SRC_ROOT)/%.c=$(BUILD)/%.d)
