# SKS (SuperKeitaiSim) profiles for STC8G1K08A.
SDCC    ?= sdcc
BUILD   ?= build
F_CPU_HZ ?= 24000000
CFLAGS  = -mmcs51 --model-small --iram-size 256 --xram-size 1024 -DSKS_F_CPU_HZ=$(F_CPU_HZ)UL -I. -I../inc
TARGETS = au ntt_sb softbank_type1 softbank_type2 softbank_type3 ntt_type1
TEST_TARGETS = timing_test timing_tx

all: $(addprefix $(BUILD)/,$(addsuffix .ihx,$(TARGETS))) \
     $(addprefix $(BUILD)/,$(addsuffix .ihx,$(TEST_TARGETS)))

$(BUILD)/%.ihx: firmware_targets/%.c
	mkdir -p $(BUILD)
	$(SDCC) $(CFLAGS) $< -o $@

clean:
	rm -rf $(BUILD)

.PHONY: all clean
