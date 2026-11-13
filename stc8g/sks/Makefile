# SKS (SuperKeitaiSim) profiles for STC8G1K08A.
SDCC    ?= sdcc
BUILD   ?= build
CFLAGS  = -mmcs51 --model-small --iram-size 256 --xram-size 1024 -I. -I../inc
TARGETS = au softbank_type1 softbank_type2 softbank_type3 ntt_type1

all: $(addprefix $(BUILD)/,$(addsuffix .ihx,$(TARGETS)))

$(BUILD)/%.ihx: firmware_targets/%.c
	mkdir -p $(BUILD)
	$(SDCC) $(CFLAGS) $< -o $@

clean:
	rm -rf $(BUILD)

.PHONY: all clean
