#ifdef __SDCC
#include "stc8g_sdcc.h"
#define code __code
#define idata __xdata
#define bit __bit
#else
#include <STC8G.H>
#define idata xdata
#endif

/* STC8G1K08A-8PIN mapping for the SKS dual-SIM interposer.
 *
 *   P3.2  IO_Phone    phone-side SIM I/O
 *   P3.3  RST_Phone   phone-side reset (input)
 *   P5.5  IO_GSM      card-side SIM I/O
 *   P3.0  RST_GSM     card-side reset
 *   P5.4  PHONE_CLK   phone SIM clock -> Timer0 counter input
 *
 * P3.1 is left free (ISP TX / debug).  P5.4 must not be configured as nRST
 * in STC-ISP. */
unsigned int ETU_TICKS;
unsigned int HALF_ETU_TICKS;

/* 112-byte burst buffer lives in the 1 KB XRAM; IDATA is left for the stack. */
unsigned char idata buffer[112];

#ifdef __SDCC
__sbit __at (0xB2) IO_Phone;   /* P3.2 */
__sbit __at (0xB3) RST_Phone;  /* P3.3 */
__sbit __at (0xCD) IO_GSM;     /* P5.5 */
__sbit __at (0xB0) RST_GSM;    /* P3.0 */
#else
sbit IO_Phone  = P3^2;
sbit RST_Phone = P3^3;
sbit IO_GSM    = P5^5;
sbit RST_GSM   = P3^0;
#endif

/* Push-pull drive only while sending a 1; release to quasi-bidirectional. */
#define IO_PHONE_PUSH()    do { P3M0 |= 0x04; P3M1 &= ~0x04; } while (0)
#define IO_PHONE_RELEASE() do { P3M0 &= ~0x04; P3M1 &= ~0x04; } while (0)
#define IO_GSM_PUSH()      do { P5M0 |= 0x20; P5M1 &= ~0x20; } while (0)
#define IO_GSM_RELEASE()   do { P5M0 &= ~0x20; P5M1 &= ~0x20; } while (0)

/* Timer0 (1T, 16-bit auto-reload) provides the ISO 7816 ETU. */
#define ETU_START() do { \
    unsigned int _r = (unsigned int)(65536u - ETU_TICKS); \
    TH0 = (unsigned char)(_r >> 8); \
    TL0 = (unsigned char)_r; \
    TF0 = 0; TR0 = 1; \
} while (0)
#define ETU_WAIT() do { while (!TF0) ; TF0 = 0; } while (0)

// ==========================================
// 数据类型定义
// ==========================================
#define T_DATA 0
#define T_FF   1
#define T_00   2
#define T_6F28 3
