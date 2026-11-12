# Build the reconstructed firmware with SDCC (sanity build; the original
# toolchain was Keil C51, see keil/FOMACracker.uvproj).

SDCC    ?= sdcc
BUILD   ?= build
SDCCLIB ?= /usr/share/sdcc/lib/small
MCS51LIB ?= $(SDCCLIB)/mcs51.lib

CFLAGS  = -mmcs51 --model-small --iram-size 256 -Iinc -Isrc -Isdcc
SRCS    = src/main.c src/protocol.c src/serial.c src/flashcfg.c \
          src/board.c src/tables.c src/globals.c
OBJS    = $(patsubst src/%.c,$(BUILD)/%.rel,$(SRCS))
DEPS    = src/app.h sdcc/C8051F300_sdcc.h

all: $(BUILD)/firmware.ihx

$(BUILD)/%.rel: src/%.c $(DEPS)
	mkdir -p $(BUILD)
	$(SDCC) $(CFLAGS) -c $< -o $@

$(BUILD)/firmware.ihx: $(OBJS)
	$(SDCC) -mmcs51 --model-small --iram-size 256 $(OBJS) -o $@

# Application image based at 0x0200 (original bootloader layout).
# Code is kept below the 0x1800 configuration page; the constant tables are
# placed at 0x1A00.  Requires sdas8051/sdld from the SDCC package.
app0200: $(BUILD)/app0200.hex

$(BUILD)/app0200.ihx: $(OBJS) sdcc/app_startup.asm
	mkdir -p $(BUILD)/crtfree
	sdas8051 -plosgff sdcc/app_startup.asm
	cd $(BUILD)/crtfree && rm -f *.rel && sdar -x $(MCS51LIB) >/dev/null 2>&1 && rm -f crt*.rel *startup*.rel && sdar -rc ../minmcs51.lib *.rel >/dev/null 2>&1
	sdld -n -i $@ -b CSEG=0x0214 -b HOME=0x1D00 -b GSFINAL=0x1D50 -k $(BUILD) -k $(SDCCLIB) -l minmcs51 $(OBJS) sdcc/app_startup.rel

$(BUILD)/app0200.hex: $(BUILD)/app0200.ihx
	cp $< $@
	python3 ../tools/ihx2bin.py $< $(BUILD)/app0200 --size 8192

clean:
	rm -rf $(BUILD)

.PHONY: all clean app0200
