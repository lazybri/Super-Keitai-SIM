/* softbank_type3: independent proactive-command payloads. */
#include "../../common/version.h"
#define SKS_WELCOME_TEXT "SUPER KEITAI SIM V" SKS_VERSION
#define SKS_WELCOME_TEXT_LENGTH ((sks_u8)(sizeof(SKS_WELCOME_TEXT)-1))
#define SKS_WELCOME_LENGTH ((sks_u8)(14+sizeof(SKS_WELCOME_TEXT)-1))
/* Short-form BER/TLV lengths only; the string terminator is never transmitted. */
typedef char sks_welcome_length_check[(sizeof(SKS_WELCOME_TEXT)-1<=115)?1:-1];
static const sks_u8 SKS_CODE sks_welcome_text[] = SKS_WELCOME_TEXT;
static const sks_u8 SKS_CODE sks_welcome[14] = {
    0xD0,SKS_WELCOME_LENGTH-2,0x81,3,1,0x21,1,0x82,2,0x81,2,
    0x8D,SKS_WELCOME_TEXT_LENGTH+1,4
};
static const sks_u8 SKS_CODE sks_refresh[11] = {0xD0,9,0x81,3,0xFC,1,4,0x82,2,0x81,0x82};


