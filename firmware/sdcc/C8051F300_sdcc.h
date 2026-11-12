/* Minimal SDCC register definitions for the C8051F300.
 * Only the registers used by this reconstruction are declared. */
#ifndef C8051F300_SDCC_H
#define C8051F300_SDCC_H

__sfr __at (0x80) P0;
__sfr __at (0x81) SP;
__sfr __at (0x82) DPL;
__sfr __at (0x83) DPH;
__sfr __at (0x87) PCON;
__sfr __at (0x88) TCON;
__sfr __at (0x89) TMOD;
__sfr __at (0x8A) TL0;
__sfr __at (0x8B) TL1;
__sfr __at (0x8C) TH0;
__sfr __at (0x8D) TH1;
__sfr __at (0x8E) CKCON;
__sfr __at (0x8F) PSCTL;
__sfr __at (0x90) P1;
__sfr __at (0x98) SCON0;
__sfr __at (0x99) SBUF0;
__sfr __at (0xA0) P2;
__sfr __at (0xA4) P0MDOUT;
__sfr __at (0xA8) IE;
__sfr __at (0xB2) OSCICN;
__sfr __at (0xB7) FLKEY;
__sfr __at (0xB8) IP;
__sfr __at (0xC8) TMR2CN;
__sfr __at (0xD0) PSW;
__sfr __at (0xD8) PCA0CN;
__sfr __at (0xE0) ACC;
__sfr __at (0xE1) XBR0;
__sfr __at (0xE2) XBR1;
__sfr __at (0xE8) ADC0CN;
__sfr __at (0xEF) RSTSRC;
__sfr __at (0xF0) B;

__sbit __at (0x8C) TR0;
__sbit __at (0x8D) TF0;
__sbit __at (0x99) TI0;
__sbit __at (0x98) RI0;
__sbit __at (0xAF) EA;

#endif
