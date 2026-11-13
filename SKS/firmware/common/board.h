#include <C8051F300.h>
#ifdef __SDCC
#define code __code
#define idata __idata
#define bit __bit
#endif

unsigned int ETU_TICKS;
unsigned int HALF_ETU_TICKS;
unsigned char idata buffer[112]; 

#ifdef __SDCC
__sbit __at (0x80) IO_Phone;
__sbit __at (0x81) RST_Phone;
__sbit __at (0x85) IO_GSM;
__sbit __at (0x86) RST_GSM;
#else
sbit IO_Phone  = P0^0;  
sbit RST_Phone = P0^1;  
sbit IO_GSM    = P0^5;  
sbit RST_GSM   = P0^6;  
#endif

// ==========================================
// 数据类型定义
// ==========================================
#define T_DATA 0
#define T_FF   1
#define T_00   2
#define T_6F28 3


