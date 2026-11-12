/*
 * protocol.c - reconstructed SIM/FOMA command handling.
 *
 * Function bodies mirror the 8051 code at the addresses given in comments.
 * Where the original used the compiler's generic-pointer helpers or the
 * C51 case tables, the equivalent C control flow is used.
 */
#include "app.h"

/* ------------------------------------------------------------------ */
/* Status / response helpers                                          */
/* ------------------------------------------------------------------ */

/* 0x15FC: send a status byte/parameter pair, with 0x90/0x91 handling. */
void send_response(u8 status, u8 param)
{
    g19 = status;
    g1a = param;

    if (status == 0x90 || status == 0x91) {
        if (f22_2) {                    /* deferred 9000 for this session */
            send_pair(0x00, 0x90);
            return;
        }
        if (g0b) {                      /* pending status code */
            send_pair(g0b, 0x91);
            return;
        }
    }
    send_pair(g1a, g19);
}

/* 0x0203: application entry slot that jumps to the external routine at
 * 0x1A00.  That code is not present in the 0x1500-byte image. */
void ext_entry(void)
{
    /* Intentionally empty: merge the original 0x1A00 routine here. */
}

/* ------------------------------------------------------------------ */
/* Card access primitives                                             */
/* ------------------------------------------------------------------ */

/* 0x108F */
void card_cmd_probe(void)
{
    u8 i;

    for (i = 0; i < 5; i++)
        serial_tx(1, cmd[i]);

    do {
        g17 = serial_rx(2, 1);
    } while (g17 == 0x60);

    if (g17 != cmd[1]) {
        serial_rx(2, 1);
        return;
    }

    if (cmd[4] != 0) {
        for (i = 0; i < cmd[4]; i++)
            serial_rx(2, 1);

        do {
            g17 = serial_rx(0, 1);
        } while (g17 == 0x60);
        g18 = serial_rx(0, 1);
        send_response(g17, g18);
        return;
    }

    g17 = serial_rx(2, 1);
    for (;;) {
        g18 = serial_rx(2, 1);
        if (g17 == 0x61)
            return;
        if (g17 == 0x90 && g18 == 0x00)
            return;
        g17 = g18;
    }
}

/* 0x13A2 */
void card_transfer(void)
{
    u8 i;
    u8 b;

    for (i = 0; i < 5; i++)
        serial_tx(1, cmd[i]);

    do {
        g17 = serial_rx(2, 1);
    } while (g17 == 0x60);

    if (g17 != cmd[1]) {
        serial_rx(2, 1);
        return;
    }

    for (i = 0; i < cmd[4]; i++)
        serial_rx(1, 2);

    if (f20_1) {
        do {
            g17 = serial_rx(2, 1);
        } while (g17 == 0x60);
        serial_rx(2, 1);
        return;
    }

    do {
        g17 = serial_rx(0, 1);
    } while (g17 == 0x60);
    b = serial_rx(0, 1);
    send_response(g17, b);
}

/* ------------------------------------------------------------------ */
/* EF helpers                                                         */
/* ------------------------------------------------------------------ */

/* 0x15C6: read or write one configuration byte at cfg[0x23+off].
 * cmd[2] selects direction: 1 = send to host, 2 = store from cmd[3]. */
void ef_byte(u8 off)
{
    if (cmd[2] == 1) {
        serial_tx(2, cmd[1]);
        serial_tx(2, cfg[0x23 + off]);
    } else if (cmd[2] == 2) {
        cfg[0x23 + off] = cmd[3];
    }
    send_pair(0x00, 0x90);
}

/* 0x1489: transfer a block of configuration bytes.
 * a = offset into cfg at 0x23, b = length. */
void send_record(u8 a, u8 b)
{
    u8 i;

    g15 = a;
    g16 = b;
    g18 = cmd[1];
    serial_tx(2, g18);

    if (cmd[2] == 1) {
        for (i = 0; i < g16; i++)
            serial_tx(2, cfg[0x23 + g15 + i]);
    } else if (cmd[2] == 2) {
        for (i = 0; i < g16; i++)
            cfg[0x23 + g15 + i] = serial_rx(0, 2);
        delay_cycles(2);
    }
    send_pair(0x00, 0x90);
}

