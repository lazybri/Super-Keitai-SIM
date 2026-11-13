# 项目上下文

本文件记录 FOMACracker 项目的背景、分支结构、关键结论和工具链状态，
方便后续接手。

## 1. 项目背景

- 目标固件是 **SIM 卡贴（卡贴单片机）** 固件，属于 Mr.SIM 系列。
- 2.23 镜像 `2.23_analysis.bin`（5376 字节）从 PC 端固件更新软件中拆出，
  是 C8051F300 的**应用段更新包**，对应 Flash 0x0200–0x16FF。
- 卡贴的用途：串在手机与 SIM 卡之间，拦截/改写手机对 ICCID、IMSI、SST、
  LOCI 等 SIM 文件的读取，或桥接真实卡，使手机接受该 SIM/网络。
- 用户随后提供了 **SKS（SuperKeitaiSim）** 源码：它是 Mr.SIM 的直系后代，
  移除了 iPhone 4 相关内容，加入 au by KDDI 解锁，并扩展 SoftBank/NTT profile。
  2.23 与 SKS 不是逐字节同一版本。

## 2. 分支与目录

| 位置 | 内容 |
| --- | --- |
| `main` | SKS 源码的 STC8G1K08A 移植 + 旧版 C++ 参考实现 |
| `C8051` | 原始 C8051F300 2.23 固件、反汇编、Keil/SDCC 工程、业务逻辑与对比 |

`main`：

- `stc8g/sks/`：SKS 源码 + STC8G 板级适配
  - `firmware/common/`：board/io/clock/state/session/bridge
  - `firmware/profiles/`：au、softbank_type1/2/3、ntt_type1
  - `firmware_targets/`：五个 profile 入口（新增）
- `stc8g/keil/SKS_<profile>.uvproj`：五个 Keil C51 工程
- `stc8g/inc/`：STC8G 头文件（Keil / SDCC）
- `stc8g/cpp/`：旧版 Mr.SIM 重建的主机 C++ 参考（未同步 SKS）
- `timing-tests/`：C8051F300 / STC8G1K08A 时序 A/B 测试固件与 HEX
- `hardware/stc8g-dfn8-test-board/`：STC8G1K08A-DFN8 完整测试板改造方案、网表、BOM

`C8051` 关键文档：

- `docs/business-logic.md`：设备定位、双 UART、帧协议、INS 分派、EF/配置流程
- `docs/reversing/analysis.md`：镜像布局、基址判定、函数/数据表
- `docs/reversing/comparison.md`：0x0200 重建版与原固件对比
- `docs/reversing/disassembly.asm`：完整递归反汇编

## 3. C8051F300 2.23 结论

- 文件 0x1500 字节，对应 Flash 0x0200–0x16FF；逻辑地址 = 文件偏移 + 0x200。
- 0x0200 入口：`LJMP 0x16DE`（启动）、`LJMP 0x1A00`（外部例程）。
- 0x16DE 启动：`MOV SP,#0A2h` / `LJMP main`。
- 未包含：0x0000–0x01FF（向量表/bootloader/初始化）、0x1800 配置页默认值、
  0x1A00 例程。PC 升级工具很可能只下发 0x1500 字节应用窗口。
- 配置记录：49 字节，原址 0x1800。
- 主要硬件：P0.0 卡侧、P0.1 主机侧、P0.2 卡复位（这是从二进制推断的
  2.23 版本；SKS 源码的引脚定义不同，见第 4 节）。

### EF 对照（卡贴业务）

| FID | 文件 | 行为 |
| --- | --- | --- |
| 2FE2 | ICCID | 返回伪造的 10 字节 ICCID |
| 6F07 | IMSI | 专用配置更新流程 |
| 6F31 | HPPLMN | 返回 1 字节 FF |
| 6F38 | SST | 伪造服务表 |
| 6F40 | MSISDN | READ RECORD，14 字节记录 |
| 6F48 | CBMID | 返回全 0 |
| 6F7B | FPLMN | 返回全 FF |
| 6F7E | LOCI | 7 字节卡数据 + 4 字节配置 = 11 字节 |
| 6FAD | EF_AD | 返回 4 字节 00 00 01 02 |
| 6F53 | 未确认 | 14 字节配置块，SELECT 返回 9F 0F |

## 4. SKS → STC8G1K08A

