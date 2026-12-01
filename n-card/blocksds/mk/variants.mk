# Diagnostic and private Pico builds are separate from the public DLDI.
TRACE ?= 0
RETAIL_PREVIEW ?= 0
RETAIL_SAVE ?= 0

variants := $(if $(filter 1,$(TRACE)),trace) \
            $(if $(filter 1,$(RETAIL_PREVIEW)),retail-preview) \
            $(if $(filter 1,$(RETAIL_SAVE)),retail-save)
ifneq ($(word 2,$(variants)),)
$(error TRACE, RETAIL_PREVIEW and RETAIL_SAVE are separate builds)
endif

BUILD := build$(if $(strip $(variants)),-$(strip $(variants)))
ifeq ($(strip $(variants)),)
STANDARD_BUILD := 1
VARIANT_CPPFLAGS := -DNRIO_FAST_IO
# The bulk FIFO and command routines use ARM, while the FTL stays Thumb.
# Keep ARMv4T interworking veneers position independent.
VARIANT_LDFLAGS := -Wl,--pic-veneer
$(BUILD)/card/fifo.o $(BUILD)/card/bus.o: MODE_FLAGS := -marm
else
EXCLUDED_SOURCES := source/card/fifo.c
ifeq ($(TRACE),1)
VARIANT_CPPFLAGS := -DNRIO_BENCH_TRACE
endif
ifeq ($(RETAIL_PREVIEW),1)
VARIANT_CPPFLAGS := -DNRIO_RETAIL_PREVIEW
endif
ifeq ($(RETAIL_SAVE),1)
VARIANT_CPPFLAGS := -DNRIO_RETAIL_PREVIEW -DNRIO_RETAIL_SAVE
VARIANT_LDFLAGS := -Wl,--defsym,__nrio_resident_save=1
endif
endif
