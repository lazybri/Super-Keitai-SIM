/* C8051F300 bit-width test: send 0x55 on P0.0 (phone I/O) with Timer2 ETU. */
#include "c8051_timing.h"

sbit TX_PIN = P0^0;

static void send_byte(unsigned char value)
{
    unsigned char i, parity = 0;
    unsigned int reload = (unsigned int)(65536u - ETU_TICKS);

    P0MDOUT |= 0x01;
    TMR2L = reload & 0xFF;
    TMR2H = reload >> 8;
    TF2H = 0; TR2 = 1;
    TX_PIN = 0;                    /* start bit */
    while (!TF2H) ; TF2H = 0;

    for (i = 0; i < 8; i++) {
        if (value & (1 << i)) { TX_PIN = 1; parity++; }
        else TX_PIN = 0;
        while (!TF2H) ; TF2H = 0;
    }
    if (parity % 2 == 0) TX_PIN = 0;
    else TX_PIN = 1;
    while (!TF2H) ; TF2H = 0;

    TX_PIN = 1;                    /* stop bit */
    while (!TF2H) ; TF2H = 0;
    while (!TF2H) ; TF2H = 0;
    TR2 = 0;
}

void main(void)
{
    measure_etu();
    P0MDOUT |= 0x01;
    for (;;)
        send_byte(0x55);
}
