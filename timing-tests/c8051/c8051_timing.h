#ifndef C8051_TIMING_H
#define C8051_TIMING_H

#include "C8051F300.H"

/* Same timing model as the SKS C8051 firmware:
 *   T0 counts 256 phone SIM clocks; T1 (1T) measures the interval;
 *   ETU_TICKS = timer1_val * 93 / 64; Timer2 (1T) generates the ETU.
 * A timeout/fallback is added only for bench testing without a phone clock. */
#define C8051_ETU_FALLBACK 2551u   /* 24.5 MHz / 3.57 MHz, 372 clocks/ETU */

unsigned int ETU_TICKS;
unsigned int HALF_ETU_TICKS;

static void measure_etu(void)
{
    unsigned int timer1_val, timeout;
    unsigned long calc_temp;

    PCA0MD &= ~0x40;               /* disable watchdog */
    OSCICN = 0x07;                 /* internal oscillator */
    P0MDOUT = 0x01;                /* P0.0 push-pull (test output) */
    XBR0 = 0x03;
    XBR2 = 0x42;
    P0 = 0xFF;

    TMOD = 0x15;                   /* T1 timer mode 1, T0 counter mode 1 */
    CKCON |= 0x10;                 /* Timer1 = SYSCLK */
    TMR2CN = 0x00;                 /* 16-bit auto-reload */
    CKCON |= 0x60;                 /* Timer2 = SYSCLK (T2MH/T2ML) */

    TH0 = 0; TL0 = 0; TH1 = 0; TL1 = 0;
    TF0 = 0; TF1 = 0;
    TR1 = 1; TR0 = 1;
    timeout = 0;
    while (TH0 == 0) {             /* 256 external SIM clocks */
        if (++timeout == 0) break; /* no clock / card absent */
    }
    TR1 = 0; TR0 = 0;

    timer1_val = ((unsigned int)TH1 << 8) | TL1;
    calc_temp = (unsigned long)timer1_val * 93;
    ETU_TICKS = (unsigned int)(calc_temp / 64);
    if (ETU_TICKS < 64 || ETU_TICKS > 60000)
        ETU_TICKS = C8051_ETU_FALLBACK;
    HALF_ETU_TICKS = ETU_TICKS / 2;

    TMR2RLL = (65536 - ETU_TICKS) & 0xFF;
    TMR2RLH = (65536 - ETU_TICKS) >> 8;
    XBR0 = 0x00;
    XBR2 = 0x40;
    EA = 0;
}
#endif
