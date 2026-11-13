/* ETU timing test: P3.1 toggles once per ETU.
 * Scope P3.1 and the phone SIM clock on P5.4. */
#define SKS_TARGET_NAME "timing_test"
#include "firmware/profiles/au/config.h"
#include "firmware/common/board.h"
#include "firmware/common/clock.inc"
#include "firmware/common/io.inc"

#ifdef __SDCC
__sbit __at (0xB1) TEST_PIN;   /* P3.1 */
#else
sbit TEST_PIN = P3^1;
#endif

void main(void)
{
    Measure_Clock_And_Init();
    P3M0 |= 0x02;              /* P3.1 push-pull for the scope */
    P3M1 &= ~0x02;
    for (;;) {
        ETU_START();
        TEST_PIN = 1;
        ETU_WAIT();
        TEST_PIN = 0;
        ETU_WAIT();
    }
}
