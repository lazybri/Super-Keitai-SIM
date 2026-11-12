# STC8G1K08A build (SDCC; the Keil project is in keil/).

SDCC    ?= sdcc
BUILD   ?= build

CFLAGS  = -mmcs51 --model-small --iram-size 256 --xram-size 1024 -Iinc -Isrc
SRCS    = src/main.c src/protocol.c src/serial.c src/flashcfg.c \
          src/board.c src/tables.c src/globals.c
OBJS    = $(patsubst src/%.c,$(BUILD)/%.rel,$(SRCS))
DEPS    = src/app.h inc/stc8g_sdcc.h

all: $(BUILD)/stc8g.ihx

$(BUILD)/%.rel: src/%.c $(DEPS)
	mkdir -p $(BUILD)
	$(SDCC) $(CFLAGS) -c $< -o $@

$(BUILD)/stc8g.ihx: $(OBJS)
	$(SDCC) -mmcs51 --model-small --iram-size 256 --xram-size 1024 $(OBJS) -o $@

clean:
	rm -rf $(BUILD)

.PHONY: all clean
