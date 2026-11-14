# Super Keitai SIM for STC8G1K08A (SKS)

把 **SKS（SuperKeitaiSim）** 源码移植到 **STC8G1K08A-8PIN** 的完整工程。

SKS 是 Mr.SIM 的直系后代：移除了 iPhone 4 相关内容，加入 au by KDDI 解锁，
并扩展出 SoftBank / NTT 多套 profile。原始 C8051F300 的 2.23 二进制分析在
仓库的 `C8051` 分支；`SKS` 分支是本次 SKS 移植的基线快照，`main` 是
“卡复位复用手机复位 + 时序测试”的变体。

## Profile

| profile | 说明 |
| --- | --- |
| `au` | au by KDDI 解锁主逻辑（原始 SKS au 实现） |
| `softbank_type1` | SoftBank Type 1 |
| `softbank_type2` | SoftBank Type 2（含 LOCI 透传/学习） |
| `softbank_type3` | SoftBank Type 3 |
| `ntt_type1` | NTT Type 1 |

## 目录

| 路径 | 内容 |
| --- | --- |
| `sks/` | SKS 源码 + STC8G 板级适配 |
| `sks/firmware/common/` | board/io/clock/state/session/bridge 等 |
| `sks/firmware/profiles/` | au / SoftBank / NTT 的 EF/ATR/STK/配置 |
| `sks/firmware_targets/` | 五个 profile 入口 + `timing_test` / `timing_tx` |
| `sks/Makefile` | SDCC 构建全部 profile 与时序测试 |
| `keil/SKS_<profile>.uvproj` | 每个 profile 的 Keil C51 工程 |
| `keil/SKS_timing_test.uvproj` | ETU 方波测试工程 |
| `keil/SKS_timing_tx.uvproj` | 单字节位宽测试工程 |
| `inc/` | STC8G 头文件（Keil / SDCC） |
| `docs/timing-test.md` | 示波器对比测试步骤 |
| `cpp/` | 旧版主机 C++ 参考实现（未同步 SKS） |

## STC8G1K08A 引脚映射

| 信号 | 引脚 | 说明 |
| --- | --- | --- |
| `IO_Phone` | **P3.2** | 手机侧 SIM I/O |
| `RST_Phone` | **P3.3** | 手机侧复位（输入） |
| `IO_GSM` | **P5.5** | 卡侧 SIM I/O |
| `CARD_RST` | 与 `RST_Phone` 并联 | 不占 GPIO，硬件跟随手机复位 |
| `PHONE_CLK` | **P5.4** | 手机 SIM 时钟，接 Timer0 外部计数输入（T0） |
| `P3.0/P3.1` | — | 保留给 STC Monitor-51 串口仿真 / ISP 下载 |

要点：

- `P5.4` 必须保持普通 I/O，**不要**在 STC-ISP 里配置成 nRST。
- 卡复位与手机复位在硬件上并联；源码里的 `RST_GSM` 是空写，正常流程一致，
  但故障时无法单独把卡复位拉低。
- P3.0/P3.1 不被固件驱动，留给 STC Monitor-51 和 ISP 下载。
- 卡侧 CLK 由手机 SIM 时钟直接送到卡座。

## 时序与 ETU

- 系统时钟由 `SKS_F_CPU_HZ` 描述，默认 **24 MHz**；STC8G1K08A-36I 用 36 MHz
  时在构建时设 `SKS_F_CPU_HZ=36000000`。
- `Measure_Clock_And_Init()` 用 **Timer0 外部计数**（P5.4）数 256 个手机 SIM
  时钟，同时用 **Timer1 (1T)** 测时间，按 SKS 原公式
  `ETU_TICKS = timer1_val * 93 / 64` 得到 372 clocks/ETU 的 CPU tick 数。
- Timer0 随后切到 **16 位自动重装、1T**，作为 ISO 7816 ETU 位定时。
- Timer1 保持 16 位、1T，用于 `Delay_Ticks`。
- 无手机时钟时，回退值由 `SKS_FALLBACK_ETU_TICKS` 按 `SKS_F_CPU_HZ` 和
  3.57 MHz 手机时钟计算（24 MHz → 2500 ticks，36 MHz → 3751 ticks）。
