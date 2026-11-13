/* Bit timing test: send 0x55 on the phone I/O line (P3.2) repeatedly. */
#define SKS_TARGET_NAME "timing_tx"
#include "firmware/profiles/au/config.h"
#include "firmware/common/board.h"
#include "firmware/common/clock.inc"
#include "firmware/common/io.inc"

void main(void)
{
    Measure_Clock_And_Init();
    buffer[0] = 0x55;
    for (;;) {
        Send_Burst_Phone(1);
        Delay_Ticks(5000);
    }
}
