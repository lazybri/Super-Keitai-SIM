/*
 * app.h - shared declarations for the STC8G1K08A card-sticker firmware.
 *
 * Ported from the C8051F300 reconstruction.  The business logic in
 * protocol.c is deliberately unchanged; board-specific code lives in
 * board.c, serial.c and flashcfg.c.
 */
#ifndef APP_H
#define APP_H

#ifdef __SDCC
#include "stc8g_sdcc.h"
typedef unsigned char u8;
typedef unsigned int u16;
#define CODE  const __code
#define DATA  __data
#define XDATA __xdata
#define BIT   __bit
#define CODE_PTR(p) ((const __code u8 *)(p))
#else
#include <STC8G.H>
typedef unsigned char u8;
typedef unsigned int u16;
#define CODE  code
#define DATA  data
#define XDATA xdata
#define BIT   bit
#define CODE_PTR(p) ((code u8 *)(p))
#endif

/* System clock used by the timer/EEPROM timing.  STC-ISP can set the IRC;
 * keep this in sync with the downloaded clock. */
#define F_CPU_MHZ   24

/* 49-byte configuration record stored in the last 512-byte EEPROM sector.
 * STC-ISP must reserve at least one 512-byte sector (EEPROM size >= 512). */
#define CFG_BASE    0x1E00u
#define CFG_SIZE    0x31

/* Frame/command area placed in the 1 KB XRAM to leave internal RAM for stack. */
extern XDATA u8 ram63[0x30];
#define cmd  (ram63)
#define rx   (ram63 + 5)

/* Original RAM roles (now in DATA). */
extern DATA u8 cfg[CFG_SIZE];
extern DATA u8 g08, g09;
extern DATA u8 g0a, g0b, g0e, g0f, g10, g11, g12, g13, g14;
extern DATA u8 g15, g16, g17, g18, g19, g1a, g1b;

/* Bit flags: same roles as the C8051 build. */
extern BIT f20_0, f20_1, f20_2, f20_3, f20_4, f20_5, f20_6, f20_7;
extern BIT f21_0, f21_1, f21_2, f21_3, f21_4, f21_5, f21_6, f21_7;
extern BIT f22_0, f22_1, f22_2, f22_3, f22_4, f22_5;

/* board.c */
void board_init(void);
void hal_line_write(u8 mask, u8 level);
u8   hal_line_read(u8 mask);
void hal_reset(u8 level);
void hal_led(u8 on);

/* serial.c */
void hw_tx(u8 v);
void delay_t0(u16 reload);
void delay_cycles(u8 n);
u8   serial_rx(u8 out_mask, u8 in_mask);
void serial_tx(u8 mask, u8 val);
void send_pair(u8 a, u8 b);
void fatal(u8 err);

/* flashcfg.c / iap.c */
u8   cfg_byte(u8 off);
u8   iap_read_byte(u16 addr);
void iap_erase_sector(u16 addr);
void iap_write_byte(u16 addr, u8 val);
void load_cfg(void);
void flash_write_cfg(u8 len);

/* protocol.c */
void send_response(u8 status, u8 param);
void card_cmd_probe(void);
void ef_template(void);
void ef_read(void);
void ef_read2(void);
void card_transfer(void);
void read_record(void);
void send_record(u8 a, u8 b);
void status_check(void);
void ef_byte(u8 off);
void verify_cmd(void);
void read_binary(void);
void update_binary(void);
void frame_receive(void);
void select_ef(void);
void get_response(void);
void cmd43(void);
void update_config(void);
void ext_entry(void);

/* tables.c */
extern CODE u8 tbl_dad[13];
extern CODE u8 tbl_db5[13];
extern CODE u8 tbl_dc2[14];
extern CODE u8 tbl_dd0[18];
extern CODE u8 tbl_de2[16];
extern CODE u8 tbl_df2[6];
extern CODE u8 tbl_df8[7];
extern CODE u8 tbl_dff[18];
extern CODE u8 tbl_e11[18];
extern CODE u8 tbl_e23[17];
extern CODE u8 tbl_e28[90];
extern CODE u8 tbl_e82[40];
extern CODE u8 tbl_eaa[28];
extern CODE u8 tbl_ec6[14];

#endif