/* 0x111E: select one of the nine 10-byte records in tbl_e28. */
void ef_template(void)
{
    u8 i;

    if (cmd[2] == 1) {
        ef_byte(0x19);
        return;
    }

    g15 = 0;
    for (;;) {
        if (tbl_e28[g15 * 10] == cmd[3]) {
            g16 = g15;
            break;
        }
        if (++g15 == 9)
            break;
    }

    if (g15 == 9) {
        send_pair(0x04, 0x94);
        return;
    }

    for (i = 0; i < 10; i++)
        cfg[0x19 + i] = tbl_e28[g16 * 10 + i];
    for (i = 0; i < 14; i++)
        cfg[0x23 + i] = 0xFF;

    send_pair(0x00, 0x90);
}

/* ------------------------------------------------------------------ */
/* Command handlers                                                    */
/* ------------------------------------------------------------------ */

/* Continues read_binary at 0x052B when rx[1..4] are all 0xFF. */
static void rb_cfg_block(void)
{
    u8 i;

    if ((cfg_byte(0x0B) & cfg_byte(0x0C)) == 0) {
        card_cmd_probe();
        return;
    }

    serial_tx(2, 0xB0);
    for (i = 0; i < 9; i++)
        serial_tx(2, cfg_byte(0x0B + i));
    serial_tx(2, 0x00);
    serial_tx(2, 0x00);
    send_pair(0x00, 0x90);
}

/* 0x0206: READ BINARY */
void read_binary(void)
{
    u8 i;
    u8 n;

    if (cmd[0] & 0x01) {
        card_cmd_probe();
        return;
    }

    if (f20_6 && !f22_4) {
        delay_cycles(2);
        if (cmd[0] != 0xA0) {
            for (i = 0; i < 6; i++)
                serial_tx(2, tbl_df2[i]);
            if (cmd[4] > 5) {
                n = (u8)(cmd[4] - 5);
                for (i = 0; i < n; i++)
                    serial_tx(2, 0x00);
                send_response(0x90, 0x00);
            } else {
                send_response(0x90, 0x00);
            }
            return;
        }
        for (i = 0; i < 0x10; i++)
            serial_tx(2, tbl_de2[i]);
        return;
    }

    if (f20_5) {
        delay_cycles(2);
        serial_tx(2, 0xB0);
        for (i = 0; i < 0x0E; i++)
            serial_tx(2, cfg_byte(0x23 + i));
        serial_tx(2, 0x90);
        serial_tx(2, 0x00);
        return;
    }

    if (cfg_byte(0x20) == 0) {
        /* fall through to the command table checks */
    } else if (g10 == 0x2F && g11 == 0xE2) {
        delay_cycles(2);
        for (i = 0; i < 0x0D; i++)
            serial_tx(2, tbl_db5[i]);
        return;
    }

    if (cmd[2] == 0x87) {
        update_config();
        return;
    }
    if (g10 != 0x6F)
        goto error;

    switch (g11) {
    case 0x07:
        update_config();
        return;

    case 0xAD:
        if (cmd[4] != 4)
            goto error;
        delay_cycles(2);
        for (i = 0; i < 7; i++)
            serial_tx(2, tbl_df8[i]);
        return;

    case 0x7B:
        if (g0f != 2)
            goto error;
        delay_cycles(2);
        serial_tx(2, 0xB0);
        for (i = 0; i < cmd[4]; i++)
            serial_tx(2, 0xFF);
        send_response(0x90, 0x00);
        return;

    case 0xAE:
        if (!f22_2)
            goto error;
        delay_cycles(2);
        for (i = 0; i < 4; i++)
            serial_tx(2, tbl_dad[i]);
        return;

    case 0x31:
        if (cfg_byte(0x21) == 0)
            goto error;
        delay_cycles(2);
        for (i = 0; i < 4; i++)
            serial_tx(2, tbl_dad[4 + i]);
        return;

    case 0x48:
        if (!f21_5)
            goto error;
        delay_cycles(2);
        serial_tx(2, 0xB0);
        for (i = 0; i < cmd[4]; i++)
            serial_tx(2, 0x00);
        send_response(0x90, 0x00);
        return;

    case 0x7E:
        if (cfg_byte(0x21) == 0)
            goto error;
        if (!f21_4) {
            card_cmd_probe();
            return;
        }

        for (i = 0; i < 5; i++)
            serial_tx(1, cmd[i]);
        n = (u8)(cmd[4] + 3);
        for (i = 0; i < n; i++)
            rx[i] = serial_rx(0, 1);

        if ((u8)(rx[1] & rx[2] & rx[3] & rx[4]) != 0xFF) {
            f22_3 = 1;
            if ((rx[8] | rx[9]) == 0)
                goto rb_send8;
            if ((u8)(rx[8] & rx[9]) != 0xFF)
                goto rb_send10;
        }
        rb_cfg_block();
        return;

    rb_send8:
        for (i = 0; i < 8; i++)
            serial_tx(2, rx[i]);
        serial_tx(2, cfg_byte(0x12));
        serial_tx(2, cfg_byte(0x13));
        serial_tx(2, 0x00);
        serial_tx(2, 0x00);
        send_pair(0x00, 0x90);
        return;

    rb_send10:
        if (rx[10] == 0 || rx[11] == 0)
            goto error;
        for (i = 0; i < 0x0A; i++)
            serial_tx(2, rx[i]);
        serial_tx(2, 0x00);
        serial_tx(2, 0x00);
        send_pair(0x00, 0x90);
        return;

    default:
        goto error;
    }

error:
    card_cmd_probe();
}

