/* Parse a direct-convention T=0 ATR. Timing remains 372 clocks/ETU.
 * Cards may also advertise T=1/T=15; retain those bytes and fix TCK when TA1
 * changes, provided the initial/default protocol is T=0. */
static sks_u8 sks_atr(void)
{
    sks_u8 len=0,y,k,group=1,i,check=0,new_check=0,tck=0,protocol=0xFF;
    sks_u8 idata value;
    if(!sks_receive(0,&value) || value!=0x3B) return 0;
    SKS_RESPONSE_BUFFER[len++]=value;
    if(!sks_receive(0,&value)) return 0;
    check^=value;
    SKS_RESPONSE_BUFFER[len++]=value; y=value>>4; k=value&15;
    while(y) {
        for(i=0;i<3;i++) if(y&(1<<i)) {
            if(len>=33 || !sks_receive(0,&value)) return 0;
            check^=value;
            if(group==1 && i==0) value=SKS_ATR_TA1;
            SKS_RESPONSE_BUFFER[len++]=value;
        }
        if(y&8) {
            if(len>=33 || !sks_receive(0,&value)) return 0;
            check^=value;
            SKS_RESPONSE_BUFFER[len++]=value;
            if((value&15)!=0) tck=1;
            if((value&15)==15) sks_t15=1;
            if(protocol==0xFF && (value&15)!=15) protocol=value&15;
            y=value>>4; ++group;
        } else y=0;
    }
    for(i=0;i<k;i++) {
        if(len>=33 || !sks_receive(0,&value)) return 0;
        check^=value;
        SKS_RESPONSE_BUFFER[len++]=value;
    }
    if(protocol!=0xFF && protocol!=0) return 0;
    if(tck) {
        if(len>=33 || !sks_receive(0,&value) || (check^value)) return 0;
        for(i=1;i<len;i++) new_check^=SKS_RESPONSE_BUFFER[i];
        SKS_RESPONSE_BUFFER[len++]=new_check;
    }
    for(i=0;i<len;i++) SKS_Send_Phone(SKS_RESPONSE_BUFFER[i]);
    return 1;
}

