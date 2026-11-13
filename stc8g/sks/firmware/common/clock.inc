/*
 * STC8G1K08A clock/port/ETU initialisation.
 *
 * The phone supplies the SIM clock; Timer0 counts 256 clocks on P5.4 (T0)
 * while Timer1 measures the elapsed CPU ticks.  The SKS formula then derives
 * one ETU in CPU ticks.  Both timers run at F_CPU (1T).
 */
void Measure_Clock_And_Init(void)
{
    unsigned int timer1_val, timeout;
    unsigned long calc_temp;

    P_SW2 |= 0x80;                  /* EAXFR for extended SFRs */

    /* P3.2/P3.3 quasi-bidirectional; P3.0/P3.1 untouched for Monitor/ISP.
     * P5.4 phone clock input (T0), P5.5 card I/O; CARD_RST is tied to RST_Phone. */
    P3M0 = 0x00; P3M1 = 0x00;      /* P3.0/P3.1 left to Monitor-51/ISP */
    P5M0 = 0x00; P5M1 = 0x00;
    IO_Phone = 1;

    /* T0 = 16-bit counter on P5.4, T1 = 16-bit timer, both at F_CPU. */
    AUXR = 0xC0;                    /* T0x12 = T1x12 = 1 */
    TMOD = 0x15;
    TH0 = 0; TL0 = 0; TH1 = 0; TL1 = 0;
    TF0 = 0; TF1 = 0;
    TR1 = 1; TR0 = 1;
    timeout = 0;
    while (TH0 == 0) {              /* 256 external SIM clocks */
        if (++timeout == 0) break;  /* no clock / card absent */
    }
    TR1 = 0; TR0 = 0;

    timer1_val = ((unsigned int)TH1 << 8) | TL1;
    calc_temp = (unsigned long)timer1_val * 93;
    ETU_TICKS = (unsigned int)(calc_temp / 64);
    if (ETU_TICKS < 64 || ETU_TICKS > 60000)
        ETU_TICKS = SKS_FALLBACK_ETU_TICKS;
    HALF_ETU_TICKS = ETU_TICKS / 2;

    /* Timer0: 16-bit auto-reload for the ETU; Timer1: 16-bit for delays. */
    TMOD = (TMOD & 0xF0) | 0x00;
    TR0 = 0; TF0 = 0;
    TR1 = 0; TF1 = 0;
    EA = 0;
}
