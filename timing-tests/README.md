# C8051F300 / STC8G1K08A 时序 A/B 测试固件

两套最小系统板用的测试固件，用于对比 SKS 时序模型在 C8051F300 和
STC8G1K08A 上的实际波形。

采购清单见 [BOM.md](BOM.md)。

## 1. 固件清单

| 平台 | 固件 | 输出 | HEX |
| --- | --- | --- | --- |
| C8051F300 | ETU 方波 | P0.0 每 ETU 翻转 | `c8051/c8051_etu.hex` |
| C8051F300 | 位宽测试 | P0.0 反复发 `0x55` | `c8051/c8051_tx.hex` |
| STC8G1K08A 24 MHz | ETU 方波 | P3.1 每 ETU 翻转 | `stc8g/timing_test_24m.hex` |
| STC8G1K08A 24 MHz | 位宽测试 | P3.2 反复发 `0x55` | `stc8g/timing_tx_24m.hex` |
| STC8G1K08A 36 MHz | ETU 方波 | P3.1 每 ETU 翻转 | `stc8g/timing_test_36m.hex` |
| STC8G1K08A 36 MHz | 位宽测试 | P3.2 反复发 `0x55` | `stc8g/timing_tx_36m.hex` |

C8051 源码/工程：`c8051/`；STC8G 源码在 `stc8g/sks/firmware_targets/`，
Keil 工程在 `stc8g/keil/SKS_timing_*.uvproj`。

## 2. 接线

### C8051F300 最小系统板

| 信号 | 引脚 |
| --- | --- |
| 手机 SIM CLK 输入 | **P0.4**（T0 外部计数） |
| ETU/位宽输出 | **P0.0** |
| GND | GND |
| VDD | 3.3 V |
| 下载/调试 | C2CK = RST，C2D = P0.7（P0.7 不用于测试输出） |

- `c8051_etu.hex` 和 `c8051_tx.hex` 都输出 P0.0，二选一烧录。
- C8051 的 P0.7 是 C2D，保留给下载器。
- 烧录会覆盖原卡贴固件；测试前先备份原镜像。

### STC8G1K08A 最小系统板

| 信号 | 引脚 |
| --- | --- |
| 手机 SIM CLK 输入 | **P5.4**（T0 外部计数） |
| ETU 输出 | **P3.1**（`timing_test`） |
| 位宽输出 | **P3.2**（`timing_tx`） |
| 下载 | P3.0/P3.1（STC-ISP） |
| GND / VDD | GND / 3.3 V |

- `timing_test` 会驱动 P3.1，**不要同时使用 STC Monitor-51 硬件仿真**
  （Monitor 也占 P3.0/P3.1）。
- STC-ISP 的 IRC 必须与 HEX 对应：`_24m` 选 24 MHz，`_36m` 选 36 MHz。

### 时钟源

两边的 T0 都需要一个 **3.57 MHz、3.3 V 方波**（手机 SIM CLK 的典型值）。
可以用信号发生器，或另一块 MCU 的 PWM/定时器输出；两板共地。

没有时钟源时也可以测试：固件会回退到按 F_CPU 计算的 ETU：

- C8051F300：2551 ticks @ 24.5 MHz ≈ 104.1 µs；
- STC8G 24 MHz：2500 ticks ≈ 104.2 µs；
- STC8G 36 MHz：3750 ticks ≈ 104.2 µs。

此时只验证 ETU 定时器/重装路径；要验证“测手机时钟”的路径，必须接 3.57 MHz。

## 3. 期望波形

| 项目 | 期望 |
| --- | --- |
| ETU | 372 / 3.57 MHz ≈ **104.2 µs** |
| ETU 方波周期 | 2 × ETU ≈ **208.3 µs** |
| `0x55` 单 bit 宽度 | **104.2 µs** |
| 10 位帧（8 数据 + 奇偶 + 停止） | ≈ **1.04 ms** |

## 4. 测试步骤

1. 两板共地，信号发生器 3.57 MHz 接到 C8051 P0.4 和 STC8G P5.4。
2. 分别烧录 `*_etu.hex`，示波器：
   - CH1 接手机 CLK（P0.4 / P5.4）；
   - CH2 接 ETU 输出（C8051 P0.0 / STC8G P3.1）；
   - 确认 ETU 方波周期 = 2 × 372 个手机 CLK 周期。
3. 分别烧录 `*_tx.hex`，CH2 接数据输出（C8051 P0.0 / STC8G P3.2）；
   - 测 `0x55` 的每个 bit 宽度和整个帧长；
   - 对比两平台的 bit 宽度、帧长、边沿位置。
4. 记录两平台的：
   - ETU 实测值；
   - bit 宽度；
   - 高电平推挽脉冲宽度（如果探头能看到）；
   - 帧间间隔。
5. 如果 ETU 偏差超出约 ±1%：
   - 检查 STC-ISP IRC 与 `SKS_F_CPU_HZ` 是否一致；
   - 检查 Timer0/Timer1 是否 1T（`AUXR=0xC0` / C8051 `CKCON` 对应位）；
   - 微调 `SKS_DELAY_OVERHEAD` / `SKS_DELAY_1US_LOOPS`；
   - C8051 端确认 `CKCON` T2MH/T2ML/T1M 设置。

## 5. 重要限制

- C8051 测试代码复用了 SKS 的时序模型（T0 数 256 个手机 CLK、T1 1T 测量、
  `ETU_TICKS = timer1_val * 93 / 64`、Timer2 1T 自动重装），但增加了
  **超时回退**，仅用于无时钟的台架测试。
- STC8G 测试代码使用 Timer0 1T 自动重装 ETU、Timer1 1T 延时；与 C8051 的
  Timer2 实例不同，但时间模型一致。
- 两套固件都未在真实板卡上验证；本目录只提供固件、工程和测量方法。
