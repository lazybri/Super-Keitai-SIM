# Build the SKS (SuperKeitaiSim) profiles for STC8G1K08A.
F_CPU_HZ ?= 24000000

all:
	$(MAKE) -C sks F_CPU_HZ=$(F_CPU_HZ)

clean:
	$(MAKE) -C sks clean

.PHONY: all clean