/* 0x0ED4: GET RESPONSE */
void get_response(void)
{
    u8 i;

    if (f20_6) {
        if (cmd[0] != 0xA0) {
            card_cmd_probe();
            return;
        }
        delay_cycles(2);
        for (i = 0; i < 0x12; i++)
            serial_tx(2, tbl_dd0[i]);
        return;
    }

    if (f20_5) {
        delay_cycles(2);
        for (i = 0; i < 0x12; i++)
            serial_tx(2, tbl_e11[i]);
        return;
    }

    if (!f21_3) {
        card_cmd_probe();
        return;
    }
    if (g12 < 0xFF)
        g12++;
    if (g12 != 1) {
        card_cmd_probe();
        return;
    }

    delay_cycles(2);
    serial_tx(2, 0x60);
    for (i = 0; i < 5; i++)
        serial_tx(1, tbl_e23[i]);
    for (i = 0; i < 7; i++)
        rx[5 + i] = serial_rx(0, 1);

    if ((u8)(rx[6] & rx[7] & rx[8] & rx[9]) != 0xFF)
        f22_3 = 1;

    if (cmd[0] == 0xA0) {
        serial_tx(2, 0x60);
        for (i = 0; i < 4; i++)
            rx[6 + i] = cfg_byte(0x23 + i);
        if ((u8)(rx[6] & rx[7] & rx[8] & rx[9]) != 0xFF)
            f22_0 = 1;
    }

    for (i = 0; i < 0x12; i++)
        serial_tx(2, tbl_dff[i]);
}

/* 0x095A: UPDATE BINARY */
void update_binary(void)
{
    u8 i;
    u8 m;

    if (f20_5) {
        delay_cycles(2);
        serial_tx(2, 0xD6);
        for (i = 0; i < 0x0E; i++)
            rx[i] = serial_rx(0, 2);

        load_cfg();
        for (i = 0; i < 0x0E; i++)
            cfg[0x23 + i] = rx[i];
        flash_write_cfg(CFG_SIZE);

        if (f21_5) {
            if ((u8)(rx[0] & rx[1] & rx[2] & rx[3]) != 0xFF)
                f20_4 = 1;
        }
        send_pair(0x00, 0x90);
        return;
    }

    if (cfg_byte(0x21) == 0 || g10 != 0x6F || g11 != 0x7E) {
        card_cmd_probe();
        return;
    }

    for (i = 0; i < 5; i++)
        serial_tx(1, cmd[i]);
    serial_rx(2, 1);

    for (i = 0; i < cmd[4]; i++)
        rx[i] = serial_rx(0, 2);

    if (cmd[3] == 0) {
        if ((u8)(rx[0] & rx[1] & rx[2] & rx[3]) != 0xFF) {
            f22_3 = 1;
            load_cfg();
            m = (cmd[4] >= 9) ? 9 : cmd[4];
            for (i = 0; i < m; i++)
                cfg[0x0B + i] = rx[i];
            flash_write_cfg(CFG_SIZE);
        } else if (f22_3) {
            f22_3 = 0;
            if (g0f == 1 || g0f == 8) {
                f20_4 = 1;
            } else {
                f21_0 = 1;
                g0b = 0x0B;
            }
        }
    } else {
        if ((u8)(cmd[3] + cmd[4]) < 10) {
            load_cfg();
            g16 = cmd[3];
            for (i = 0; i < cmd[4]; i++)
                cfg[0x0B + g16 + i] = rx[i];
            flash_write_cfg(CFG_SIZE);
        }
    }

    for (i = 0; i < cmd[4]; i++)
        serial_tx(1, rx[i]);
    serial_rx(0, 1);
    serial_rx(0, 1);
    send_pair(0x00, 0x90);
}

