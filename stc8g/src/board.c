#include "app.h"

/*
 * STC8G1K08A board support.
 *
 * Pin map (8-pin package):
 *   P3.2  CARD_IO    SIM card I/O (software UART)
 *   P3.3  HOST_IO    host line  (software UART)
 *   P5.4  CARD_RST   card reset
 *   P5.5  STATUS_LED active low
 *   P3.0/P3.1        UART1 (logging/fatal; also STC ISP download pins)
 */
void board_init(void)
{
    P_SW2 |= 0x80;              /* EAXFR: enable extended SFR access */

    P3M0 = 0x02;                /* P3.1 push-pull (UART TX) */
    P3M1 = 0x00;                /* P3.0/P3.2/P3.3 quasi-bidirectional */
    P5M0 = 0x30;                /* P5.4/P5.5 push-pull */
    P5M1 = 0x00;

    CARD_RST = 0;
    hal_led(0);                 /* power-on indicator (active low) */

    /* STC8G Timer0 mode 0 = 16-bit auto-reload; Timer1 mode 2 =
     * 8-bit auto-reload for the UART1 baud rate. */
    TMOD = 0x20;
    AUXR &= ~0xC0;              /* both timers use 12 clocks */
    TR0 = 0;
    TF0 = 0;

    /* UART1 mode 1, TX only: 24 MHz / (12 * 32 * 7) ~= 8.9 kbaud. */
    SCON = 0x40;
    TH1 = 0xF9;
    TL1 = 0xF9;
    TR1 = 1;
    TI = 0;
    RI = 0;

    IAP_CONTR = 0x80;           /* enable IAP for the wait-state setting */
    IAP_TPS = F_CPU_MHZ;        /* IAP wait time = Fosc in MHz */
    IAP_CONTR = 0x00;

    EA = 0;                     /* no interrupt handlers in this port */
}

/* mask bit0 = CARD_IO, bit1 = HOST_IO */
void hal_line_write(u8 mask, u8 level)
{
    if (mask & 0x01)
        CARD_IO = level ? 1 : 0;
    if (mask & 0x02)
        HOST_IO = level ? 1 : 0;
}

u8 hal_line_read(u8 mask)
{
    u8 v = 0;

    if ((mask & 0x01) && CARD_IO)
        v |= 0x01;
    if ((mask & 0x02) && HOST_IO)
        v |= 0x02;
    return v;
}

void hal_reset(u8 level)
{
    CARD_RST = level ? 1 : 0;
}

void hal_led(u8 on)
{
    STATUS_LED = on ? 0 : 1;    /* active low */
}
