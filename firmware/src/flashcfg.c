#include "app.h"

/* Copy the 49-byte configuration record from code page 0x1800.  (0x167B) */
void load_cfg(void)
{
    u8 i;

    for (i = 0; i < CFG_SIZE; i++)
        cfg[i] = cfg_byte(i);
}

/*
 * Erase the 512-byte flash page at 0x1800 and write len bytes of cfg[].
 * The original routine accepted a generic source pointer and always erased
 * the same page.  (0x12A8)
 */
void flash_write_cfg(u8 len)
{
    u16 dst = CFG_BASE;
    u8 i;

    EA = 0;
    PSCTL = 0x03;               /* PSEE | PSWE */
    FLKEY = 0xA5;
    FLKEY = 0xF1;
    *(XDATA u8 *)dst = 0x55;    /* page erase */
    PSCTL = 0;
    delay_cycles(0xFA);

    for (i = 0; i < len; i++) {
        PSCTL = 0x01;           /* PSWE */
        FLKEY = 0xA5;
        FLKEY = 0xF1;
        *(XDATA u8 *)(dst + i) = cfg[i];
        PSCTL = 0;
        delay_cycles(2);
    }
    PSCTL = 0;
    EA = 1;
}
