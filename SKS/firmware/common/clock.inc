void Measure_Clock_And_Init(void) 
{
    unsigned int timer1_val; unsigned long calc_temp;
    PCA0MD &= ~0x40; OSCICN = 0x07;   
    P0MDOUT = 0x60;  
    XBR0 = 0x03; XBR2 = 0x42;
#if SKS_DEFAULT_MODE == SKS_MODE_AU
    P0 = 0xFF;
#else
    /* Keep the card ATR from starting before clock measurement finishes. */
    P0 = 0xBF;
#endif
    
    TMOD = 0x15; CKCON |= 0x10;   
    TMR2CN = 0x00; CKCON |= 0x60; 

    TH0 = 0; TL0 = 0; TR0 = 1; while (TL0 == 0); TR0 = 0;
    TH0 = 0; TL0 = 0; TH1 = 0; TL1 = 0;
    TR1 = 1; TR0 = 1; while (TH0 == 0); TR1 = 0; TR0 = 0; 
    
    timer1_val = (TH1 << 8) | TL1;
    calc_temp = (unsigned long)timer1_val * 93;
    ETU_TICKS = (unsigned int)(calc_temp / 64);
    HALF_ETU_TICKS = ETU_TICKS / 2;

    TMR2RLL = (65536 - ETU_TICKS) & 0xFF;
    TMR2RLH = (65536 - ETU_TICKS) >> 8;
    XBR0 = 0x00; XBR2 = 0x40;
}

