#include <array>
#include <cassert>
#include <cstdint>
#include <deque>
#include <iostream>
#include <vector>

#include "fomaware/firmware.hpp"
#include "fomaware/tables.hpp"

using namespace fomaware;

namespace {

class MockHal final : public IHal {
public:
    static constexpr std::uint16_t kCfgBase = 0x1E00;

    explicit MockHal(std::uint8_t type = 1)
    {
        flash.fill(0xFF);
        flash[kCfgBase + 0x15] = 0x00; /* UART logging off */
        flash[kCfgBase + 0x19] = type; /* record type */
        flash[kCfgBase + 0x1A] = 0x00; /* f22_2 off */
        flash[kCfgBase + 0x1C] = 0x00; /* custom mode off */
        flash[kCfgBase + 0x1D] = 0x00;
        flash[kCfgBase + 0x1E] = 0x00;
        flash[kCfgBase + 0x1F] = 0x00;
        flash[kCfgBase + 0x20] = 0xFF;
        flash[kCfgBase + 0x21] = 0x01;
        flash[kCfgBase + 0x22] = 0x01;
    }

    void sendHost(std::uint8_t value) override { hostTx.push_back(value); }
    void sendCard(std::uint8_t value) override { cardTx.push_back(value); }

    std::uint8_t recvHost() override
    {
        assert(!hostRx.empty());
        const auto v = hostRx.front();
        hostRx.pop_front();
        return v;
    }

    std::uint8_t recvCard() override
    {
        assert(!cardRx.empty());
        const auto v = cardRx.front();
        cardRx.pop_front();
        return v;
    }

    void delayCycles(std::uint8_t) override {}
    void cardReset(bool level) override { lastReset = level; }

    std::uint8_t cfgRead(std::uint8_t off) override
    {
        return flash[kCfgBase + off];
    }

    void cfgWrite(const std::uint8_t* data, std::size_t len) override
    {
        for (std::size_t i = 0; i < len; ++i)
            flash[kCfgBase + i] = data[i];
    }

    void fatal(std::uint8_t code) override
    {
        fatalCalled = true;
        fatalCode = code;
    }

