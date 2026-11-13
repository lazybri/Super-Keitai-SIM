#ifndef SUPERKEITAISIM_BRIDGE_H
#define SUPERKEITAISIM_BRIDGE_H
#include "policy.h"

/* HAL functions return 0 on timeout, reset or framing error. */
sks_u8 SKS_Read_Phone(sks_u8 idata *value);
sks_u8 SKS_Read_Card(sks_u8 idata *value);
void SKS_Send_Phone(sks_u8 value);
void SKS_Send_Card(sks_u8 value);

static SKS_State idata sks_state;
static sks_u8 sks_fault;
#ifndef SKS_RESPONSE_BUFFER
#define SKS_RESPONSE_BUFFER buffer
#define SKS_RESPONSE_LIMIT 110
#endif

static void sks_reply(sks_u8 sw1, sks_u8 sw2)
{
    SKS_Send_Phone(sw1); SKS_Send_Phone(sw2);
}
static sks_u8 sks_receive(sks_u8 phone, sks_u8 idata *value)
{
    sks_u8 ok;
    ok=phone?SKS_Read_Phone(value):SKS_Read_Card(value);
    if(!ok) sks_fault=1;
    return ok;
}
static sks_u8 sks_write_command(sks_u8 ins)
{
    return ins==0xA4 || ins==0xD6 || ins==0xDC || ins==0x10 ||
           ins==0x14 || ins==0x20 || ins==0x24 || ins==0x26 ||
           ins==0x28 || ins==0x2C || ins==0x32 || ins==0x88 ||
           ins==0xA2 || ins==0xC2 || ins==0xDE;
}
static void sks_emit_template(sks_u8 ins, const sks_u8 SKS_CODE *src, sks_u8 len)
{
    sks_u8 i;
    SKS_Send_Phone(ins);
    for(i=0;i<len;i++) SKS_Send_Phone(src[i]);
    sks_reply(0x90,0);
}
static void sks_emit_welcome(sks_u8 ins)
{
    sks_u8 i;
    SKS_Send_Phone(ins);
    for(i=0;i<sizeof(sks_welcome);i++) SKS_Send_Phone(sks_welcome[i]);
    for(i=0;i<SKS_WELCOME_TEXT_LENGTH;i++) SKS_Send_Phone(sks_welcome_text[i]);
    sks_reply(0x90,0);
}
static sks_u8 sks_consume_phone(sks_u8 ins, sks_u8 len)
{
    sks_u16 i;
    sks_u8 idata value;
    if(len) SKS_Send_Phone(ins);
    for(i=0;i<len;i++) if(!sks_receive(1,&value)) return 0;
    return 1;
}
static const sks_u8 SKS_CODE sks_sst_fcp[15]={
    0x00,0x00,0x00,0x0D,0x6F,0x38,0x04,0x00,0x14,0xFF,0x44,0x01,0x02,0x00,0x00
};
/* A bounded T=0 transaction, with both INS and ~INS procedure bytes.
 * Reads over 110 bytes stream without buffering; writes stream to the card.
 * A transformation is applied only to a complete successful small response. */
