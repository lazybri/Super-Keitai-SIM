#ifndef SKS_POLICY_H
#define SKS_POLICY_H
#include "types.h"
#if defined(SKS_HOST_TEST) || defined(SKS_MULTI_PROFILE)
#ifdef SKS_HOST_TEST
#include "../profiles/softbank_type1/profile.h"
#include "../profiles/ntt_type1/profile.h"
#include "../profiles/softbank_type2/profile.h"
#include "../profiles/softbank_type3/profile.h"
#else
#include SKS_TARGET_PROFILE_HEADER
#endif
static const sks_u8 SKS_CODE sks_profiles[4][10]={
{SKS_PROFILE_SB1_BYTES},{SKS_PROFILE_NTT1_BYTES},{SKS_PROFILE_SB2_BYTES},{SKS_PROFILE_SB3_BYTES}};
static sks_u8 sks_profile_index(sks_u8 mode)
{
    if(mode==0) return 0;
    if(mode==1) return 1;
    if(mode==2) return 2;
    return 3;
}
static sks_u8 sks_flag(SKS_State idata *s, sks_u8 field)
{
    return sks_profiles[sks_profile_index(s->mode)][field];
}
#ifdef SKS_MULTI_PROFILE
/* Runtime profile selection.  Starts at SB1; the config/updater layer will
 * replace this with the stored mode (PC/SC updater writes the config). */
static sks_u8 sks_active_mode(void)
{
    return SKS_MODE_SB1;
}
#endif
#else
#include SKS_TARGET_PROFILE_HEADER
static const sks_u8 SKS_CODE sks_profile[10]={
#if SKS_DEFAULT_MODE==SKS_MODE_SB1
SKS_PROFILE_SB1_BYTES
#elif SKS_DEFAULT_MODE==SKS_MODE_NTT1
SKS_PROFILE_NTT1_BYTES
#elif SKS_DEFAULT_MODE==SKS_MODE_SB2
SKS_PROFILE_SB2_BYTES
#else
SKS_PROFILE_SB3_BYTES
#endif
};
static sks_u8 sks_flag(SKS_State idata *s,sks_u8 field){(void)s;return sks_profile[field];}
#endif
#include SKS_TARGET_EF_HEADER
#include SKS_TARGET_STK_HEADER
#include "state.inc"
#include SKS_TARGET_COMPONENT_HEADER
#endif

