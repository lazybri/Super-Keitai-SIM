    .module app_startup
    .area APPENTRY (ABS,CODE)
    .org 0x0200
    ljmp __app_start
    ljmp _ext_entry

__app_start:
    mov r0,#0
    clr a
clr_ram:
    mov @r0,a
    inc r0
    cjne r0,#0,clr_ram
    mov sp,#0xa2
    ljmp _main

    .area CSEG (REL,CON,CODE)
.globl __mcs51_genRAMCLEAR
__mcs51_genRAMCLEAR:
    ret
.globl __mcs51_genXINIT
__mcs51_genXINIT:
    ret
.globl __mcs51_genXRAMCLEAR
__mcs51_genXRAMCLEAR:
    ret
__start__stack = 0x0100
.globl __sdcc_gsinit_startup
__sdcc_gsinit_startup:
    ret
