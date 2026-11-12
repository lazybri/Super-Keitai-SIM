#include "app.h"

/* Original RAM addresses are shown; the linker is free to place these
 * elsewhere because only their contents matter. */

DATA u8 cfg[CFG_SIZE];      /* 0x23..0x53 */
IDATA u8 ram63[0x30];       /* 0x63..0x92: command + frame accumulator */

DATA u8 g08;                /* 0x08: TH0 reload */
DATA u8 g09;                /* 0x09: TL0 reload */
DATA u8 g0a;                /* 0x0A */
DATA u8 g0b;                /* 0x0B */
DATA u8 g0e;                /* 0x0E */
DATA u8 g0f;                /* 0x0F */
DATA u8 g10;                /* 0x10 */
DATA u8 g11;                /* 0x11 */
DATA u8 g12;                /* 0x12 */
DATA u8 g13;                /* 0x13 */
DATA u8 g14;                /* 0x14 */
DATA u8 g15;                /* 0x15 */
DATA u8 g16;                /* 0x16 */
DATA u8 g17;                /* 0x17 */
DATA u8 g18;                /* 0x18 */
DATA u8 g19;                /* 0x19 */
DATA u8 g1a;                /* 0x1A */
DATA u8 g1b;                /* 0x1B */

BIT f20_0, f20_1, f20_2, f20_3, f20_4, f20_5, f20_6, f20_7;
BIT f21_0, f21_1, f21_2, f21_3, f21_4, f21_5, f21_6, f21_7;
BIT f22_0, f22_1, f22_2, f22_3, f22_4, f22_5;
