#include "app.h"

/*
 * Hardware set-up that the application image itself does not contain.
 *
 * The 0x1500-byte image starts at 0x0200; the C8051F300 vector table and the
 * initialisation code that configures TMOD/CKCON/SCON0/XBR0 live in flash
 * below 0x0200 (and the routine at 0x1A00), which are not part of the dump.
 *
 * The settings below are the minimum required by the recovered code:
 *  - Timer0 must be a 16-bit timer (the delay routines write TH0 and TL0 and
 *    poll TF0).
 *  - The UART is only used when the received frame requests it; mode 0 (the
 *    reset default) is a conservative choice.
 *
 * If you have the original bootloader, merge its register initialisation here
 * or delete board_init() and let the bootloader do it.
 */
void board_init(void)
{
    TMOD = 0x01;                /* Timer0: 16-bit, no gate */
    CKCON = 0x00;               /* Timer0 uses 12 clocks */
    SCON0 = 0x00;               /* UART0 mode 0 */
    P0MDOUT = 0x00;             /* open-drain outputs (reset value) */
}