/* 0x141E: READ RECORD */
void read_record(void)
{
    u8 i;
    u8 n;

    if (cmd[0] & 0x01) {
        card_cmd_probe();
        return;
    }
    if (cfg_byte(0x22) == 0) {
        card_cmd_probe();
        return;
    }
    if (g10 != 0x6F || g11 != 0x40) {
        card_cmd_probe();
        return;
    }
    if (cmd[2] != 1) {
        card_cmd_probe();
        return;
    }

    delay_cycles(2);
    serial_tx(2, cmd[1]);

    n = (u8)(cmd[4] - 14);
    for (i = 0; i < n; i++)
        serial_tx(2, 0xFF);
    for (i = 0; i < 0x0E; i++)
        serial_tx(2, tbl_dc2[i]);

    send_response(0x90, 0x00);
}

/* 0x0C7D: SELECT (A4) */
void select_ef(void)
{
    u8 i;
    u8 b;

    g16 = cmd[4];

    for (i = 0; i < 5; i++)
        serial_tx(1, cmd[i]);

    do {
        b = serial_rx(2, 1);
    } while (b == 0x60);

    if (b != cmd[1]) {
        serial_rx(2, 1);
        return;
    }

    for (i = 0; i < g16; i++)
        rx[i] = serial_rx(0, 2);

    if (cmd[2] == 4) {
        g10 = 0;
        g11 = 0;
    } else {
        g10 = rx[g16 - 2];
        g11 = rx[g16 - 1];
    }

    f20_6 = 0;
    f21_3 = 0;
    f20_5 = 0;

    if (g10 == 0x6F) {
        if (g11 == 0x38) {
            if (g0f == 1 || g0f == 2 || g0f == 6)
                f20_6 = 1;
        } else if (g11 == 0x7E) {
            if (g0f == 8)
                f21_3 = 1;
        } else if (g11 == 0x53) {
            if (cmd[0] == 0xA0 && g0f == 8)
                f20_5 = 1;
        }
    }

    for (i = 0; i < g16; i++)
        serial_tx(1, rx[i]);

    do {
        b = serial_rx(2, 1);
    } while (b == 0x60);
    rx[g16] = b;

    rx[g16 + 1] = serial_rx(2, 1);

    if (cmd[0] != 0xA0) {
        send_pair(rx[g16 + 1], rx[g16]);
        return;
    }
    if (f20_5 || !f20_6) {
        send_pair(0x0F, 0x9F);
        return;
    }
    send_pair(rx[g16 + 1], rx[g16]);
}

/* 0x158E: status / special F2 command */
void status_check(void)
{
    if (g0f == 1 && cmd[4] == 0) {
        if (cmd[0] == 0xA0) {
            delay_cycles(2);
            send_pair(0x00, 0x90);
            return;
        }
        if (!f21_1 && cmd[0] == 0x80) {
            delay_cycles(2);
            send_pair(0x00, 0x6E);
            return;
        }
    }
    card_cmd_probe();
}

/* 0x1632: 0x20 VERIFY */
void verify_cmd(void)
{
    if (cfg_byte(0x21) != 0) {
        if (cmd[0] == 0xA0) {
            f21_4 = 0;
        } else if (cmd[0] == 0x00 && cmd[4] == 8) {
            f21_4 = 0;
        }
    }
    card_transfer();
}

