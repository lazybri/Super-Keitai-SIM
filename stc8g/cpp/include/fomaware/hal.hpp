#pragma once

#include <cstddef>
#include <cstdint>

namespace fomaware {

/*
 * Byte-level hardware abstraction for the C++ reference implementation.
 *
 * The firmware port uses bit-banged software UARTs; this interface models the
 * same byte streams so the protocol/business logic can be exercised on a PC
 * without cycle-accurate timing.
 */
class IHal {
public:
    virtual ~IHal() = default;

    virtual void sendHost(std::uint8_t value) = 0;
    virtual void sendCard(std::uint8_t value) = 0;
    virtual std::uint8_t recvHost() = 0;
    virtual std::uint8_t recvCard() = 0;

    virtual void delayCycles(std::uint8_t n) = 0;
    virtual void cardReset(bool level) = 0;

    virtual std::uint8_t cfgRead(std::uint8_t offset) = 0;
    virtual void cfgWrite(const std::uint8_t* data, std::size_t len) = 0;

    virtual void fatal(std::uint8_t code) = 0;
};

} // namespace fomaware
