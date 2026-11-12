cmake_minimum_required(VERSION 3.16)
project(fomaware_cpp LANGUAGES CXX)

set(CMAKE_CXX_STANDARD 17)
set(CMAKE_CXX_STANDARD_REQUIRED ON)
set(CMAKE_CXX_EXTENSIONS OFF)

add_library(fomaware src/firmware.cpp)
target_include_directories(fomaware PUBLIC include)
target_compile_options(fomaware PRIVATE -Wall -Wextra -Wpedantic)

add_executable(firmware_tests tests/firmware_test.cpp)
target_link_libraries(firmware_tests PRIVATE fomaware)
target_compile_options(firmware_tests PRIVATE -Wall -Wextra -Wpedantic)

enable_testing()
add_test(NAME firmware_tests COMMAND firmware_tests)