static void SKS_Command(sks_u8 cla, sks_u8 ins, sks_u8 p1, sks_u8 p2, sks_u8 p3)
{
    sks_u8 idata value,sw1,sw2;
    sks_u8 write,collect,opposite,select_hi=0,select_lo=0;
    sks_u8 i;
    sks_u16 expected,moved=0,count,k;
    sks_fault=0;
    /* Profile is fixed in the image. Original updater commands are unsupported. */
    if(cla==0x43) {sks_reply(0x6D,0); return;}
#if SKS_STK_ENABLED
    if(ins==0x12 && sks_state.advertised && sks_state.pending) {
        if(p3!=sks_state.pending) {sks_reply(0x6C,sks_state.pending); return;}
        if(sks_state.pending==11) {
            sks_emit_template(ins,sks_refresh,11); sks_state.refresh_fetched=1;
        } else sks_emit_welcome(ins);
        sks_state.pending=0; sks_state.advertised=0; sks_state.outstanding=1;
        return;
    }
    if(ins==0x14 && sks_state.outstanding) {
        if(!sks_consume_phone(ins,p3)) return;
        sks_state.outstanding=0; sks_reply(0x90,0); return;
    }
#endif
    if(ins==0xF2 && !p3 && sks_state.mode==1 && cla==0xA0) {
        sks_reply(0x90,0); return;
    }
    if(ins==0xF2 && cla==0x80 && !sks_t15) {sks_reply(0x6E,0); return;}
    if(ins==0xC0 && sks_state.sst_fcp && cla==0xA0) {
        if(p3!=0x0F) {sks_reply(0x6C,0x0F); return;}
        sks_state.sst_fcp=0;
        sks_emit_template(ins,sks_sst_fcp,15); return;
    }
    if(ins==0x20) sks_end_substitution(&sks_state,cla,p3);
    write=sks_write_command(ins);
    expected=write?p3:(p3?p3:256);
#ifdef SKS_PHYSICAL_HAL
    if(write && expected>SKS_WRITE_LIMIT) {sks_reply(0x67,0); return;}
    if(!write && expected>SKS_RESPONSE_LIMIT) {
        /* Long reads use au's edge proxy, avoiding burst-buffer truncation. */
        SKS_Send_Card(cla); SKS_Send_Card(ins); SKS_Send_Card(p1);
        SKS_Send_Card(p2); SKS_Send_Card(p3);
        Proxy_Response_GSM_to_phone(); SKS_Reset_IO();
        sks_state.advertised=0;
        return;
    }
#endif
    collect=!write && expected<=SKS_RESPONSE_LIMIT &&
            (ins==0xB0 || ins==0xB2 || ins==0xC0);
    if(ins==0xD6 && sks_state.df==0x20 && sks_state.fid==0x6F7E &&
       !p1 && p3 && (sks_u16)p2+p3<=11 &&
       ((p2==0 && p3==11) || sks_flag(&sks_state,8))) collect=2;
    SKS_Send_Card(cla); SKS_Send_Card(ins); SKS_Send_Card(p1);
    SKS_Send_Card(p2); SKS_Send_Card(p3);
    opposite=(sks_u8)~ins;
    while(!sks_fault) {
        if(!sks_receive(0,&value)) return;
        if(value==0x60) {SKS_Send_Phone(value); continue;}
        if(value==ins || value==opposite) {
            if(moved>=expected) {sks_fault=1; return;}
            count=value==ins?expected-moved:1;
            /* While buffering, keep the phone waiting with legal NULL bytes.
             * ACKing a single byte before the transformed data is ready would
             * make the next procedure byte look like file data to the phone. */
            if(!write && collect) SKS_Send_Phone(0x60);
            else SKS_Send_Phone(value);
            for(k=0;k<count;k++) {
                if(!sks_receive(write,&value)) return;
                if(write) {
                    if(ins==0xA4 && moved==0) select_hi=value;
                    if(ins==0xA4 && moved==1) select_lo=value;
                    if(collect==2) SKS_RESPONSE_BUFFER[moved]=value;
                    SKS_Send_Card(value);
                } else if(collect) SKS_RESPONSE_BUFFER[moved]=value;
                else SKS_Send_Phone(value);
                ++moved;
            }
            continue;
        }
        /* Only 6x/9x are status bytes in this supported T=0 subset. */
        if((value&0xF0)!=0x60 && (value&0xF0)!=0x90) {
            sks_fault=1; return;
        }
        sw1=value;
        if(!sks_receive(0,&sw2)) return;
        if(ins==0xA4) sks_state.sst_fcp=0;
        if(ins==0xA4 && p1==0 && p3==2 && moved==2 &&
           ((sw1==0x90 && sw2==0) || sw1==0x9F || sw1==0x61 || sw1==0x91)) {
            sks_select(&sks_state,((sks_u16)select_hi<<8)|select_lo);
            /* Modes 01/02/06: offer a 15-byte EF_SST header to older handsets. */
            if(cla==0xA0 && sw1!=0x91 && sks_state.df==0x20 &&
               sks_state.fid==0x6F38 &&
               (sks_state.mode==1 || sks_state.mode==2 || sks_state.mode==6)) {
                sw1=0x9F; sw2=0x0F; sks_state.sst_fcp=1;
            }
        }
        if(!write && collect && moved) {
            if(moved==expected && sw1==0x90 && sw2==0)
                sks_transform(&sks_state,cla,ins,p1,p2,SKS_RESPONSE_BUFFER,(sks_u8)moved);
            SKS_Send_Phone(ins);
            for(i=0;i<(sks_u8)moved;i++) SKS_Send_Phone(SKS_RESPONSE_BUFFER[i]);
        }
        if(collect==2 && moved==p3 && sw1==0x90 && !sw2)
            sks_loci_update(&sks_state,p2,SKS_RESPONSE_BUFFER,(sks_u8)moved);
#if SKS_STK_ENABLED
        if(ins==0x10 && moved==expected && sw1==0x90 && !sw2 &&
           !sks_state.pending && !sks_state.outstanding)
            sks_state.pending=SKS_WELCOME_LENGTH;
#endif
        if(sw1==0x90 && !sw2) sks_status(&sks_state,&sw1,&sw2);
        /* A physical SIM's 91xx/FETCH sequence is retained. */
        else sks_state.advertised=0;
        sks_reply(sw1,sw2); return;
    }
}


#include SKS_TARGET_ATR_HEADER
#ifndef SKS_HOST_TEST
#include "session.inc"
#endif
#endif