/* 0x11A5 */
void ef_read(void)
{
    u8 i;

    if (!f21_0) {
        if (cfg_byte(0x1B) != 0)
            goto plain;
        f20_1 = 1;
        card_transfer();
        f20_1 = 0;
        return;
    }

    if (cmd[1] != 0x10)
        goto plain;
    if (!f20_0)
        goto plain;
    if (cfg_byte(0x1B) != 0)
        goto plain;
    card_transfer();
    return;

plain:
    g16 = cmd[4];
    delay_cycles(2);
    serial_tx(2, cmd[1]);
    for (i = 0; i < g16; i++)
        rx[i] = serial_rx(0, 2);
    delay_cycles(2);

    if (cmd[1] == 0x10) {
        g0b = 0x25;
        if (f21_0 && !f20_0)
            g0b = 0x19;
        send_pair(g0b, 0x91);
        return;
    }
    send_pair(0x00, 0x90);
}

/* 0x1229 */
void ef_read2(void)
{
    u8 i;

    delay_cycles(2);

    if (f21_0 && !f20_0) {
        if (g0f == 8 || g0f == 4) {
            for (i = 0; i < 0x1C; i++)
                serial_tx(2, tbl_eaa[i]);
        } else {
            for (i = 0; i < 0x0E; i++)
                serial_tx(2, tbl_ec6[i]);
        }
        g0b = 0;
        f20_0 = 1;
        return;
    }

    if (cfg_byte(0x1B) != 0) {
        for (i = 0; i < 0x28; i++)
            serial_tx(2, tbl_e82[i]);
        g0b = 0;
        return;
    }
    card_cmd_probe();
}

/* 0x0FE7: command with CLA 0x43 */
void cmd43(void)
{
    if (!f20_2) {
        load_cfg();
        f20_2 = 1;
    }
    delay_cycles(2);

    switch (cmd[1]) {
    case 0x11:
        flash_write_cfg(CFG_SIZE);
        f20_2 = 0;
        send_pair(0x00, 0x90);
        break;
    case 0x22:
        send_pair(0x00, 0x90);
        break;
    case 0x33:
        ext_entry();
        break;
    case 0x51:
        ef_template();
        break;
    case 0x52:
        ef_byte(0x02);
        break;
    case 0x53:
        ef_byte(0x14);
        break;
    case 0x54:
        send_record(0x03, 0x08);
        break;
    case 0x55:
        send_record(0x1D, 0x02);
        break;
    case 0x56:
        ef_byte(0x1F);
        break;
    case 0x57:
        ef_byte(0x01);
        break;
    case 0x58:
        send_record(0x16, 0x03);
        break;
    case 0x59:
        ef_byte(0x15);
        break;
    case 0x5A:
        ef_byte(0x1A);
        break;
    case 0x5B:
        ef_byte(0x1B);
        break;
    default:
        break;
    }
}

/* ------------------------------------------------------------------ */
/* Frame reception and configuration update                           */
/* ------------------------------------------------------------------ */

