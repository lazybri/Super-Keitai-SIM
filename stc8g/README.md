# FOMACracker for STC8G1K08A (SKS)

把 **SKS（SuperKeitaiSim）** 源码移植到 **STC8G1K08A-8PIN** 的完整工程。

SKS 是 Mr.SIM 的直系后代：移除了 iPhone 4 相关内容，加入 au by KDDI 解锁，
并扩展出 SoftBank / NTT 多套 profile。原始 C8051F300 的 2.23 二进制分析在
仓库的 `C8051` 分支；本目录是 STC8G 平台的重写。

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
| `sks/firmware_targets/` | 五个 profile 的入口包装（新增） |
| `sks/Makefile` | SDCC 构建全部 profile |
| `keil/SKS_<profile>.uvproj` | 每个 profile 的 Keil C51 工程 |
| `inc/` | STC8G 头文件（Keil / SDCC） |
| `cpp/` | 旧版主机 C++ 参考实现（未同步 SKS，见 `cpp/README.md`） |

## STC8G1K08A 引脚映射

| 信号 | 引脚 | 说明 |
| --- | --- | --- |
| `IO_Phone` | **P3.2** | 手机侧 SIM I/O |
| `RST_Phone` | **P3.3** | 手机侧复位（输入） |
| `IO_GSM` | **P5.5** | 卡侧 SIM I/O |
| `RST_GSM` | **P3.0** | 卡侧复位（输出） |
| `PHONE_CLK` | **P5.4** | 手机 SIM 时钟，接 Timer0 外部计数输入（T0） |
| `P3.1` | — | 预留（ISP TX / 调试），本工程不使用 UART |

要点：

- `P5.4` 必须保持普通 I/O，**不要**在 STC-ISP 里配置成 nRST。
- `P3.0/P3.1` 是 STC-ISP 下载口；`P3.0` 作为卡复位，正常上电为高，
  不会触发下载模式。
- 卡侧 CLK 由手机 SIM 时钟直接送到卡座（源码不单独驱动卡 CLK）。

## 时序与 ETU

- 系统时钟假设 **24 MHz**（STC-ISP 下载时选择）。
- `Measure_Clock_And_Init()` 用 **Timer0 外部计数**（P5.4）数 256 个手机 SIM
  时钟，同时用 **Timer1 (1T)** 测时间，按 SKS 原公式
  `ETU_TICKS = timer1_val * 93 / 64` 得到 372 clocks/ETU 的 CPU tick 数。
- Timer0 随后切到 **16 位自动重装、1T**，作为 ISO 7816 ETU 位定时。
- Timer1 保持 16 位、1T，用于 `Delay_Ticks`。
- 如果没有手机时钟（卡座未接/未上电），测量会超时，`ETU_TICKS` 回退到
  2500（约 24 MHz / 3.57 MHz 的 372 clocks）。
- 软件 UART 为 8 数据位、LSB 先发、偶校验位、1 个停止位。

## 构建

### SDCC（全部 profile）

```bash
cd stc8g/sks
make
# build/au.ihx
# build/softbank_type1.ihx
# build/softbank_type2.ihx
# build/softbank_type3.ihx
# build/ntt_type1.ihx
```

实测大小（SDCC 4.6，8 KB 内）：

| profile | 代码范围 | 大小 |
| --- | --- | --- |
| au | 0x0000–0x17CD | 6095 B |
| softbank_type1 | 0x0000–0x1B6D | 7023 B |
| softbank_type2 | 0x0000–0x1B6B | 7021 B |
| softbank_type3 | 0x0000–0x1B6B | 7021 B |
| ntt_type1 | 0x0000–0x1B6B | 7021 B |

### Keil C51

打开 `keil/SKS_<profile>.uvproj`（例如 `SKS_au.uvproj`）。

- 器件模型：通用 8052 + STC8G 参数（8 KB ROM、256 B IRAM、1 KB XRAM），
  因为 Keil 自带器件库没有 STC8G。
- 已用 Keil C51 v9.61 验证：AU `code=5838`，SoftBank Type1 `code=6720`，
  均为 **0 警告 0 错误**；本机 Eval 版仅卡在 2 KB 链接限制。
- 头文件路径：`..\sks;..\inc`。

### 烧录

STC-ISP 6.97C 已安装在 Wine 前缀：

```bash
~/tools/stc-isp/stc-isp.sh
```

选择 `STC8G1K08A` → 打开 `build/<profile>.ihx` → IRC 选 24 MHz →
不需要 EEPROM 分区（SKS 数据在 code 区）→ 通过 P3.0/P3.1 下载。
确认 P5.4 未被配置为 nRST。

## 主要移植改动

| 文件 | 改动 |
| --- | --- |
| `common/board.h` | STC8G 引脚、XRAM buffer、推挽/准双向宏、ETU 宏 |
| `common/io.inc` | Timer2 → Timer0 ETU；Timer0 Delay → Timer1；`P0MDOUT` → STC8G 端口模式 |
| `common/clock.inc` | C8051 时钟测量 → STC8G T0 外部计数 + T1 1T 测量 |
| `common/session.inc` | `P0MDOUT`/`TR2` 适配；xdata 局部变量 |
| `common/bridge.h` | xdata 指针参数适配 |
| `firmware_targets/*.c` | 新增五个 profile 入口 |
| `keil/SKS_*.uvproj` | 新增五个 Keil 工程 |

业务逻辑（`profiles/au/component.inc`、`bridge.h`、`state.inc`、
`ef_policy.inc`、EF/ATR/STK 数据）保持 SKS 原样，只改硬件访问层。

## 已知限制

- 未在真实 STC8G1K08A 板卡上验证；软件 UART/ETU 时序需示波器或手机实测。
- STC8G1K08A 的 T0 外部计数引脚按数据手册为 P5.4；若实际封装/复用不同，
  需要改 `board.h` 和 `clock.inc`。
- 没有硬件 UART 日志（P3.1 预留）；调试需要外接逻辑分析仪或在源码里临时加输出。
- 无手机时钟时 ETU 回退为固定值，可能与实际手机不匹配。
- `cpp/` 仍是旧版 Mr.SIM 重建的参考实现，尚未按 SKS 重写。