SKS 源码结构：单一翻译单元 `SuperKeitaiSim.c` + `common/` + `profiles/`。
本次新增 `firmware_targets/` 入口，并把硬件访问层改成 STC8G1K08A。

### 引脚

| 信号 | C8051F300（SKS） | STC8G1K08A |
| --- | --- | --- |
| IO_Phone | P0.0 | P3.2 |
| RST_Phone | P0.1（输入） | P3.3（输入） |
| IO_GSM | P0.5 | P5.5 |
| RST_GSM | P0.6 | P3.0（输出） |
| 手机 SIM CLK | P0.4（T0） | P5.4（T0） |
| STC Monitor/ISP | — | P3.0/P3.1（保留） |

- P5.4 必须保持普通 I/O，不要在 STC-ISP 中配置成 nRST。
- 卡复位与手机复位硬件并联，P3.0/P3.1 留给 STC Monitor-51/ISP；
  故障时不能单独拉低卡复位。
- 卡侧 CLK 由手机 SIM 时钟直连卡座，不需要额外 GPIO。
- 没有余量做硬件 UART；SKS 本身不使用 UART。
- `SKS` 分支是 SKS 移植基线快照；`main` 是复位复用 + 时序测试变体。

### 定时器

- Timer0：外部计数（P5.4）测 256 个手机 SIM 时钟；随后切 16 位自动重装、
  1T，作为 372 clocks/ETU 的位定时。
- Timer1：16 位、1T，用于 `Delay_Ticks` 和测量。
- `ETU_TICKS = timer1_val * 93 / 64`；无手机时钟时回退 2500 ticks。
- 端口推挽通过 `P3M0/P3M1`、`P5M0/P5M1` 实现，替代 `P0MDOUT`。
- `buffer[112]`/state 放 XRAM；IDATA 全部留给栈（SP=0xFF）。

### Profile

au、softbank_type1/2/3、ntt_type1 五个入口；业务逻辑与 EF/ATR/STK 数据
保持 SKS 原样，只改 board/io/clock 和少量 xdata 指针适配。

## 5. 构建与验证状态

| 目标 | 命令 | 状态 |
| --- | --- | --- |
| SKS SDCC | `cd stc8g/sks && make` | 五个 profile + 两个时序测试全部通过；1645–7021 字节 |
| SKS Keil | `stc8g/keil/SKS_<profile>.uvproj` | 0 警告 0 错误；AU code=5838，SB1 code=6720；Eval 2 KB 限制 |
| C8051 SDCC | `C8051` 分支 `firmware && make` | 通过，约 5.9 KB |
| C8051 0x0200 | `make app0200` | 代码 0x0200–0x1739，避开配置页/0x1A00 |

- 所有构建均未在真实硬件上运行验证。
- C8051 重建版与 2.23 镜像不是逐字节一致（约 1.2% 相同，14/14 数据表一致）。
- SKS 源码与 2.23 也不是同一版本（SKS 有 SuperKeitaiSim/多 profile 结构）。

## 6. 工具链环境

- Wine 前缀：`~/.local/share/wineprefixes/keil`（wine 11.21）。
- Keil C51 v9.61：`C:\Keil_v5`，Eval 版（2 KB 链接限制）。
- STC-ISP 6.97C：`~/tools/stc-isp/STC-ISP-v6.97C.exe`，启动器
  `~/tools/stc-isp/stc-isp.sh`；MFC42 已通过 winetricks 安装。
- STC8G 头文件：`C:\Keil_v5\C51\INC\STC\STC8G.H`；项目内 `stc8g/inc/` 也有一份。
- SDCC 4.6.0、CMake、g++、gh CLI 可用；sudo 在工具沙箱内不可用，
  系统包由用户手动安装。

## 7. 已知限制与后续

1. 未做真实 STC8G1K08A 板级验证（ETU 测量、软件 UART 时序、P5.4 T0 复用）。
2. 无手机时钟时 ETU 回退固定值，可能与实际手机不匹配。
3. 没有硬件 UART 日志；调试需逻辑分析仪或临时加输出。
4. SKS 的 au 实现与 2.23 二进制是不同版本；2.23 的 0x0000–0x01FF、
   0x1800 默认值、0x1A00 例程仍未恢复。
5. `stc8g/cpp/` 尚未按 SKS 重写；C++ 只是主机参考。
6. 需要正式 C51 授权时，可在 µVision 的 License Management 导入合法 LIC。
