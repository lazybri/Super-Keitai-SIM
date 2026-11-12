# Build the reconstructed firmware with SDCC (sanity build; the original
# toolchain was Keil C51, see keil/FOMACracker.uvproj).

SDCC    ?= sdcc
BUILD   ?= build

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

clean:
	rm -rf $(BUILD)

.PHONY: all clean