    std::deque<std::uint8_t> hostRx;
    std::deque<std::uint8_t> cardRx;
    std::vector<std::uint8_t> hostTx;
    std::vector<std::uint8_t> cardTx;
    std::array<std::uint8_t, 0x2000> flash{};
    bool lastReset{false};
    bool fatalCalled{false};
    std::uint8_t fatalCode{0};
};

int failures = 0;

#define CHECK(cond)                                                          \
    do {                                                                     \
        if (!(cond)) {                                                       \
            std::cerr << __FILE__ << ":" << __LINE__ << ": CHECK failed: "   \
                      << #cond << "\n";                                      \
            ++failures;                                                      \
        }                                                                    \
    } while (0)

void run5(Firmware& fw, MockHal& hal,
          std::array<std::uint8_t, 5> command,
          std::vector<std::uint8_t> hostExtra = {},
          std::vector<std::uint8_t> cardBytes = {})
{
    hal.hostRx.clear();
    hal.cardRx.clear();
    hal.hostTx.clear();
    hal.cardTx.clear();
    for (auto v : command)
        hal.hostRx.push_back(v);
    for (auto v : hostExtra)
        hal.hostRx.push_back(v);
    for (auto v : cardBytes)
        hal.cardRx.push_back(v);
    fw.step();
}

void selectFid(Firmware& fw, MockHal& hal, std::uint8_t cla,
               std::uint8_t hi, std::uint8_t lo)
{
    hal.hostRx.clear();
    hal.cardRx.clear();
    hal.hostTx.clear();
    hal.cardTx.clear();
    hal.hostRx = {cla, 0xA4, 0x00, 0x00, 0x02, hi, lo};
    hal.cardRx = {0xA4, 0x90, 0x00}; /* echo, status */
    fw.step();
}

void testIccid()
{
    MockHal hal(1);
    Firmware fw(hal);
    fw.reset();
    hal.hostTx.clear();

    selectFid(fw, hal, 0xA0, 0x2F, 0xE2);
    CHECK(hal.hostTx == std::vector<std::uint8_t>({0x9F, 0x0F}));

    run5(fw, hal, {0xA0, 0xB0, 0x00, 0x00, 0x0A});
    CHECK(hal.hostTx == std::vector<std::uint8_t>(
                            tables::tbl_db5.begin(), tables::tbl_db5.end()));
}

void testEfAd()
{
    MockHal hal(1);
    Firmware fw(hal);
    fw.reset();
    hal.hostTx.clear();

    selectFid(fw, hal, 0xA0, 0x6F, 0xAD);
    CHECK(hal.hostTx == std::vector<std::uint8_t>({0x9F, 0x0F}));

    run5(fw, hal, {0xA0, 0xB0, 0x00, 0x00, 0x04});
    CHECK(hal.hostTx == std::vector<std::uint8_t>(
                            tables::tbl_df8.begin(), tables::tbl_df8.end()));
}

void testMsisdn()
{
    MockHal hal(1);
    Firmware fw(hal);
    fw.reset();
    hal.hostTx.clear();

    selectFid(fw, hal, 0xA0, 0x6F, 0x40);
    CHECK(hal.hostTx == std::vector<std::uint8_t>({0x9F, 0x0F}));

    run5(fw, hal, {0xA0, 0xB2, 0x01, 0x00, 0x14});
    std::vector<std::uint8_t> expected;
    expected.push_back(0xB2);
    for (int i = 0; i < 6; ++i)
        expected.push_back(0xFF);
    expected.insert(expected.end(), tables::tbl_dc2.begin(), tables::tbl_dc2.end());
    expected.push_back(0x90);
    expected.push_back(0x00);
    CHECK(hal.hostTx == expected);
}

void testSstAndGetResponse()
{
    MockHal hal(1); /* type 1 => 6F38 sets f20_6 */
    Firmware fw(hal);
    fw.reset();
    hal.hostTx.clear();

    selectFid(fw, hal, 0xA0, 0x6F, 0x38);
    CHECK(hal.hostTx == std::vector<std::uint8_t>({0x90, 0x00}));

    run5(fw, hal, {0xA0, 0xB0, 0x00, 0x00, 0x10});
    CHECK(hal.hostTx == std::vector<std::uint8_t>(
                            tables::tbl_de2.begin(), tables::tbl_de2.end()));

    run5(fw, hal, {0xA0, 0xC0, 0x00, 0x00, 0x00});
    CHECK(hal.hostTx == std::vector<std::uint8_t>(
                            tables::tbl_dd0.begin(), tables::tbl_dd0.end()));
}

void testLociGetResponse()
{
    MockHal hal(8); /* type 8 => 6F7E sets f21_3 */
    Firmware fw(hal);
    fw.reset();
    hal.hostTx.clear();

    selectFid(fw, hal, 0xA0, 0x6F, 0x7E);
    CHECK(hal.hostTx == std::vector<std::uint8_t>({0x9F, 0x0F}));

    run5(fw, hal, {0xA0, 0xC0, 0x00, 0x00, 0x00}, {},
          {0x11, 0x12, 0x13, 0x14, 0x15, 0x16, 0x17});

    std::vector<std::uint8_t> expected = {0x60, 0x60};
    expected.insert(expected.end(), tables::tbl_dff.begin(), tables::tbl_dff.end());
    CHECK(hal.hostTx == expected);
    CHECK(hal.cardTx == std::vector<std::uint8_t>(
                            tables::tbl_e23.begin(), tables::tbl_e23.begin() + 5));
}

void testCmd43EfByte()
{
    MockHal hal(1);
    Firmware fw(hal);
    fw.reset();
    hal.hostTx.clear();

    run5(fw, hal, {0x43, 0x57, 0x02, 0xAA, 0x00});
    CHECK(hal.hostTx == std::vector<std::uint8_t>({0x90, 0x00}));

    run5(fw, hal, {0x43, 0x57, 0x01, 0x00, 0x00});
    CHECK(hal.hostTx == std::vector<std::uint8_t>({0x57, 0xAA, 0x90, 0x00}));
}

void testFrameReceive()
{
    MockHal hal(1);
    Firmware fw(hal);
    fw.reset();
    hal.hostTx.clear();
    hal.cardRx = {0x3B, 0x02, 0xAA, 0xBB};
    fw.frameReceive();
    CHECK(hal.hostTx == std::vector<std::uint8_t>({0x02, 0xAA, 0xBB}));
    CHECK(hal.lastReset);
}

void testUnknownIns()
{
    MockHal hal(1);
    Firmware fw(hal);
    fw.reset();
    hal.hostTx.clear();
    run5(fw, hal, {0xA0, 0xFF, 0x00, 0x00, 0x00});
    CHECK(fw.halted());
    CHECK(hal.fatalCalled);
    CHECK(hal.fatalCode == 0xF1);
}

} // namespace

int main()
{
    testIccid();
    testEfAd();
    testMsisdn();
    testSstAndGetResponse();
    testLociGetResponse();
    testCmd43EfByte();
    testFrameReceive();
    testUnknownIns();

    if (failures == 0) {
        std::cout << "all tests passed\n";
        return 0;
    }
    std::cerr << failures << " check(s) failed\n";
    return 1;
}
