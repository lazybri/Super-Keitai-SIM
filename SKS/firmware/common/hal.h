#ifndef SUPERKEITAISIM_HAL_H
#define SUPERKEITAISIM_HAL_H
#include "policy.h"

/* Capture wire bursts before emitting peer bytes, using the au receiver.
 * Response transforms write only behind the consumed cursor in buffer. */
static sks_u8 sks_rx_count;
static sks_u8 sks_rx_cursor;
static sks_u8 sks_rx_phone;
static void SKS_Reset_IO(void)
{
    sks_rx_count=0; sks_rx_cursor=0;
}
static sks_u8 sks_hal_read(sks_u8 phone, sks_u8 idata *value)
{
    if(!RST_Phone) {SKS_Reset_IO(); return 0;}
    if(sks_rx_cursor>=sks_rx_count) {
        sks_rx_phone=phone;
        sks_rx_count=phone?Receive_Burst_Phone():Receive_Burst_GSM();
        sks_rx_cursor=0;
    } else if(sks_rx_phone!=phone) return 0;
    if(!sks_rx_count || !RST_Phone) return 0;
    *value=buffer[sks_rx_cursor++]; return 1;
}
sks_u8 SKS_Read_Phone(sks_u8 idata *value) {return sks_hal_read(1,value);}
sks_u8 SKS_Read_Card(sks_u8 idata *value) {return sks_hal_read(0,value);}
/* Call the original au send routines; preserve shared response buffer data. */
void SKS_Send_Phone(sks_u8 value)
{
    sks_u8 saved=buffer[0]; buffer[0]=value; Send_Burst_Phone(1); buffer[0]=saved;
}
void SKS_Send_Card(sks_u8 value)
{
    sks_u8 saved=buffer[0]; buffer[0]=value; Send_Burst_GSM(1); buffer[0]=saved;
}
#define SKS_PHYSICAL_HAL 1
#define SKS_RESPONSE_BUFFER (buffer+64)
#define SKS_RESPONSE_LIMIT 48
#define SKS_WRITE_LIMIT 64
#endif

