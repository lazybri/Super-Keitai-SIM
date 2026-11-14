#ifdef SKS_MULTI_PROFILE
#define SKS_IMSI_AT(n) (sks_imsi_table[sks_profile_index(s->mode)][(n)])
#else
#define SKS_IMSI_AT(n) (sks_imsi[(n)])
#endif

/* Transform a complete, successful card response. No T=0 ACK/SW bytes here.
 * Return 1 if file data was replaced. Unknown paths remain physical-card data. */
static sks_u8 sks_transform(SKS_State idata *s, sks_u8 cla, sks_u8 ins,
                         sks_u8 p1, sks_u8 p2, sks_u8 idata *bytes, sks_u8 len)
{
    sks_u8 i;
#if SKS_IMSI_ENABLED
    sks_u8 idx;
#endif
    sks_u16 mask;
    if(cla!=0xA0 && cla!=0) return 0;
    if(ins==0xC0 && s->df==0x20 && s->fid==0x6F38 && s->mode!=0 && len>=15) {
        bytes[2]=0; bytes[3]=13; return 1;
    }
#if SKS_FIXED_MSISDN
    if(ins==0xB2 && s->df==0x10 && s->fid==0x6F40 && p1==1 &&
       (p2&7)==4 && sks_flag(s,9) && len>=14) {
        for(i=0;i<len-14;i++) bytes[i]=0xFF;
        for(i=0;i<14;i++) bytes[len-14+i]=sks_msisdn[i];
        return 1;
    }
#endif
    if(ins!=0xB0 || p2!=0 || (p1 && p1!=0x87)) return 0;
#if SKS_FIXED_ICCID
    if(!p1 && s->df==0 && s->fid==0x2FE2 && sks_flag(s,7) && len==10) {
        for(i=0;i<10;i++) bytes[i]=sks_iccid[i]; return 1;
    }
#endif
    /* P1 87 is READ BINARY by SFI. SFI 7 is EF_IMSI inside DF_GSM. */
    if(p1==0x87) {
        if(s->df!=0x20 && s->fid!=0x6F07) return 0;
    } else if(s->df!=0x20) return 0;
    if((p1==0x87 || s->fid==0x6F07) && len==9) {
        if(s->mode==2) s->sst_passthrough=bytes[1]==0x49 && bytes[2]==4 && bytes[3]==2;
        if(!s->substitution) return 0;
        if(s->remaining) --s->remaining;
        mask=((sks_u16)sks_flag(s,4)<<8)|sks_flag(s,5);
#if SKS_IMSI_ENABLED
        if(mask&((sks_u16)1<<s->remaining)) {
            bytes[0]=8; idx=sks_flag(s,6)?3:8;
            for(i=0;i<idx;i++) bytes[i+1]=SKS_IMSI_AT(i); return 1;
        }
#endif
        return 0;
    }
    if(p1) return 0;
    if(s->fid==0x6F38 && s->mode!=0 && !s->sst_passthrough) {
        if(cla==0xA0 && len==13) {
            for(i=0;i<13;i++) bytes[i]=sks_sst[i]; return 1;
        }
        if(cla==0 && len>=5) {
            for(i=0;i<len;i++) bytes[i]=i<5?sks_sst_other[i]:0; return 1;
        }
    }
    if(s->fid==0x6FAD && len==4) {
        for(i=0;i<4;i++) bytes[i]=sks_ad[i]; return 1;
    }
    if(s->fid==0x6F7B && s->mode==2) {
        for(i=0;i<len;i++) bytes[i]=0xFF; return 1;
    }
    if(s->fid==0x6F31 && sks_flag(s,8) && len==1) {bytes[0]=0xFF; return 1;}
    /* Record the card image first. NTT/Type2 may then replay a learned prefix. */
    if(s->fid==0x6F7E && len==11) {
        for(i=0;i<11;i++) s->loci[i]=bytes[i]; s->loci_valid=1;
        if(sks_flag(s,8)) {
            if(bytes[0]!=0xFF || bytes[1]!=0xFF || bytes[2]!=0xFF || bytes[3]!=0xFF)
                s->loci_seen=1;
            if(s->substitution && sks_loci_restore(bytes)) return 1;
        } else s->loci_seen=bytes[0]!=0xFF || bytes[1]!=0xFF || bytes[2]!=0xFF || bytes[3]!=0xFF;
    }
    return 0;
}

