/* Learned LOCI prefix. It outlives a phone reset: the MCU keeps running
 * while the SIM session starts over. Blank means both leading bytes are FF. */
static sks_u8 idata sks_loci_saved[9];
static sks_u8 sks_loci_ready;
static sks_u8 sks_t15;
static void sks_loci_prepare(void)
{
    sks_u8 i;
    if(sks_loci_ready) return;
    for(i=0;i<9;i++) sks_loci_saved[i]=0xFF;
    sks_loci_ready=1;
}
static void sks_session_reset(SKS_State idata *s)
{
    sks_u8 i;
    sks_loci_prepare();
    s->fid=0x3F00; s->df=0; s->remaining=16;
    s->substitution=1; s->pending=0; s->refresh_fetched=0;
    s->advertised=0; s->outstanding=0;
    s->loci_valid=0; s->loci_seen=0;
    s->sst_passthrough=0; s->sst_fcp=0;
    sks_t15=0;
    for(i=0;i<11;i++) s->loci[i]=0xFF;
}
static void sks_select(SKS_State idata *s, sks_u16 fid)
{
    s->fid=fid;
    if(fid==0x3F00) s->df=0;
    else if(fid==0x7F10) s->df=0x10;
    else if(fid==0x7F20) s->df=0x20;
    else if((fid&0xFF00)==0x7F00 || (fid&0xFF00)==0x5F00) s->df=0xFF;
}
static void sks_status(SKS_State idata *s, sks_u8 idata *sw1, sks_u8 idata *sw2)
{
    /* Let a physical SIM's proactive command finish before our own queue. */
    s->advertised=0;
    if(*sw1!=0x90) return;
    if(sks_flag(s,1)) {*sw1=0x90; *sw2=0;}
    else if(*sw2==0 && s->pending) {*sw1=0x91; *sw2=s->pending; s->advertised=1;}
}
static void sks_end_substitution(SKS_State idata *s, sks_u8 cla, sks_u8 len)
{
    /* INS 20 -> 0x1632 ends this phase when profile field 8 is set. */
    if(sks_flag(s,8) && (cla==0xA0 || (cla==0 && len==8))) s->substitution=0;
}
static void sks_queue_refresh(SKS_State idata *s)
{
#if SKS_STK_ENABLED
    if(!s->refresh_fetched) s->pending=11;
#else
    (void)s;
#endif
}
static void sks_loci_remember(sks_u8 p2, const sks_u8 idata *bytes, sks_u8 len)
{
    sks_u8 i,n,empty;
    if(!len) return;
    if(!p2) {
        empty=len>=4;
        for(i=0;empty && i<4;i++) if(bytes[i]!=0xFF) empty=0;
        if(empty) return;
        n=len>9?9:len;
        for(i=0;i<n;i++) sks_loci_saved[i]=bytes[i];
        return;
    }
    /* Same window as 2.23: only a slice that ends before file offset 10. */
    if((sks_u16)p2+len>=10) return;
    for(i=0;i<len;i++) sks_loci_saved[p2+i]=bytes[i];
}
/* Replay the learned prefix over a real 11-byte LOCI. Return 1 when the
 * phone image changed. An empty saved prefix does not invent a TMSI. */
static sks_u8 sks_loci_restore(sks_u8 idata *bytes)
{
    sks_u8 i,empty=1;
    for(i=0;i<4;i++) if(bytes[i]!=0xFF) empty=0;
    if(empty) {
        if(sks_loci_saved[0]==0xFF && sks_loci_saved[1]==0xFF) return 0;
        for(i=0;i<9;i++) bytes[i]=sks_loci_saved[i];
        bytes[9]=0; bytes[10]=0; return 1;
    }
    if((bytes[7]==0 && bytes[8]==0) || (bytes[7]==0xFF && bytes[8]==0xFF)) {
        bytes[7]=sks_loci_saved[7]; bytes[8]=sks_loci_saved[8];
        bytes[9]=0; bytes[10]=0; return 1;
    }
    if(bytes[9]==0 && bytes[10]==0) return 0;
    bytes[9]=0; bytes[10]=0; return 1;
}
static void sks_loci_update(SKS_State idata *s, sks_u8 p2, const sks_u8 idata *bytes, sks_u8 len)
{
    sks_u8 i,valid=0;
    if((sks_u16)p2+len>11 || !len) return;
    for(i=0;i<len;i++) s->loci[p2+i]=bytes[i];
    if(sks_flag(s,8)) sks_loci_remember(p2,bytes,len);
    if(p2==0 && len>=4) {
        for(i=0;i<4;i++) if(s->loci[i]!=0xFF) valid=1;
        if(s->loci_seen && !valid) sks_queue_refresh(s);
        s->loci_seen=valid;
    }
    s->loci_valid=(p2==0 && len==11) || s->loci_valid;
}


