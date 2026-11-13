#ifndef SKS_CONFIG_SB1_H
#define SKS_CONFIG_SB1_H
#include "../../common/mode_ids.h"
#ifdef SKS_DEFAULT_MODE
#error Target mode must be selected by this profile
#endif
#define SKS_DEFAULT_MODE 0
#define SKS_TARGET_NAME "softbank_type1"
#define SKS_TARGET_EF_HEADER "firmware/profiles/softbank_type1/ef.h"
#define SKS_TARGET_STK_HEADER "firmware/profiles/softbank_type1/stk.h"
#define SKS_TARGET_ATR_HEADER "firmware/profiles/softbank_type1/atr.h"
#define SKS_TARGET_PROFILE_HEADER "firmware/profiles/softbank_type1/profile.h"
#define SKS_TARGET_COMPONENT_HEADER "firmware/profiles/softbank_type1/component.inc"
/* Eight EF_IMSI bytes after the length byte 08. 440200112345678, odd BCD. */
#ifndef SKS_IMSI_ENABLED
#define SKS_IMSI_ENABLED 1
#endif
#ifndef SKS_IMSI_BYTES
#define SKS_IMSI_BYTES 0x49,0x04,0x02,0x10,0x21,0x43,0x65,0x87
#endif
/* Recovered ICCID and phone-number templates; set 0 to keep real values. */
#ifndef SKS_FIXED_ICCID
#define SKS_FIXED_ICCID 1
#endif
#ifndef SKS_FIXED_MSISDN
#define SKS_FIXED_MSISDN 1
#endif
/* Welcome/short REFRESH are valid templates. No duplicate-TLV long template. */
#ifndef SKS_STK_ENABLED
#define SKS_STK_ENABLED 1
#endif
/* Phase mask matches MR.SIM profiles. VERIFY PIN can end substitution phase. */
#endif

