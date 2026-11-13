$NOMOD51
;---------------------------------------------------------------------
; Minimal startup for the reconstructed FOMACracker firmware.
;
; The original application image (based at 0x0200) starts with
;     MOV SP,#0A2h
;     LJMP main
; at logical 0x16DE.  This file provides the same behaviour at address 0
; so the project can be linked as a standalone 8 KB image.
;
; The real C8051F300 vector table and the peripheral initialisation live
; in flash below 0x0200 in the original device and are not part of the
; dumped 0x1500-byte application segment.
;---------------------------------------------------------------------

NAME    ?C_STARTUP

?C_C51STARTUP  SEGMENT CODE

        RSEG    ?C_C51STARTUP
        EXTRN   CODE (?C_START)
        PUBLIC  ?C_STARTUP

        CSEG    AT      0
?C_STARTUP:
        LJMP    STARTUP1

        RSEG    ?C_C51STARTUP
STARTUP1:
        MOV     SP,#0A2h
        LJMP    ?C_START

        END
