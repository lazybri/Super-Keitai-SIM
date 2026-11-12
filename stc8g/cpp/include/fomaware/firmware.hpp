#pragma once

#include <array>
#include <cstddef>
#include <cstdint>

#include "fomaware/hal.hpp"

namespace fomaware {

/*
 * Portable C++17 reference implementation of the card-sticker firmware.
 *
 * It mirrors the command dispatch and APDU/EF handling of the STC8G C port.
 * The target firmware is C (Keil C51 cannot compile C++); this class is meant
 * for host-side simulation, regression tests and protocol experimentation.
 */
class Firmware {
public:
    explicit Firmware(IHal& hal);

    /* Power-on state: flags, timer reload values, initial host byte. */
    void reset();

    /* One main-loop iteration: consume one 5-byte host command and dispatch. */
    void step();

    /* Card-to-host framed transfer (0x3B sync, length/flags, checksum). */
    void frameReceive();

    bool halted() const { return halted_; }

private:
    /* Original RAM layout: cmd at 0x63, rx at 0x68. */
    std::uint8_t& C(std::size_t i) { return ram63_[i]; }
    std::uint8_t& R(std::size_t i) { return ram63_[5 + i]; }

    std::uint8_t cfgByte(std::uint8_t off) { return hal_.cfgRead(off); }
    void loadCfg();
    void flashWriteCfg(std::uint8_t len);

    void tx(std::uint8_t mask, std::uint8_t value);
    std::uint8_t rxByte(std::uint8_t outMask, std::uint8_t inMask);
    void sendPair(std::uint8_t a, std::uint8_t b);
    void sendResponse(std::uint8_t status, std::uint8_t param);
    void fatal(std::uint8_t code);

    /* Handlers, named after the reconstructed C functions. */
    void readBinary();
    void updateBinary();
    void selectEf();
    void getResponse();
    void readRecord();
    void cardCmdProbe();
    void cardTransfer();
    void efRead();
    void efRead2();
    void verifyCmd();
    void statusCheck();
    void efByte(std::uint8_t off);
    void sendRecord(std::uint8_t a, std::uint8_t b);
    void efTemplate();
    void cmd43();
    void updateConfig();
    void rbCfgBlock();

    IHal& hal_;
    std::array<std::uint8_t, 0x30> ram63_{};
    std::array<std::uint8_t, 0x31> cfg_{};

    std::uint8_t g08_{0};
    std::uint8_t g09_{0};
    std::uint8_t g0a_{0};
    std::uint8_t g0b_{0};
    std::uint8_t g0e_{0};
    std::uint8_t g0f_{0};
    std::uint8_t g10_{0};
    std::uint8_t g11_{0};
    std::uint8_t g12_{0};
    std::uint8_t g13_{0};
    std::uint8_t g14_{0};
    std::uint8_t g15_{0};
    std::uint8_t g16_{0};
    std::uint8_t g17_{0};
    std::uint8_t g18_{0};
    std::uint8_t g19_{0};
    std::uint8_t g1a_{0};
    std::uint8_t g1b_{0};

    bool f20_0_{false}, f20_1_{false}, f20_2_{false}, f20_3_{false};
    bool f20_4_{false}, f20_5_{false}, f20_6_{false}, f20_7_{false};
    bool f21_0_{false}, f21_1_{false}, f21_2_{false}, f21_3_{false};
    bool f21_4_{false}, f21_5_{false}, f21_6_{false}, f21_7_{false};
    bool f22_0_{false}, f22_1_{false}, f22_2_{false}, f22_3_{false};
    bool f22_4_{false}, f22_5_{false};

    bool halted_{false};
};

} // namespace fomaware
