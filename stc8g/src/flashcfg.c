#include "app.h"

/*
 * STC8G IAP / EEPROM driver.
 * The configuration record occupies the last 512-byte sector (0x1E00).
 * STC-ISP must reserve at least 512 bytes of EEPROM for this address range.
 */

static void iap_trigger(void)
{
    IAP_TRIG = 0x5A;
    IAP_TRIG = 0xA5;
}

static void iap_idle(void)
{
    IAP_CONTR = 0x00;
    IAP_CMD = 0x00;
    IAP_TRIG = 0x00;
    IAP_ADDRH = 0x80;           /* point outside the user flash */
    IAP_ADDRL = 0x00;
}

u8 iap_read_byte(u16 addr)
{
    u8 v;

    EA = 0;
    P_SW2 |= 0x80;
    IAP_TPS = F_CPU_MHZ;
    IAP_CONTR = 0x80;
    IAP_CMD = 0x01;             /* read */
    IAP_ADDRH = (u8)(addr >> 8);
    IAP_ADDRL = (u8)addr;
    iap_trigger();
    v = IAP_DATA;
    iap_idle();
    return v;
}

void iap_erase_sector(u16 addr)
{
    EA = 0;
    P_SW2 |= 0x80;
    IAP_TPS = F_CPU_MHZ;
    IAP_CONTR = 0x80;
    IAP_CMD = 0x03;             /* erase 512-byte sector */
    IAP_ADDRH = (u8)(addr >> 8);
    IAP_ADDRL = (u8)addr;
    iap_trigger();
    iap_idle();
}

void iap_write_byte(u16 addr, u8 val)
{
    EA = 0;
    P_SW2 |= 0x80;
    IAP_TPS = F_CPU_MHZ;
    IAP_CONTR = 0x80;
    IAP_CMD = 0x02;             /* write */
    IAP_ADDRH = (u8)(addr >> 8);
    IAP_ADDRL = (u8)addr;
    IAP_DATA = val;
    iap_trigger();
    iap_idle();
}

/* Read one byte of the configuration record (IAP read). */
u8 cfg_byte(u8 off)
{
    return iap_read_byte(CFG_BASE + (u16)off);
}

/* Copy the 49-byte record into RAM. */
void load_cfg(void)
{
    u8 i;

    for (i = 0; i < CFG_SIZE; i++)
        cfg[i] = cfg_byte(i);
}

/* Erase the config sector and write len bytes. */
void flash_write_cfg(u8 len)
{
    u8 i;

    EA = 0;
    iap_erase_sector(CFG_BASE);
    for (i = 0; i < len; i++)
        iap_write_byte(CFG_BASE + (u16)i, cfg[i]);
    EA = 1;
}
