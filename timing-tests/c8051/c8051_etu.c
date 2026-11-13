/* C8051F300 ETU test: P0.0 toggles once per ETU.
 * Feed 3.57 MHz to P0.2 (T0) or rely on the bench fallback.
 * P0.0 is used so the C2D debug pin (P0.7) stays free for programming. */
#include "c8051_timing.h"

sbit TEST_PIN = P0^0;

void main(void)
{
    measure_etu();
    P0MDOUT |= 0x01;
    for (;;) {
        TF2H = 0; TR2 = 1;
        TEST_PIN = 1;
        while (!TF2H) ; TF2H = 0;
        TEST_PIN = 0;
        while (!TF2H) ; TF2H = 0;
        TR2 = 0;
    }
}
