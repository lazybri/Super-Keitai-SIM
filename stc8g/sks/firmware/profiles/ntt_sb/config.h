#ifndef SKS_CONFIG_NTT_SB_H
#define SKS_CONFIG_NTT_SB_H
#include "../../common/mode_ids.h"
#ifdef SKS_DEFAULT_MODE
#error Target mode must be selected by this profile
#endif
/* Compile-time path: non-au.  The active GSM profile is selected at runtime. */
#define SKS_DEFAULT_MODE SKS_MODE_SB1
#define SKS_MULTI_PROFILE 1
#define SKS_TARGET_NAME "ntt_sb"
#define SKS_TARGET_EF_HEADER "firmware/profiles/ntt_sb/ef.h"
#define SKS_TARGET_STK_HEADER "firmware/profiles/softbank_type1/stk.h"
#define SKS_TARGET_ATR_HEADER "firmware/profiles/softbank_type1/atr.h"
#define SKS_TARGET_PROFILE_HEADER "firmware/profiles/ntt_sb/profile.h"
#define SKS_TARGET_COMPONENT_HEADER "firmware/profiles/softbank_type1/component.inc"
#ifndef SKS_IMSI_ENABLED
#define SKS_IMSI_ENABLED 1
#endif
#ifndef SKS_FIXED_ICCID
#define SKS_FIXED_ICCID 1
#endif
#ifndef SKS_FIXED_MSISDN
#define SKS_FIXED_MSISDN 1
#endif
/* STK welcome/REFRESH is optional.  Disabled for the 8 KB build: it saves
 * 227 B (7231 -> 7004 B), leaving room for a 512 B updater BL + 512 B config.
 * Set to 1 for the 17 KB build or when the STK menu is needed. */
#ifndef SKS_STK_ENABLED
#define SKS_STK_ENABLED 0
#endif
#endif
