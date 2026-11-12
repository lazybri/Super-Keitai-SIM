#include "app.h"

/* Hardware UART transmit, blocking.  (0x16D6) */
void hw_tx(u8 v)
{
    SBUF0 = v;
    while (!TI0)
        ;
    TI0 = 0;
}

/* One Timer0 shot; reload value in TH0:TL0.  (0x16C8) */
void delay_t0(u16 reload)
{
    TH0 = (u8)(reload >> 8);
    TL0 = (u8)reload;
    TR0 = 1;
    while (!TF0)
        ;
    TR0 = 0;
    TF0 = 0;
}

/* n Timer0 periods using the reload value captured in g08/g09.  (0x1657) */
void delay_cycles(u8 n)
{
    u16 i;

    for (i = 0; i < (u16)n; i++) {
        TH0 = g08;
        TL0 = g09;
        TR0 = 1;
        while (!TF0)
            ;
        TR0 = 0;
        TF0 = 0;
    }
}

/*
 * Software UART receive.  in_mask selects the input pin(s) on P0; out_mask,
 * when non-zero, drives the opposite line as a clock/echo.  (0x1326)
 */
u8 serial_rx(u8 out_mask, u8 in_mask)
{
    u8 v = 0;
    u8 i;

    while (P0 & in_mask)
        ;                       /* wait for start bit (low) */
    delay_t0(0xFFD8);
    if (out_mask)
        P0 &= ~out_mask;
    delay_t0(0xFE8F);

    for (i = 0; i < 8; i++) {
        v >>= 1;
        if (P0 & in_mask) {
            v |= 0x80;
            if (out_mask)
                P0 |= out_mask;
        } else {
            if (out_mask)
                P0 &= ~out_mask;
        }
        delay_t0(0xFE92);
    }

    if (P0 & in_mask) {
        if (out_mask)
            P0 |= out_mask;
    } else {
        if (out_mask)
            P0 &= ~out_mask;
    }
    delay_t0(0xFE8F);
    if (out_mask)
        P0 |= out_mask;
    delay_t0(0xFE8F);

    if (f21_7) {                /* mirror received byte to UART */
        hw_tx(g13 ^ v);
        g13++;
    }
    return v;
}

/*
 * Software UART transmit, LSB first, with a 9th (parity) bit.
 * mask selects the P0 pin(s).  (0x14ED)
 */
void serial_tx(u8 mask, u8 val)
{
    u8 i;
    u8 p;

    if (f20_7) {                /* configured for hardware UART */
        hw_tx(val);
        return;
    }

    P0 |= mask;                 /* idle high */
    p = val;
    p ^= p >> 4;
    p ^= p >> 2;
    p ^= p >> 1;
    f22_5 = p & 1;              /* parity bit */
    delay_cycles(1);
    P0 &= ~mask;                /* start bit */
    delay_t0(0xFE8F);

    for (i = 0; i < 8; i++) {
        if (val & 1)
            P0 |= mask;
        else
            P0 &= ~mask;
        val >>= 1;
        delay_t0(0xFE91);
    }

    if (f22_5)
        P0 |= mask;
    else
        P0 &= ~mask;
    delay_t0(0xFE8F);
    P0 |= mask;
    delay_t0(0xFE8F);
}

/* Send a two-byte status response; a is sent after b.  (0x16B9) */
void send_pair(u8 a, u8 b)
{
    serial_tx(2, b);
    serial_tx(2, a);
}

/* Send AA 55 code 55 AA on the hardware UART, then lock up.  (0x169B) */
void fatal(u8 err)
{
    hw_tx(0xAA);
    hw_tx(0x55);
    hw_tx(err);
    hw_tx(0x55);
    hw_tx(0xAA);
    for (;;)
        ;
}
