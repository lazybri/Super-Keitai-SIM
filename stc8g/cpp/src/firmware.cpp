#include "fomaware/firmware.hpp"

#include <algorithm>

#include "fomaware/tables.hpp"

namespace fomaware {

namespace T = tables;

Firmware::Firmware(IHal& hal) : hal_(hal) {}

void Firmware::reset()
{
    halted_ = false;
    ram63_.fill(0);
    cfg_.fill(0);

    g08_ = 0xFE;
    g09_ = 0x8C;
    g0a_ = 0xA3;
    f21_2_ = false;
    f20_7_ = false;
    f20_2_ = false;
    f21_6_ = false;

    hal_.cardReset(false);
    tx(2, 0x3B);                /* initial host sync */

    f21_1_ = false;
    f20_3_ = false;
    f20_1_ = false;
    g13_ = 0x17;

    f21_7_ = cfgByte(0x15) != 0; /* UART logging */
    f20_4_ = false;
    f22_1_ = false;
}

void Firmware::tx(std::uint8_t mask, std::uint8_t value)
{
    if (f20_7_) {               /* hardware UART path */
        hal_.sendHost(value);
        return;
    }
    if (mask & 0x01)
        hal_.sendCard(value);
    if (mask & 0x02)
        hal_.sendHost(value);
}

std::uint8_t Firmware::rxByte(std::uint8_t outMask, std::uint8_t inMask)
{
    (void)outMask;              /* clock/echo line is irrelevant at byte level */
    if (inMask & 0x01)
        return hal_.recvCard();
    return hal_.recvHost();
}

void Firmware::sendPair(std::uint8_t a, std::uint8_t b)
{
    tx(2, b);
    tx(2, a);
}

void Firmware::sendResponse(std::uint8_t status, std::uint8_t param)
{
    g19_ = status;
    g1a_ = param;

    if (status == 0x90 || status == 0x91) {
        if (f22_2_) {
            sendPair(0x00, 0x90);
            return;
        }
        if (g0b_) {
            sendPair(g0b_, 0x91);
            return;
        }
    }
    sendPair(g1a_, g19_);
}

void Firmware::fatal(std::uint8_t code)
{
    halted_ = true;
    hal_.fatal(code);
}

void Firmware::loadCfg()
{
    for (std::uint8_t i = 0; i < 0x31; ++i)
        cfg_[i] = cfgByte(i);
}

void Firmware::flashWriteCfg(std::uint8_t len)
{
    hal_.cfgWrite(cfg_.data(), len);
}

void Firmware::step()
{
    if (halted_)
        return;

    g14_ = 0;
    do {
        C(g14_) = hal_.recvHost();
        ++g14_;
    } while (g14_ < 3);

    if (C(0) == 0xFF) {
        if (C(1) == 0x00) {
            hal_.delayCycles(2);
            for (g14_ = 0; g14_ < 3; ++g14_)
                tx(2, C(g14_));
        } else {
            C(3) = hal_.recvHost();
            hal_.delayCycles(2);
            for (g14_ = 0; g14_ < 4; ++g14_)
                tx(2, C(g14_));
        }
        return;
    }

    C(3) = hal_.recvHost();
    C(4) = hal_.recvHost();

    if (f20_4_) {
        halted_ = true;
        return;
    }

    if (!f22_1_) {
        g0f_ = cfgByte(0x19);
        g0e_ = 0x10;
        g12_ = 0;
        f22_3_ = false;
        f22_0_ = false;
        f21_5_ = false;
        f21_4_ = true;
        g0b_ = 0;
        f20_0_ = false;
        f21_0_ = cfgByte(0x1C) != 0;
        f22_2_ = cfgByte(0x1A) != 0;
        f22_1_ = true;
    }

    if (C(0) == 0x43) {
        cmd43();
        return;
    }

    switch (C(1)) {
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
        cardTransfer();
        break;
    case 0x10:
    case 0x14:
    case 0xC2:
        efRead();
        break;
    case 0x12:
        efRead2();
        break;
    case 0x20:
        verifyCmd();
        break;
    case 0x70:
    case 0x84:
        cardCmdProbe();
        break;
    case 0xA4:
        selectEf();
        break;
    case 0xB0:
        readBinary();
        break;
    case 0xB2:
        readRecord();
        break;
    case 0xC0:
        getResponse();
        break;
    case 0xD6:
        updateBinary();
        break;
    case 0xF2:
        statusCheck();
        break;
    default:
        fatal(0xF1);
        break;
    }
}

void Firmware::cardCmdProbe()
{
    for (std::uint8_t i = 0; i < 5; ++i)
        tx(1, C(i));

    do {
        g17_ = rxByte(2, 1);
    } while (g17_ == 0x60);

    if (g17_ != C(1)) {
        rxByte(2, 1);
        return;
    }

    if (C(4) != 0) {
        for (std::uint8_t i = 0; i < C(4); ++i)
            rxByte(2, 1);

        do {
            g17_ = rxByte(0, 1);
        } while (g17_ == 0x60);
        g18_ = rxByte(0, 1);
        sendResponse(g17_, g18_);
        return;
    }

    g17_ = rxByte(2, 1);
    for (;;) {
        g18_ = rxByte(2, 1);
        if (g17_ == 0x61)
            return;
        if (g17_ == 0x90 && g18_ == 0x00)
            return;
        g17_ = g18_;
    }
}

void Firmware::cardTransfer()
{
    for (std::uint8_t i = 0; i < 5; ++i)
        tx(1, C(i));

    do {
        g17_ = rxByte(2, 1);
    } while (g17_ == 0x60);

    if (g17_ != C(1)) {
        rxByte(2, 1);
        return;
    }

    for (std::uint8_t i = 0; i < C(4); ++i)
        rxByte(1, 2);

    if (f20_1_) {
        do {
            g17_ = rxByte(2, 1);
        } while (g17_ == 0x60);
        rxByte(2, 1);
        return;
    }

    do {
        g17_ = rxByte(0, 1);
    } while (g17_ == 0x60);
    const std::uint8_t b = rxByte(0, 1);
    sendResponse(g17_, b);
}

void Firmware::efByte(std::uint8_t off)
{
    if (C(2) == 1) {
        tx(2, C(1));
        tx(2, cfg_[0x23 + off]);
    } else if (C(2) == 2) {
        cfg_[0x23 + off] = C(3);
    }
    sendPair(0x00, 0x90);
}

void Firmware::sendRecord(std::uint8_t a, std::uint8_t b)
{
    g15_ = a;
    g16_ = b;
    g18_ = C(1);
    tx(2, g18_);

    if (C(2) == 1) {
        for (std::uint8_t i = 0; i < g16_; ++i)
            tx(2, cfg_[0x23 + g15_ + i]);
    } else if (C(2) == 2) {
        for (std::uint8_t i = 0; i < g16_; ++i)
            cfg_[0x23 + g15_ + i] = rxByte(0, 2);
        hal_.delayCycles(2);
    }
    sendPair(0x00, 0x90);
}

void Firmware::efTemplate()
{
    if (C(2) == 1) {
        efByte(0x19);
        return;
    }

    g15_ = 0;
    for (;;) {
        if (T::tbl_e28[g15_ * 10] == C(3)) {
            g16_ = g15_;
            break;
        }
        if (++g15_ == 9)
            break;
    }

    if (g15_ == 9) {
        sendPair(0x04, 0x94);
        return;
    }

    for (std::uint8_t i = 0; i < 10; ++i)
        cfg_[0x19 + i] = T::tbl_e28[g16_ * 10 + i];
    for (std::uint8_t i = 0; i < 14; ++i)
        cfg_[0x23 + i] = 0xFF;

    sendPair(0x00, 0x90);
}

void Firmware::rbCfgBlock()
{
    if ((cfgByte(0x0B) & cfgByte(0x0C)) == 0) {
        cardCmdProbe();
        return;
    }

    tx(2, 0xB0);
    for (std::uint8_t i = 0; i < 9; ++i)
        tx(2, cfgByte(0x0B + i));
    tx(2, 0x00);
    tx(2, 0x00);
    sendPair(0x00, 0x90);
}

void Firmware::readBinary()
{
    if (C(0) & 0x01) {
        cardCmdProbe();
        return;
    }

    if (f20_6_ && !f22_4_) {
        hal_.delayCycles(2);
        if (C(0) != 0xA0) {
            for (std::uint8_t i = 0; i < 6; ++i)
                tx(2, T::tbl_df2[i]);
            if (C(4) > 5) {
                const std::uint8_t n = static_cast<std::uint8_t>(C(4) - 5);
                for (std::uint8_t i = 0; i < n; ++i)
                    tx(2, 0x00);
            }
            sendResponse(0x90, 0x00);
            return;
        }
        for (std::uint8_t i = 0; i < 0x10; ++i)
            tx(2, T::tbl_de2[i]);
        return;
    }

    if (f20_5_) {
        hal_.delayCycles(2);
        tx(2, 0xB0);
        for (std::uint8_t i = 0; i < 0x0E; ++i)
            tx(2, cfgByte(0x23 + i));
        tx(2, 0x90);
        tx(2, 0x00);
        return;
    }

    if (cfgByte(0x20) != 0 && g10_ == 0x2F && g11_ == 0xE2) {
        hal_.delayCycles(2);
        for (std::uint8_t i = 0; i < 0x0D; ++i)
            tx(2, T::tbl_db5[i]);
        return;
    }

    if (C(2) == 0x87) {
        updateConfig();
        return;
    }
    if (g10_ != 0x6F) {
        cardCmdProbe();
        return;
    }

    switch (g11_) {
    case 0x07:
        updateConfig();
        return;
    case 0xAD:
        if (C(4) != 4) {
            cardCmdProbe();
            return;
        }
        hal_.delayCycles(2);
        for (std::uint8_t i = 0; i < 7; ++i)
            tx(2, T::tbl_df8[i]);
        return;
    case 0x7B:
        if (g0f_ != 2) {
            cardCmdProbe();
            return;
        }
        hal_.delayCycles(2);
        tx(2, 0xB0);
        for (std::uint8_t i = 0; i < C(4); ++i)
            tx(2, 0xFF);
        sendResponse(0x90, 0x00);
        return;
    case 0xAE:
        if (!f22_2_) {
            cardCmdProbe();
            return;
        }
        hal_.delayCycles(2);
        for (std::uint8_t i = 0; i < 4; ++i)
            tx(2, T::tbl_dad[i]);
        return;
    case 0x31:
        if (cfgByte(0x21) == 0) {
            cardCmdProbe();
            return;
        }
        hal_.delayCycles(2);
        for (std::uint8_t i = 0; i < 4; ++i)
            tx(2, T::tbl_dad[4 + i]);
        return;
    case 0x48:
        if (!f21_5_) {
            cardCmdProbe();
            return;
        }
        hal_.delayCycles(2);
        tx(2, 0xB0);
        for (std::uint8_t i = 0; i < C(4); ++i)
            tx(2, 0x00);
        sendResponse(0x90, 0x00);
        return;
    case 0x7E: {
        if (cfgByte(0x21) == 0) {
            cardCmdProbe();
            return;
        }
        if (!f21_4_) {
            cardCmdProbe();
            return;
        }

        for (std::uint8_t i = 0; i < 5; ++i)
            tx(1, C(i));
        const std::uint8_t n = static_cast<std::uint8_t>(C(4) + 3);
        for (std::uint8_t i = 0; i < n; ++i)
            R(i) = rxByte(0, 1);

        if (static_cast<std::uint8_t>(R(1) & R(2) & R(3) & R(4)) != 0xFF) {
            f22_3_ = true;
            if ((R(8) | R(9)) == 0 ||
                static_cast<std::uint8_t>(R(8) & R(9)) == 0xFF) {
                for (std::uint8_t i = 0; i < 8; ++i)
                    tx(2, R(i));
                tx(2, cfgByte(0x12));
                tx(2, cfgByte(0x13));
                tx(2, 0x00);
                tx(2, 0x00);
                sendPair(0x00, 0x90);
                return;
            }
            if (R(10) == 0 || R(11) == 0) {
                cardCmdProbe();
                return;
            }
            for (std::uint8_t i = 0; i < 0x0A; ++i)
                tx(2, R(i));
            tx(2, 0x00);
            tx(2, 0x00);
            sendPair(0x00, 0x90);
            return;
        }
        rbCfgBlock();
        return;
    }
    default:
        cardCmdProbe();
        return;
    }
}

void Firmware::getResponse()
{
    if (f20_6_) {
        if (C(0) != 0xA0) {
            cardCmdProbe();
            return;
        }
        hal_.delayCycles(2);
        for (std::uint8_t i = 0; i < 0x12; ++i)
            tx(2, T::tbl_dd0[i]);
        return;
    }

    if (f20_5_) {
        hal_.delayCycles(2);
        for (std::uint8_t i = 0; i < 0x12; ++i)
            tx(2, T::tbl_e11[i]);
        return;
    }

    if (!f21_3_) {
        cardCmdProbe();
        return;
    }
    if (g12_ < 0xFF)
        ++g12_;
    if (g12_ != 1) {
        cardCmdProbe();
        return;
    }

    hal_.delayCycles(2);
    tx(2, 0x60);
    for (std::uint8_t i = 0; i < 5; ++i)
        tx(1, T::tbl_e23[i]);
    for (std::uint8_t i = 0; i < 7; ++i)
        R(5 + i) = rxByte(0, 1);

    if (static_cast<std::uint8_t>(R(6) & R(7) & R(8) & R(9)) != 0xFF)
        f22_3_ = true;

    if (C(0) == 0xA0) {
        tx(2, 0x60);
        for (std::uint8_t i = 0; i < 4; ++i)
            R(6 + i) = cfgByte(0x23 + i);
        if (static_cast<std::uint8_t>(R(6) & R(7) & R(8) & R(9)) != 0xFF)
            f22_0_ = true;
    }

    for (std::uint8_t i = 0; i < 0x12; ++i)
        tx(2, T::tbl_dff[i]);
}

void Firmware::updateBinary()
{
    if (f20_5_) {
        hal_.delayCycles(2);
        tx(2, 0xD6);
        for (std::uint8_t i = 0; i < 0x0E; ++i)
            R(i) = rxByte(0, 2);

        loadCfg();
        for (std::uint8_t i = 0; i < 0x0E; ++i)
            cfg_[0x23 + i] = R(i);
        flashWriteCfg(0x31);

        if (f21_5_ &&
            static_cast<std::uint8_t>(R(0) & R(1) & R(2) & R(3)) != 0xFF)
            f20_4_ = true;
        sendPair(0x00, 0x90);
        return;
    }

    if (cfgByte(0x21) == 0 || g10_ != 0x6F || g11_ != 0x7E) {
        cardCmdProbe();
        return;
    }

    for (std::uint8_t i = 0; i < 5; ++i)
        tx(1, C(i));
    rxByte(2, 1);

    for (std::uint8_t i = 0; i < C(4); ++i)
        R(i) = rxByte(0, 2);

    if (C(3) == 0) {
        if (static_cast<std::uint8_t>(R(0) & R(1) & R(2) & R(3)) != 0xFF) {
            f22_3_ = true;
            loadCfg();
            const std::uint8_t m = C(4) >= 9 ? 9 : C(4);
            for (std::uint8_t i = 0; i < m; ++i)
                cfg_[0x0B + i] = R(i);
            flashWriteCfg(0x31);
        } else if (f22_3_) {
            f22_3_ = false;
            if (g0f_ == 1 || g0f_ == 8) {
                f20_4_ = true;
            } else {
                f21_0_ = true;
                g0b_ = 0x0B;
            }
        }
    } else if (static_cast<std::uint8_t>(C(3) + C(4)) < 10) {
        loadCfg();
        g16_ = C(3);
        for (std::uint8_t i = 0; i < C(4); ++i)
            cfg_[0x0B + g16_ + i] = R(i);
        flashWriteCfg(0x31);
    }

    for (std::uint8_t i = 0; i < C(4); ++i)
        tx(1, R(i));
    rxByte(0, 1);
    rxByte(0, 1);
    sendPair(0x00, 0x90);
}

void Firmware::readRecord()
{
    if (C(0) & 0x01) {
        cardCmdProbe();
        return;
    }
    if (cfgByte(0x22) == 0) {
        cardCmdProbe();
        return;
    }
    if (g10_ != 0x6F || g11_ != 0x40) {
        cardCmdProbe();
        return;
    }
    if (C(2) != 1) {
        cardCmdProbe();
        return;
    }

    hal_.delayCycles(2);
    tx(2, C(1));

    const std::uint8_t n = static_cast<std::uint8_t>(C(4) - 14);
    for (std::uint8_t i = 0; i < n; ++i)
        tx(2, 0xFF);
    for (std::uint8_t i = 0; i < 0x0E; ++i)
        tx(2, T::tbl_dc2[i]);

    sendResponse(0x90, 0x00);
}

void Firmware::selectEf()
{
    std::uint8_t b = 0;

    g16_ = C(4);
    for (std::uint8_t i = 0; i < 5; ++i)
        tx(1, C(i));

    do {
        b = rxByte(2, 1);
    } while (b == 0x60);

    if (b != C(1)) {
        rxByte(2, 1);
        return;
    }

    for (std::uint8_t i = 0; i < g16_; ++i)
        R(i) = rxByte(0, 2);

    if (C(2) == 4) {
        g10_ = 0;
        g11_ = 0;
    } else {
        g10_ = R(g16_ - 2);
        g11_ = R(g16_ - 1);
    }

    f20_6_ = false;
    f21_3_ = false;
    f20_5_ = false;

    if (g10_ == 0x6F) {
        if (g11_ == 0x38) {
            if (g0f_ == 1 || g0f_ == 2 || g0f_ == 6)
                f20_6_ = true;
        } else if (g11_ == 0x7E) {
            if (g0f_ == 8)
                f21_3_ = true;
        } else if (g11_ == 0x53) {
            if (C(0) == 0xA0 && g0f_ == 8)
                f20_5_ = true;
        }
    }

    for (std::uint8_t i = 0; i < g16_; ++i)
        tx(1, R(i));

    do {
        b = rxByte(2, 1);
    } while (b == 0x60);
    R(g16_) = b;
    R(g16_ + 1) = rxByte(2, 1);

    if (C(0) != 0xA0) {
        sendPair(R(g16_ + 1), R(g16_));
        return;
    }
    if (f20_5_ || !f20_6_) {
        sendPair(0x0F, 0x9F);
        return;
    }
    sendPair(R(g16_ + 1), R(g16_));
}

void Firmware::statusCheck()
{
    if (g0f_ == 1 && C(4) == 0) {
        if (C(0) == 0xA0) {
            hal_.delayCycles(2);
            sendPair(0x00, 0x90);
            return;
        }
        if (!f21_1_ && C(0) == 0x80) {
            hal_.delayCycles(2);
            sendPair(0x00, 0x6E);
            return;
        }
    }
    cardCmdProbe();
}

void Firmware::verifyCmd()
{
    if (cfgByte(0x21) != 0) {
        if (C(0) == 0xA0 ||
            (C(0) == 0x00 && C(4) == 8))
            f21_4_ = false;
    }
    cardTransfer();
}

void Firmware::efRead()
{
    if (!f21_0_) {
        if (cfgByte(0x1B) != 0) {
            /* plain */
        } else {
            f20_1_ = true;
            cardTransfer();
            f20_1_ = false;
            return;
        }
    } else {
        if (C(1) == 0x10 && !f20_0_ && cfgByte(0x1B) == 0) {
            cardTransfer();
            return;
        }
    }

    g16_ = C(4);
    hal_.delayCycles(2);
    tx(2, C(1));
    for (std::uint8_t i = 0; i < g16_; ++i)
        R(i) = rxByte(0, 2);
    hal_.delayCycles(2);

    if (C(1) == 0x10) {
        g0b_ = 0x25;
        if (f21_0_ && !f20_0_)
            g0b_ = 0x19;
        sendPair(g0b_, 0x91);
        return;
    }
    sendPair(0x00, 0x90);
}

void Firmware::efRead2()
{
    hal_.delayCycles(2);

    if (f21_0_ && !f20_0_) {
        if (g0f_ == 8 || g0f_ == 4) {
            for (std::uint8_t i = 0; i < 0x1C; ++i)
                tx(2, T::tbl_eaa[i]);
        } else {
            for (std::uint8_t i = 0; i < 0x0E; ++i)
                tx(2, T::tbl_ec6[i]);
        }
        g0b_ = 0;
        f20_0_ = true;
        return;
    }

    if (cfgByte(0x1B) != 0) {
        for (std::uint8_t i = 0; i < 0x28; ++i)
            tx(2, T::tbl_e82[i]);
        g0b_ = 0;
        return;
    }
    cardCmdProbe();
}

void Firmware::cmd43()
{
    if (!f20_2_) {
        loadCfg();
        f20_2_ = true;
    }
    hal_.delayCycles(2);

    switch (C(1)) {
    case 0x11:
        flashWriteCfg(0x31);
        f20_2_ = false;
        sendPair(0x00, 0x90);
        break;
    case 0x22:
        sendPair(0x00, 0x90);
        break;
    case 0x33:
        /* external 0x1A00 routine is not part of the image */
        break;
    case 0x51:
        efTemplate();
        break;
    case 0x52:
        efByte(0x02);
        break;
    case 0x53:
        efByte(0x14);
        break;
    case 0x54:
        sendRecord(0x03, 0x08);
        break;
    case 0x55:
        sendRecord(0x1D, 0x02);
        break;
    case 0x56:
        efByte(0x1F);
        break;
    case 0x57:
        efByte(0x01);
        break;
    case 0x58:
        sendRecord(0x16, 0x03);
        break;
    case 0x59:
        efByte(0x15);
        break;
    case 0x5A:
        efByte(0x1A);
        break;
    case 0x5B:
        efByte(0x1B);
        break;
    default:
        break;
    }
}

void Firmware::updateConfig()
{
    for (std::uint8_t i = 0; i < 5; ++i)
        tx(1, C(i));

    std::uint8_t n = static_cast<std::uint8_t>(C(4) + 3);
    for (std::uint8_t i = 0; i < n; ++i)
        R(i) = rxByte(0, 1);

    if (g0f_ == 5) {
        if (C(0) == 0xA0) {
            if (!(cfgByte(0x1E) == 0 && cfgByte(0x1D) == 0x80)) {
                loadCfg();
                cfg_[0x1D] = 0x80;
                cfg_[0x1E] = 0x00;
                flashWriteCfg(0x31);
            }
        } else {
            if (!(cfgByte(0x1E) == 0 && cfgByte(0x1D) == 0x40)) {
                loadCfg();
                cfg_[0x1D] = 0x40;
                cfg_[0x1E] = 0x00;
                flashWriteCfg(0x31);
            }
        }
    }

    if (g0f_ == 2) {
        if (R(2) == 0x49 && R(3) == 0x04 && R(4) == 0x02) {
            f22_4_ = true;
        } else {
            f22_4_ = false;
            f21_2_ = false;
            for (std::uint8_t i = 0; i < 5; ++i) {
                if (cfgByte(6 + i) != R(5 + i)) {
                    f21_2_ = true;
                    break;
                }
            }
            if (f21_2_) {
                f21_2_ = false;
                loadCfg();
                for (std::uint8_t i = 0; i < 5; ++i)
                    cfg_[6 + i] = R(5 + i);
                flashWriteCfg(0x31);
            }
        }
    }

    bool resend = !f21_4_;
    std::uint16_t mask = 0;
    if (!resend) {
        if (g0e_ != 0)
            --g0e_;
        if (g0e_ < 15)
            mask = static_cast<std::uint16_t>(1u << (g0e_ + 1));
        else
            mask = 0;
        const std::uint16_t bits =
            (static_cast<std::uint16_t>(cfgByte(0x1D)) << 8) | cfgByte(0x1E);
        if ((bits & mask) == 0)
            resend = true;
    }

    if (resend) {
        n = static_cast<std::uint8_t>(C(4) + 3);
        for (std::uint8_t i = 0; i < n; ++i)
            tx(2, R(i));
        return;
    }

    tx(2, 0xB0);
    tx(2, 0x08);
    if (cfgByte(0x1F) == 0) {
        for (std::uint8_t i = 0; i < 8; ++i)
            tx(2, cfgByte(3 + i));
    } else {
        for (std::uint8_t i = 0; i < 3; ++i)
            tx(2, cfgByte(3 + i));
        for (std::uint8_t i = 0x0A; i < 0x0F; ++i)
            tx(2, C(i));
    }

    if (g0f_ == 8 && C(0) == 0xA0 && (!f22_3_ || !f22_0_)) {
        f21_0_ = true;
        g0b_ = 0x19;
        f21_5_ = true;
        sendPair(g0b_, 0x91);
        return;
    }
    sendPair(0x00, 0x90);
}

void Firmware::frameReceive()
{
    hal_.cardReset(true);

    std::uint8_t i;
    g16_ = 0;
    g15_ = 0;

    do {
        g19_ = hal_.recvCard();
    } while (g19_ != 0x3B);

    g19_ = hal_.recvCard();
    g17_ = g19_;
    C(g16_++) = g19_;
    g18_ = g19_ & 0x0F;

again:
    ++g15_;
    if (g19_ & 0x10) f21_2_ = true;
    if (g19_ & 0x20) f20_7_ = true;
    if (g19_ & 0x40) f20_2_ = true;
    if (g19_ & 0x80) f21_6_ = true;

    if (f20_7_ || f21_2_ || f20_2_ || f21_6_) {
        g19_ = hal_.recvCard();

        if (f21_2_) {
            f21_2_ = false;
            if (g15_ == 1) {
                f20_3_ = true;
                cfg_[0] = g19_;
                C(g16_++) = 0x11;
                g17_ ^= 0x11;
            } else {
                C(g16_++) = g19_;
                g17_ ^= g19_;
            }
        }

        if (f20_2_ || f20_7_ || f21_6_) {
            g19_ = hal_.recvCard();
            C(g16_++) = g19_;
            g17_ ^= g19_;

            if (f20_7_) {
                f20_7_ = false;
                if (!(f21_6_ || f20_2_))
                    goto body;
                g19_ = hal_.recvCard();
                C(g16_++) = g19_;
                g17_ ^= g19_;
            }

            if (f20_2_) {
                f20_2_ = false;
                if (!f21_6_)
                    goto body;
                g19_ = hal_.recvCard();
                C(g16_++) = g19_;
                g17_ ^= g19_;
            }

            f21_6_ = false;
            if (g15_ == 1) {
                if (g19_ & 0x0F)
                    fatal(0xA1);
            } else {
                if ((g19_ & 0x0F) == 0x0F)
                    f21_1_ = true;
            }
            goto again;
        }
    }

body:
    for (i = 0; i < g18_; ++i) {
        g19_ = hal_.recvCard();
        C(g16_++) = g19_;
        g17_ ^= g19_;
    }
    if (f21_1_)
        C(g16_++) = g17_;

    for (i = 0; i < g16_; ++i)
        tx(2, C(i));
}

} // namespace fomaware
