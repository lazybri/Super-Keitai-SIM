#ifdef __SDCC
#include "stc8g_sdcc.h"
#define code __code
#define idata __xdata
#define bit __bit
#else
#include <STC8G.H>
#define idata xdata
#endif

/* STC8G1K08A/1K17A-8PIN mapping for the SKS SIM interposer (one user card).
 *
 *   P3.2  IO_Phone    phone-side SIM I/O
 *   P3.3  RST_Phone   phone-side reset (input)
 *   P5.5  IO_GSM      card-side SIM I/O
 *   P5.4  PHONE_CLK   phone SIM clock -> Timer0 counter input
 *   P3.0/P3.1         reserved for STC Monitor-51 / ISP download
 *
 * CARD_RST is tied to RST_Phone in hardware (no GPIO).  RST_GSM below is a
 * write-only dummy so the SKS source keeps compiling; it never drives a pin.
 * P5.4 must not be configured as nRST in STC-ISP. */
unsigned int ETU_TICKS;
unsigned int HALF_ETU_TICKS;

/* 112-byte burst buffer lives in the 1 KB XRAM; IDATA is left for the stack. */
unsigned char idata buffer[112];

#ifdef __SDCC
__sbit __at (0xB2) IO_Phone;   /* P3.2 */
__sbit __at (0xB3) RST_Phone;  /* P3.3 */
__sbit __at (0xCD) IO_GSM;     /* P5.5 */
__bit RST_GSM;                 /* write-only dummy; CARD_RST tied to RST_Phone */
#else
sbit IO_Phone  = P3^2;
sbit RST_Phone = P3^3;
sbit IO_GSM    = P5^5;
bit  RST_GSM;                  /* write-only dummy; CARD_RST tied to RST_Phone */
#endif

/* Push-pull drive only while sending a 1; release to quasi-bidirectional. */
#define IO_PHONE_PUSH()    do { P3M0 |= 0x04; P3M1 &= ~0x04; } while (0)
#define IO_PHONE_RELEASE() do { P3M0 &= ~0x04; P3M1 &= ~0x04; } while (0)
#define IO_GSM_PUSH()      do { P5M0 |= 0x20; P5M1 &= ~0x20; } while (0)
#define IO_GSM_RELEASE()   do { P5M0 &= ~0x20; P5M1 &= ~0x20; } while (0)

/* Timing configuration.
 * SKS_F_CPU_HZ is the STC-ISP IRC setting; the fallback ETU is derived from
 * it when no phone clock is present.  The phone clock is nominally 3.57 MHz
 * (372 clocks/ETU).  SKS_DELAY_1US_LOOPS / SKS_DELAY_OVERHEAD are calibrated
 * with a scope for the chosen core clock. */
#ifndef SKS_F_CPU_HZ
#define SKS_F_CPU_HZ 24000000UL
#endif
#ifndef SKS_PHONE_CLK_HZ
#define SKS_PHONE_CLK_HZ 3570000UL
#endif
#ifndef SKS_DELAY_1US_LOOPS
#define SKS_DELAY_1US_LOOPS 4
#endif
#ifndef SKS_DELAY_OVERHEAD
#define SKS_DELAY_OVERHEAD 45
#endif
#define SKS_FALLBACK_ETU_TICKS \
    ((unsigned int)((SKS_F_CPU_HZ / 1000UL) * 372UL / (SKS_PHONE_CLK_HZ / 1000UL)))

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
