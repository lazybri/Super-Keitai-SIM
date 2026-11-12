#include "app.h"

/*
 * Application entry point.  Mirrors 0x07AA (initialisation) and the main
 * receive/dispatch loop at 0x07ED..0x08C6.
 */
void main(void)
{
    board_init();

    hal_reset(0);               /* card reset low  */
    hal_line_write(2, 1);       /* host line idle high */

    g08 = 0xFE;                 /* Timer0 reload = 0xFE8C */
    g09 = 0x8C;
    g0a = 0xA3;
    f21_2 = 0;
    f20_7 = 0;
    f20_2 = 0;
    f21_6 = 0;

    serial_tx(2, 0x3B);

    f21_1 = 0;
    f20_3 = 0;
    f20_1 = 0;
    g13 = 0x17;

    f21_7 = (cfg_byte(0x15) != 0);  /* UART logging enabled by config */

    f20_4 = 0;
    f22_1 = 0;

    frame_receive();
    hal_led(1);                 /* ready */

    for (;;) {
        g14 = 0;
        do {
            cmd[g14] = serial_rx(0, 2);
            g14++;
        } while (g14 < 3);

        if (cmd[0] == 0xFF) {
            if (cmd[1] == 0x00) {
                delay_cycles(2);
                for (g14 = 0; g14 < 3; g14++)
                    serial_tx(2, cmd[g14]);
            } else {
                cmd[3] = serial_rx(0, 2);
                delay_cycles(2);
                for (g14 = 0; g14 < 4; g14++)
                    serial_tx(2, cmd[g14]);
            }
            continue;
        }

        cmd[3] = serial_rx(0, 2);
        cmd[4] = serial_rx(0, 2);

        if (f20_4) {
            for (;;)
                ;
        }

        if (!f22_1) {
            g0f = cfg_byte(0x19);
            g0e = 0x10;
            g12 = 0;
            f22_3 = 0;
            f22_0 = 0;
            f21_5 = 0;
            f21_4 = 1;
            g0b = 0;
            f20_0 = 0;
            f21_0 = (cfg_byte(0x1C) != 0);
            f22_2 = (cfg_byte(0x1A) != 0);
            f22_1 = 1;
        }

        if (cmd[0] == 0x43) {   /* alternate command set */
            cmd43();
            continue;
        }

        switch (cmd[1]) {
        case 0x04:
        case 0x24:
        case 0x26:
        case 0x28:
        case 0x2C:
        case 0x32:
        case 0x44:
        case 0x88:
        case 0xA2:
        case 0xDC:
            card_transfer();
            break;

        case 0x10:
        case 0x14:
        case 0xC2:
            ef_read();
            break;

        case 0x12:
            ef_read2();
            break;

        case 0x20:
            verify_cmd();
            break;

        case 0x70:
        case 0x84:
            card_cmd_probe();
            break;

        case 0xA4:
            select_ef();
            break;

        case 0xB0:
            read_binary();
            break;

        case 0xB2:
            read_record();
            break;

        case 0xC0:
            get_response();
            break;

        case 0xD6:
            update_binary();
            break;

        case 0xF2:
            status_check();
            break;

        default:
            fatal(0xF1);
        }
    }
}
