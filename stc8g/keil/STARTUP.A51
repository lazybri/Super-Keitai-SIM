$NOMOD51
;---------------------------------------------------------------------
; Minimal startup for the STC8G1K08A port.
;
; STC8G1K08A has 128 bytes DATA + 128 bytes IDATA; the stack is placed
; at the top of IDATA.  Data variables are in DATA and the frame buffer
; is in the 1 KB XRAM, so the full 0x80-0xFF IDATA range is available.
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
        MOV     SP,#0FFh
        LJMP    ?C_START

        END
