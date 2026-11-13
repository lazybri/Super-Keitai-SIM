#ifndef SKS_COMMON_TYPES_H
#define SKS_COMMON_TYPES_H
#ifndef SKS_CODE
#define SKS_CODE code
#endif
typedef unsigned char sks_u8;
typedef unsigned short sks_u16;

/* Flags are the recovered profile bytes at offsets 1, 2, 3 and 6..9. */
typedef struct {
    sks_u8 mode;
    sks_u16 fid;
    sks_u8 df;
    sks_u8 remaining;
    sks_u8 substitution;
    sks_u8 pending;
    sks_u8 refresh_fetched;
    sks_u8 advertised;
    sks_u8 outstanding;
    sks_u8 loci_valid;
    sks_u8 loci_seen;
    sks_u8 sst_passthrough;
    sks_u8 sst_fcp;
    sks_u8 loci[11];
} SKS_State;

#endif

