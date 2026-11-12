#include "app.h"

/* Hardware UART1 transmit (mode 0), blocking. */
void hw_tx(u8 v)
{
    SBUF = v;
    while (!TI)
        ;
    TI = 0;
}

/* One Timer0 shot; reload value in TH0:TL0.  Timer0 is 16-bit mode 1. */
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

/* n Timer0 periods using the reload value captured in g08/g09. */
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
 * Software UART receive.  Bit0 of a mask selects CARD_IO (P3.2),
 * bit1 selects HOST_IO (P3.3).  out_mask drives the opposite line.
 */
u8 serial_rx(u8 out_mask, u8 in_mask)
{
    u8 v = 0;
    u8 i;

    while (hal_line_read(in_mask))
        ;                       /* wait for start bit (low) */
    delay_t0(0xFFD8);
    if (out_mask)
        hal_line_write(out_mask, 0);
    delay_t0(0xFE8F);

    for (i = 0; i < 8; i++) {
        v >>= 1;
        if (hal_line_read(in_mask)) {
            v |= 0x80;
            if (out_mask)
                hal_line_write(out_mask, 1);
        } else {
            if (out_mask)
                hal_line_write(out_mask, 0);
        }
        delay_t0(0xFE92);
    }

    if (hal_line_read(in_mask)) {
        if (out_mask)
            hal_line_write(out_mask, 1);
    } else {
        if (out_mask)
            hal_line_write(out_mask, 0);
    }
    delay_t0(0xFE8F);
    if (out_mask)
        hal_line_write(out_mask, 1);
    delay_t0(0xFE8F);

    if (f21_7) {                /* mirror received byte to UART */
        hw_tx(g13 ^ v);
        g13++;
    }
    return v;
}

/* Software UART transmit, LSB first, with a 9th (parity) bit. */
void serial_tx(u8 mask, u8 val)
{
    u8 i;
    u8 p;

    if (f20_7) {                /* configured for hardware UART */
        hw_tx(val);
        return;
    }

    hal_line_write(mask, 1);    /* idle high */
    p = val;
    p ^= p >> 4;
    p ^= p >> 2;
    p ^= p >> 1;
    f22_5 = p & 1;              /* parity bit */
    delay_cycles(1);
    hal_line_write(mask, 0);    /* start bit */
    delay_t0(0xFE8F);

    for (i = 0; i < 8; i++) {
        if (val & 1)
            hal_line_write(mask, 1);
        else
            hal_line_write(mask, 0);
        val >>= 1;
        delay_t0(0xFE91);
    }

    if (f22_5)
        hal_line_write(mask, 1);
    else
        hal_line_write(mask, 0);
    delay_t0(0xFE8F);
    hal_line_write(mask, 1);
    delay_t0(0xFE8F);
}

/* Send a two-byte status response; a is sent after b. */
void send_pair(u8 a, u8 b)
{
    serial_tx(2, b);
    serial_tx(2, a);
}

/* Send AA 55 code 55 AA on the hardware UART, then lock up. */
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
