void Delay_1us(void) { unsigned char i = 4; while(i--); }

void Delay_Ticks(unsigned int ticks) 
{
    unsigned int reload;
    if (ticks > 45) reload = 65536 - (ticks - 45); else reload = 65536 - 1;
    TR0 = 0; TF0 = 0; TMOD = (TMOD & 0xF0) | 0x01; CKCON |= 0x08;               
    TH0 = reload >> 8; TL0 = reload & 0xFF;
    TR0 = 1; while (!TF0); TR0 = 0;
}

// ==========================================
// 手机端收发
// ==========================================
unsigned char Receive_Burst_Phone(void) 
{
    unsigned char len = 0; unsigned int timeout = 0; unsigned char i, data_byte;
    while (IO_Phone == 1) {
        Delay_Ticks(245); timeout++; RST_GSM = RST_Phone;
#if SKS_DEFAULT_MODE != SKS_MODE_AU
        if (!RST_Phone) return 0;
#endif
        if (timeout > 50000) return 0; 
    }
    while(1) {
        Delay_Ticks(ETU_TICKS + HALF_ETU_TICKS); 
        TMR2L = (65536 - ETU_TICKS) & 0xFF; TMR2H = (65536 - ETU_TICKS) >> 8; TF2H = 0; TR2 = 1; 
        data_byte = 0;
        for (i = 0; i < 8; i++) { if (IO_Phone) data_byte |= (1 << i); while(!TF2H); TF2H = 0; }
#if SKS_DEFAULT_MODE == SKS_MODE_AU
        if (len < 110) buffer[len++] = data_byte;
#else
        if (len < 64) buffer[len++] = data_byte;
#endif
        while(!TF2H); TF2H = 0; while(!TF2H); TF2H = 0; TR2 = 0;

        timeout = 0;
        while (IO_Phone == 1) {
            Delay_Ticks(245); timeout++; RST_GSM = RST_Phone;
#if SKS_DEFAULT_MODE == SKS_MODE_AU
            if (timeout > 2000) return len;
#else
            if (!RST_Phone || timeout > 32) return len;
#endif
        }
    }
}

void Send_Burst_Phone(unsigned char len) 
{
    unsigned char k, i, parity, data_byte;
    if (len == 0) return;
    for(k = 0; k < len; k++) {
        data_byte = buffer[k]; parity = 0; IO_Phone = 0; 
        TMR2L = (65536 - ETU_TICKS) & 0xFF; TMR2H = (65536 - ETU_TICKS) >> 8; TF2H = 0; TR2 = 1; while(!TF2H); TF2H = 0; 
        for (i = 0; i < 8; i++) {
            if (data_byte & (1 << i)) { P0MDOUT |= 0x01; IO_Phone = 1; Delay_1us(); P0MDOUT &= ~0x01; parity++; } 
            else { IO_Phone = 0; }
            while(!TF2H); TF2H = 0; 
        }
        if (parity % 2 == 0) { IO_Phone = 0; } else { P0MDOUT |= 0x01; IO_Phone = 1; Delay_1us(); P0MDOUT &= ~0x01; }
        while(!TF2H); TF2H = 0; 
        P0MDOUT |= 0x01; IO_Phone = 1; Delay_1us(); P0MDOUT &= ~0x01;
        while(!TF2H); TF2H = 0; while(!TF2H); TF2H = 0; TR2 = 0; 
    }
}

#if SKS_DEFAULT_MODE == SKS_MODE_AU
void Send_Code_Bytes(unsigned char code *data_ptr, unsigned int len, unsigned char fill_type) 
{
    unsigned int k; // 【修复】必须用 16 位的 int 来计数 256 字节
    unsigned char i, parity, data_byte;
    if (len == 0) return;
    for(k = 0; k < len; k++) {
        if (fill_type == T_FF) data_byte = 0xFF;
        else if (fill_type == T_00) data_byte = 0x00;
        else data_byte = data_ptr[k];
        
        parity = 0; IO_Phone = 0; 
        TMR2L = (65536 - ETU_TICKS) & 0xFF; TMR2H = (65536 - ETU_TICKS) >> 8; TF2H = 0; TR2 = 1; while(!TF2H); TF2H = 0; 
        for (i = 0; i < 8; i++) {
            if (data_byte & (1 << i)) { P0MDOUT |= 0x01; IO_Phone = 1; Delay_1us(); P0MDOUT &= ~0x01; parity++; } 
            else { IO_Phone = 0; }
            while(!TF2H); TF2H = 0; 
        }
        if (parity % 2 == 0) { IO_Phone = 0; } else { P0MDOUT |= 0x01; IO_Phone = 1; Delay_1us(); P0MDOUT &= ~0x01; }
        while(!TF2H); TF2H = 0; 
        P0MDOUT |= 0x01; IO_Phone = 1; Delay_1us(); P0MDOUT &= ~0x01;
        while(!TF2H); TF2H = 0; while(!TF2H); TF2H = 0; TR2 = 0; 
    }
}
#endif

