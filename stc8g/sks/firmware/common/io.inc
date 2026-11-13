void Delay_1us(void) { unsigned char i = SKS_DELAY_1US_LOOPS; while(i--); }

/* Timer1 is a 1T 16-bit timer in mode 1; 45 ticks cover the call overhead. */
void Delay_Ticks(unsigned int ticks)
{
    unsigned int reload;
    if (ticks > SKS_DELAY_OVERHEAD)
        reload = 65536 - (ticks - SKS_DELAY_OVERHEAD);
    else
        reload = 65536 - 1;
    TR1 = 0; TF1 = 0;
    TH1 = reload >> 8; TL1 = reload & 0xFF;
    TR1 = 1; while (!TF1); TR1 = 0;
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
    while (1) {
        Delay_Ticks(ETU_TICKS + HALF_ETU_TICKS);
        ETU_START();
        data_byte = 0;
        for (i = 0; i < 8; i++) { if (IO_Phone) data_byte |= (1 << i); ETU_WAIT(); }
#if SKS_DEFAULT_MODE == SKS_MODE_AU
        if (len < 110) buffer[len++] = data_byte;
#else
        if (len < 64) buffer[len++] = data_byte;
#endif
        ETU_WAIT(); ETU_WAIT(); TR0 = 0;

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
    for (k = 0; k < len; k++) {
        data_byte = buffer[k]; parity = 0; IO_Phone = 0;
        ETU_START(); ETU_WAIT();
        for (i = 0; i < 8; i++) {
            if (data_byte & (1 << i)) {
                IO_PHONE_PUSH(); IO_Phone = 1; Delay_1us(); IO_PHONE_RELEASE(); parity++;
            } else {
                IO_Phone = 0;
            }
            ETU_WAIT();
        }
        if (parity % 2 == 0) { IO_Phone = 0; }
        else { IO_PHONE_PUSH(); IO_Phone = 1; Delay_1us(); IO_PHONE_RELEASE(); }
        ETU_WAIT();
        IO_PHONE_PUSH(); IO_Phone = 1; Delay_1us(); IO_PHONE_RELEASE();
        ETU_WAIT(); ETU_WAIT(); TR0 = 0;
    }
}

#if SKS_DEFAULT_MODE == SKS_MODE_AU
void Send_Code_Bytes(unsigned char code *data_ptr, unsigned int len, unsigned char fill_type)
{
    unsigned int k;
    unsigned char i, parity, data_byte;
    if (len == 0) return;
    for (k = 0; k < len; k++) {
        if (fill_type == T_FF) data_byte = 0xFF;
        else if (fill_type == T_00) data_byte = 0x00;
        else data_byte = data_ptr[k];

        parity = 0; IO_Phone = 0;
        ETU_START(); ETU_WAIT();
        for (i = 0; i < 8; i++) {
            if (data_byte & (1 << i)) {
                IO_PHONE_PUSH(); IO_Phone = 1; Delay_1us(); IO_PHONE_RELEASE(); parity++;
            } else {
                IO_Phone = 0;
            }
            ETU_WAIT();
        }
        if (parity % 2 == 0) { IO_Phone = 0; }
        else { IO_PHONE_PUSH(); IO_Phone = 1; Delay_1us(); IO_PHONE_RELEASE(); }
        ETU_WAIT();
        IO_PHONE_PUSH(); IO_Phone = 1; Delay_1us(); IO_PHONE_RELEASE();
        ETU_WAIT(); ETU_WAIT(); TR0 = 0;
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
    while (1) {
        Delay_Ticks(ETU_TICKS + HALF_ETU_TICKS);
        ETU_START();
        data_byte = 0;
        for (i = 0; i < 8; i++) { if (IO_GSM) data_byte |= (1 << i); ETU_WAIT(); }
#if SKS_DEFAULT_MODE == SKS_MODE_AU
        if (len < 110) buffer[len++] = data_byte;
#else
        if (len < 64) buffer[len++] = data_byte;
#endif
        ETU_WAIT(); ETU_WAIT(); TR0 = 0;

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
    for (k = 0; k < len; k++) {
        data_byte = buffer[k]; parity = 0; IO_GSM = 0;
        ETU_START(); ETU_WAIT();
        for (i = 0; i < 8; i++) {
            if (data_byte & (1 << i)) {
                IO_GSM_PUSH(); IO_GSM = 1; Delay_1us(); IO_GSM_RELEASE(); parity++;
            } else {
                IO_GSM = 0;
            }
            ETU_WAIT();
        }
        if (parity % 2 == 0) { IO_GSM = 0; }
        else { IO_GSM_PUSH(); IO_GSM = 1; Delay_1us(); IO_GSM_RELEASE(); }
        ETU_WAIT();
        IO_GSM_PUSH(); IO_GSM = 1; Delay_1us(); IO_GSM_RELEASE();
        ETU_WAIT(); ETU_WAIT(); TR0 = 0;
    }
}

void Proxy_Response_GSM_to_phone(void)
{
    unsigned int timeout = 0; bit last_state = 1;
    while (IO_GSM == 1) {
        RST_GSM = RST_Phone; if (RST_Phone == 0) return; if (IO_Phone == 0) return;
    }
    while (1) {
        if (IO_GSM == 0) { IO_Phone = 0; last_state = 0; timeout = 0; }
        else {
            if (last_state == 0) {
                IO_PHONE_PUSH(); IO_Phone = 1; Delay_1us(); IO_PHONE_RELEASE(); last_state = 1;
            }
            if (IO_Phone == 0) return;
            Delay_1us(); timeout++;
            if (timeout > 15000) return;
        }
    }
}
