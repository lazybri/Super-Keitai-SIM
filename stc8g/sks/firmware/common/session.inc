static void SKS_Main(void)
{
    sks_u8 ready=0;
    sks_u8 idata cla,ins,p1,p2,p3;
#ifdef SKS_MULTI_PROFILE
    sks_state.mode=sks_active_mode();
#else
    sks_state.mode=SKS_DEFAULT_MODE;
#endif
    sks_session_reset(&sks_state);
    Measure_Clock_And_Init();
    /* Unlike au's fake ATR, this path receives before its first transmit. */
    IO_GSM_RELEASE(); IO_GSM=1; SKS_Reset_IO();
    while(1) {
        if(!RST_Phone) {
            RST_GSM=0;
            TR0=0; TR1=0;
            ready=0; sks_fault=0; sks_session_reset(&sks_state);
            SKS_Reset_IO();
            while(!RST_Phone) RST_GSM=0;
        }
        if(sks_fault) {RST_GSM=0; continue;}
        RST_GSM=RST_Phone;
        if(!ready) {
            if(!sks_atr()) {sks_fault=1; continue;}
            ready=1;
        }
        if(!SKS_Read_Phone(&cla)) continue;
        if(cla==0xFF) {
            /* PPS is not an APDU. Remain at the advertised default Fi/Di.
             * Declining optional PPS parameters selects the default speed. */
            sks_u8 check=0xFF;
            sks_u8 idata option,field;
            if(!sks_receive(1,&option)) continue;
            check^=option;
            for(field=0x10;field<=0x40;field<<=1) if(option&field) {
                if(!sks_receive(1,&p1)) break;
                check^=p1;
            }
            if(sks_fault || !sks_receive(1,&p1)) continue;
            if((check^p1)!=0 || (option&15)!=0) {sks_fault=1; continue;}
            SKS_Send_Phone(0xFF); SKS_Send_Phone(0); SKS_Send_Phone(0xFF);
            continue;
        }
        if(!sks_receive(1,&ins) || !sks_receive(1,&p1) ||
           !sks_receive(1,&p2) || !sks_receive(1,&p3)) continue;
        SKS_Command(cla,ins,p1,p2,p3);
    }
}