// ==========================================
// GSM卡端收发与透传
// ==========================================
unsigned char Receive_Burst_GSM(void) 
{
    unsigned char len = 0; unsigned int timeout = 0; unsigned char i, data_byte;
    while (IO_GSM == 1) {
        Delay_Ticks(245); timeout++; RST_GSM = RST_Phone; 
#if SKS_DEFAULT_MODE != SKS_MODE_AU
        if (!RST_Phone) return 0;
#endif
        if (timeout > 50000) return 0; 
    }
    while(1) {
        Delay_Ticks(ETU_TICKS + HALF_ETU_TICKS);
        TMR2L = (65536 - ETU_TICKS) & 0xFF; TMR2H = (65536 - ETU_TICKS) >> 8; TF2H = 0; TR2 = 1; 
        data_byte = 0;
        for (i = 0; i < 8; i++) { if (IO_GSM) data_byte |= (1 << i); while(!TF2H); TF2H = 0; }
#if SKS_DEFAULT_MODE == SKS_MODE_AU
        if (len < 110) buffer[len++] = data_byte;
#else
        if (len < 64) buffer[len++] = data_byte;
#endif
        while(!TF2H); TF2H = 0; while(!TF2H); TF2H = 0; TR2 = 0;

        timeout = 0;
        while (IO_GSM == 1) {
            Delay_Ticks(245); timeout++; RST_GSM = RST_Phone; 
#if SKS_DEFAULT_MODE == SKS_MODE_AU
            if (timeout > 2000) return len;
#else
            if (!RST_Phone || timeout > 32) return len;
#endif
        }
    }
}

void Send_Burst_GSM(unsigned char len) 
{
    unsigned char k, i, parity, data_byte;
    if (len == 0) return;
    for(k = 0; k < len; k++) {
        data_byte = buffer[k]; parity = 0; IO_GSM = 0; 
        TMR2L = (65536 - ETU_TICKS) & 0xFF; TMR2H = (65536 - ETU_TICKS) >> 8; TF2H = 0; TR2 = 1; while(!TF2H); TF2H = 0; 
        for (i = 0; i < 8; i++) {
            if (data_byte & (1 << i)) { P0MDOUT |= 0x20; IO_GSM = 1; Delay_1us(); P0MDOUT &= ~0x20; parity++; } 
            else { IO_GSM = 0; }
            while(!TF2H); TF2H = 0; 
        }
        if (parity % 2 == 0) { IO_GSM = 0; } else { P0MDOUT |= 0x20; IO_GSM = 1; Delay_1us(); P0MDOUT &= ~0x20; }
        while(!TF2H); TF2H = 0; 
        P0MDOUT |= 0x20; IO_GSM = 1; Delay_1us(); P0MDOUT &= ~0x20;
        while(!TF2H); TF2H = 0; while(!TF2H); TF2H = 0; TR2 = 0; 
    }
}

void Proxy_Response_GSM_to_phone(void) 
{
    unsigned int timeout = 0; bit last_state = 1;
    while(IO_GSM == 1) {
        RST_GSM = RST_Phone; if (RST_Phone == 0) return; if (IO_Phone == 0) return;  
    }
    while(1) {
        if (IO_GSM == 0) { IO_Phone = 0; last_state = 0; timeout = 0; } 
        else {
            if (last_state == 0) { P0MDOUT |= 0x01; IO_Phone = 1; Delay_1us(); P0MDOUT &= ~0x01; last_state = 1; }
            if (IO_Phone == 0) return; 
            Delay_1us(); timeout++;
            if (timeout > 15000) return; 
        }
    }
}