- **核心速度不会直接改变 SIM ETU**：ETU 由手机时钟测量得到，Timer0 以
  CPU tick 计时；CPU 变快时 `ETU_TICKS` 同比变大，实际 ETU 时间不变。
  需要校准的是软件开销：`SKS_DELAY_1US_LOOPS`（推挽脉冲宽度）和
  `SKS_DELAY_OVERHEAD`（`Delay_Ticks` 固定开销）。
- 软件 UART 为 8 数据位、LSB 先发、偶校验位、1 个停止位。

## 时序对比测试

提供两个可在 **Keil Eval 下链接**（<2 KB）的测试固件：

- `timing_test`：P3.1 每个 ETU 翻转一次，输出 ETU 方波；
- `timing_tx`：在 P3.2 上反复发送 `0x55`，测量实际位宽。

```bash
cd stc8g/sks
make                         # 默认 24 MHz
make F_CPU_HZ=36000000       # 36 MHz 构建
```

Keil：`keil/SKS_timing_test.uvproj`、`keil/SKS_timing_tx.uvproj`。
示波器接法、期望值和校准步骤见 [docs/timing-test.md](docs/timing-test.md)。

## 构建

### SDCC（全部 profile + 测试）

```bash
cd stc8g/sks
make
# build/au.ihx, build/softbank_type*.ihx, build/ntt_type1.ihx
# build/timing_test.ihx, build/timing_tx.ihx
```

实测大小（SDCC 4.6，8 KB 内）：

| 目标 | 大小 |
| --- | --- |
| au | 6093 B |
| softbank_type1 | 7021 B |
| softbank_type2/3 | 7019 B |
| ntt_type1 | 7019 B |
| timing_test | 1645 B |
| timing_tx | 1627 B |

### Keil C51

打开 `keil/SKS_<profile>.uvproj`。

- 器件模型：通用 8052 + STC8G 参数（8 KB ROM、256 B IRAM、1 KB XRAM）。
- 已验证：AU `code=5835`，SoftBank Type1 `code=6717`，0 警告 0 错误；
  Eval 版仅卡 2 KB 链接限制。
- 时序测试工程 `code=1594/1573`，Eval 版可正常生成 HEX。
- 若使用 36 MHz，需要在 C51 的 Define 中加入 `SKS_F_CPU_HZ=36000000UL`
  （或直接改 `board.h` 默认值）。

### 烧录

```bash
~/tools/stc-isp/stc-isp.sh
```

选择 `STC8G1K08A` → 打开 `build/<profile>.ihx` → IRC 选 24/36 MHz →
不需要 EEPROM 分区 → 通过 P3.0/P3.1 下载。确认 P5.4 未配置为 nRST。

## 主要移植改动

| 文件 | 改动 |
| --- | --- |
| `common/board.h` | STC8G 引脚、XRAM buffer、复位复用、ETU/时序宏 |
| `common/io.inc` | Timer2 → Timer0 ETU；Timer0 Delay → Timer1；端口模式宏 |
| `common/clock.inc` | T0 外部计数 + T1 1T 测量；按 F_CPU 计算回退 ETU |
| `common/session.inc` | `P0MDOUT`/`TR2` 适配；xdata 局部变量 |
| `common/bridge.h` | xdata 指针参数适配 |
| `firmware_targets/*.c` | 五个 profile + 两个时序测试入口 |
| `keil/SKS_*.uvproj` | 七个 Keil 工程 |

业务逻辑（`profiles/au/component.inc`、`bridge.h`、`state.inc`、
`ef_policy.inc`、EF/ATR/STK 数据）保持 SKS 原样，只改硬件访问层。

## 已知限制

- 未在真实 STC8G1K08A 板卡上验证；ETU/位宽需要用 `timing_test`/`timing_tx`
  示波器实测。
- 卡复位复用手机复位，失去故障时独立拉低卡复位的能力。
- 没有硬件 UART 日志；P3.1 在测试固件里用作 ETU 输出。
- `cpp/` 仍是旧版 Mr.SIM 重建的参考实现，尚未按 SKS 重写。
