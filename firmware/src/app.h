/*
 * app.h - shared declarations for the reconstructed C8051F300 firmware.
 *
 * The original image (2.23_analysis.bin, 0x1500 bytes) is the application
 * segment of an 8 KB C8051F300 flash, based at 0x0200.  All addresses in
 * comments are the logical flash addresses from that image.
 */
#ifndef APP_H
#define APP_H

#ifdef __SDCC
#include "C8051F300_sdcc.h"
typedef unsigned char u8;
typedef unsigned int u16;
#define CODE  const __code
#define DATA  __data
#define IDATA __idata
#define XDATA __xdata
#define BIT   __bit
#define CODE_PTR(p) ((const __code u8 *)(p))
#define TBL_AT(a) __at (a)
#else
#include <C8051F300.H>
typedef unsigned char u8;
typedef unsigned int u16;
#define CODE  code
#define DATA  data
#define IDATA idata
#define XDATA xdata
#define BIT   bit
#define CODE_PTR(p) ((code u8 *)(p))
#define TBL_AT(a)
#endif

/* 49-byte configuration record, kept in flash page 0x1800 when not running. */
#define CFG_BASE   0x1800u
#define CFG_SIZE   0x31
#define cfg_byte(o) (*CODE_PTR(CFG_BASE + (u16)(o)))

/* RAM layout of the original (only the parts the code depends on): */
extern DATA u8 cfg[CFG_SIZE];    /* 0x23..0x53 */
extern IDATA u8 ram63[0x30];     /* 0x63..     frame/command area */
#define cmd  (ram63)             /* 0x63..0x67: CLA INS P1 P2 P3 */
#define rx   (ram63 + 5)         /* 0x68..    received data       */

extern DATA u8 g08, g09;         /* Timer0 reload value (TH0/TL0) */
extern DATA u8 g0a;              /* constant 0xA3, unused         */
extern DATA u8 g0b;              /* pending status parameter      */
extern DATA u8 g0e;              /* bit-mask index                */
extern DATA u8 g0f;              /* configuration record type     */
extern DATA u8 g10, g11;         /* selected EF identifier        */
extern DATA u8 g12;              /* GET RESPONSE retry counter    */
extern DATA u8 g13;              /* UART log XOR counter          */
extern DATA u8 g14;              /* main loop index               */
extern DATA u8 g15, g16, g17, g18, g19, g1a;
extern DATA u8 g1b;              /* scratch                        */

/* 0x20.x / 0x21.x / 0x22.x bit flags; names follow observed use. */
extern BIT f20_0;                /* addressed / custom path        */
extern BIT f20_1;                /* card transfer echo mode        */
extern BIT f20_2;                /* configuration loaded           */
extern BIT f20_3;                /* first frame byte stored        */
extern BIT f20_4;                /* halt main loop                 */
extern BIT f20_5;                /* EF 6F53 selected               */
extern BIT f20_6;                /* EF 6F38 selected               */
extern BIT f20_7;                /* use hardware UART              */
extern BIT f21_0;                /* custom command mode            */
extern BIT f21_1;                /* checksum present               */
extern BIT f21_2;                /* frame flag bit 4               */
extern BIT f21_3;                /* EF 6F7E selected               */
extern BIT f21_4;                /* config record valid            */
extern BIT f21_5;                /* update session active           */
extern BIT f21_6;                /* frame flag bit 7               */
extern BIT f21_7;                /* mirror RX bytes to UART        */
extern BIT f22_0;                /* config bytes not all 0xFF      */
extern BIT f22_1;                /* state initialised              */
extern BIT f22_2;                /* send 9000 immediately          */
extern BIT f22_3;                /* checksum/data mismatch         */
extern BIT f22_4;                /* deferred 9000 response         */
extern BIT f22_5;                /* parity bit for software UART   */

/* serial.c */
void hw_tx(u8 v);                        /* 0x16D6 */
void delay_t0(u16 reload);               /* 0x16C8 */
void delay_cycles(u8 n);                 /* 0x1657 */
u8   serial_rx(u8 out_mask, u8 in_mask); /* 0x1326 */
void serial_tx(u8 mask, u8 val);         /* 0x14ED */
void send_pair(u8 a, u8 b);              /* 0x16B9, wire order: b then a */
void fatal(u8 err);                     /* 0x169B */

/* flashcfg.c */
void load_cfg(void);                     /* 0x167B */
void flash_write_cfg(u8 len);            /* 0x12A8 */

/* board.c */
void board_init(void);

/* protocol.c */
void send_response(u8 status, u8 param); /* 0x15FC */
void card_cmd_probe(void);               /* 0x108F */
void ef_template(void);                  /* 0x111E */
void ef_read(void);                      /* 0x11A5 */
void ef_read2(void);                     /* 0x1229 */
void card_transfer(void);                /* 0x13A2 */
void read_record(void);                  /* 0x141E */
void send_record(u8 a, u8 b);            /* 0x1489 */
void status_check(void);                 /* 0x158E */
void ef_byte(u8 off);                    /* 0x15C6 */
void verify_cmd(void);                   /* 0x1632 */
void read_binary(void);                  /* 0x0206 */
void update_binary(void);                /* 0x095A */
void frame_receive(void);                /* 0x0B06 */
void select_ef(void);                    /* 0x0C7D */
void get_response(void);                 /* 0x0ED4 */
void cmd43(void);                        /* 0x0FE7 */
void update_config(void);                /* 0x0589 */
void ext_entry(void);                    /* 0x0203 -> external 0x1A00 (not in image) */

/* tables.c */
extern TBL_AT(0x1740) CODE u8 tbl_dad[13];   /* 0x0DAD */
extern TBL_AT(0x174D) CODE u8 tbl_db5[13];   /* 0x0DB5 */
extern TBL_AT(0x175A) CODE u8 tbl_dc2[14];   /* 0x0DC2 */
extern TBL_AT(0x1768) CODE u8 tbl_dd0[18];   /* 0x0DD0 */
extern TBL_AT(0x177A) CODE u8 tbl_de2[16];   /* 0x0DE2 */
extern TBL_AT(0x178A) CODE u8 tbl_df2[6];    /* 0x0DF2 */
extern TBL_AT(0x1790) CODE u8 tbl_df8[7];    /* 0x0DF8 */
extern TBL_AT(0x1797) CODE u8 tbl_dff[18];   /* 0x0DFF */
extern TBL_AT(0x17A9) CODE u8 tbl_e11[18];   /* 0x0E11 */
extern TBL_AT(0x17BB) CODE u8 tbl_e23[17];   /* 0x0E23 */
extern TBL_AT(0x1C00) CODE u8 tbl_e28[90];   /* 0x0E28: nine 10-byte records */
extern TBL_AT(0x1C5A) CODE u8 tbl_e82[40];   /* 0x0E82: greeting + APDU */
extern TBL_AT(0x1C82) CODE u8 tbl_eaa[28];   /* 0x0EAA */
extern TBL_AT(0x17CC) CODE u8 tbl_ec6[14];   /* 0x0EC6 */

#endif /* APP_H */