/* 0x0B06: receive a framed block from the card and forward it to the host. */
void frame_receive(void)
{
    u8 i;

    g16 = 0;
    g15 = 0;
    hal_reset(1);                       /* release card reset */

    do {
        g19 = serial_rx(0, 1);
    } while (g19 != 0x3B);

    g19 = serial_rx(0, 1);
    g17 = g19;
    cmd[g16++] = g19;
    g18 = g19 & 0x0F;

again:
    g15++;
    if (g19 & 0x10) f21_2 = 1;
    if (g19 & 0x20) f20_7 = 1;
    if (g19 & 0x40) f20_2 = 1;
    if (g19 & 0x80) f21_6 = 1;

    if (f20_7 || f21_2 || f20_2 || f21_6) {
        g19 = serial_rx(0, 1);

        if (f21_2) {
            f21_2 = 0;
            if (g15 == 1) {
                f20_3 = 1;
                cfg[0] = g19;
                cmd[g16++] = 0x11;
                g17 ^= 0x11;
            } else {
                cmd[g16++] = g19;
                g17 ^= g19;
            }
        }

        if (f20_2 || f20_7 || f21_6) {
            g19 = serial_rx(0, 1);
            cmd[g16++] = g19;
            g17 ^= g19;

            if (f20_7) {
                f20_7 = 0;
                if (!(f21_6 || f20_2))
                    goto body;
                g19 = serial_rx(0, 1);
                cmd[g16++] = g19;
                g17 ^= g19;
            }

            if (f20_2) {
                f20_2 = 0;
                if (!f21_6)
                    goto body;
                g19 = serial_rx(0, 1);
                cmd[g16++] = g19;
                g17 ^= g19;
            }

            f21_6 = 0;
            if (g15 == 1) {
                if (g19 & 0x0F)
                    fatal(0xA1);
            } else {
                if ((g19 & 0x0F) == 0x0F)
                    f21_1 = 1;
            }
            goto again;
        }
    }

body:
    for (i = 0; i < g18; i++) {
        g19 = serial_rx(0, 1);
        cmd[g16++] = g19;
        g17 ^= g19;
    }
    if (f21_1)
        cmd[g16++] = g17;

    for (i = 0; i < g16; i++)
        serial_tx(2, cmd[i]);
}

/* 0x0589 */
void update_config(void)
{
    u8 i;
    u8 n;
    u16 mask;
    u16 bits;

    for (i = 0; i < 5; i++)
        serial_tx(1, cmd[i]);

    n = (u8)(cmd[4] + 3);
    for (i = 0; i < n; i++)
        rx[i] = serial_rx(0, 1);

    if (g0f == 5) {
        if (cmd[0] == 0xA0) {
            if (cfg_byte(0x1E) == 0 && cfg_byte(0x1D) == 0x80)
                goto after_type5;
            load_cfg();
            cfg[0x1D] = 0x80;
            cfg[0x1E] = 0x00;
            flash_write_cfg(CFG_SIZE);
        } else {
            if (cfg_byte(0x1E) == 0 && cfg_byte(0x1D) == 0x40)
                goto after_type5;
            load_cfg();
            cfg[0x1D] = 0x40;
            cfg[0x1E] = 0x00;
            flash_write_cfg(CFG_SIZE);
        }
    }

after_type5:
    if (g0f == 2) {
        if (rx[2] == 0x49 && rx[3] == 0x04 && rx[4] == 0x02) {
            f22_4 = 1;
            goto after_type2;
        }
        f22_4 = 0;

        f21_2 = 0;
        for (i = 0; i < 5; i++) {
            if (cfg_byte(6 + i) != rx[5 + i]) {
                f21_2 = 1;
                break;
            }
        }
        if (f21_2) {
            f21_2 = 0;
            load_cfg();
            for (i = 0; i < 5; i++)
                cfg[6 + i] = rx[5 + i];
            flash_write_cfg(CFG_SIZE);
        }
    }

after_type2:
    if (!f21_4)
        goto resend;

    if (g0e != 0)
        g0e--;

    if (g0e < 15)
        mask = (u16)1 << (g0e + 1);
    else
        mask = 0;
    bits = ((u16)cfg_byte(0x1D) << 8) | cfg_byte(0x1E);
    if ((bits & mask) == 0)
        goto resend;

    serial_tx(2, 0xB0);
    serial_tx(2, 0x08);

    if (cfg_byte(0x1F) == 0) {
        for (i = 0; i < 8; i++)
            serial_tx(2, cfg_byte(3 + i));
    } else {
        for (i = 0; i < 3; i++)
            serial_tx(2, cfg_byte(3 + i));
        for (i = 0x0A; i < 0x0F; i++)
            serial_tx(2, cmd[i]);
    }

    if (g0f == 8 && cmd[0] == 0xA0 && (!f22_3 || !f22_0)) {
        f21_0 = 1;
        g0b = 0x19;
        f21_5 = 1;
        send_pair(g0b, 0x91);
        return;
    }
    send_pair(0x00, 0x90);
    return;

resend:
    n = (u8)(cmd[4] + 3);
    for (i = 0; i < n; i++)
        serial_tx(2, rx[i]);
}
