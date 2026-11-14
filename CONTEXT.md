# 项目上下文

本文件记录 Super Keitai SIM（原 FOMACracker）项目的背景、分支结构、关键结论和工具链状态，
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
  - `firmware_targets/`：两个生产区块 `au`、`ntt_sb`（NTT+SB 四合一），
    以及四个单 profile 与时序测试入口
- `stc8g/keil/SKS_<profile>.uvproj`：五个 Keil C51 工程
- `stc8g/inc/`：STC8G 头文件（Keil / SDCC）
- `stc8g/cpp/`：旧版 Mr.SIM 重建的主机 C++ 参考（未同步 SKS）
- `timing-tests/`：C8051F300 / STC8G1K08A 时序 A/B 测试固件与 HEX
- `hardware/stc8g-dfn8-test-board/`：STC8G1K08A-DFN8 单用户卡测试板**重制版**（可打板）
  - `gen/board.py`：布局/DRC/Gerber/SVG 生成器；`out/`：原理图、PCB 图、4 层
    Gerber、BOM/CPL、DRC 报告
  - `rework-v0.6.md`：在原有 V0.6 板上飞线改造的旧方案（保留参考）
- `hardware/mini-sim-breakout/`：2FF mini-SIM 转接卡（25×15×0.8 mm，ISO 7816-2
  触点，6 线引出到测试板 J1 的 1.0 mm FPC）；焊盘版 `gen/board.py`，
  卡片带 FPC 座的双头线版 `gen/board_fpc.py`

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
| RST_GSM | P0.6（输出） | 空写位（无引脚，卡复位并到 RST_Phone） |
| 手机 SIM CLK | P0.2（T0，XBR0=0x03/XBR2=0x42） | P5.4（T0） |
| STC Monitor/ISP | — | P3.0/P3.1（保留） |

C8051F300 的 P0.3/P0.4 在 V0.6 板上接 au 卡座的 I/O 和 RST，
但当前 SKS 固件没有引用这两个脚（`board.h` 只定义 P0.0/P0.1/P0.5/P0.6）。

原因是 au profile 只需要**一张用户卡**：au 侧的 ATR 和 MF/7F10/7F25 的 EF
数据由 `profiles/au/ef.h` 虚拟提供，只有 7F20（GSM）目录透传给物理卡
（`component.inc` 中 `current_df == 0x20` → `current_card = 1`，走
`Send/Receive_Burst_GSM`）；`ef.h` 里也明确删除了所有 7F20 的虚拟文件。
因此不存在“原 au 卡 + 用户卡”两张卡，用户卡接在卡侧 P0.5/P0.6 即可。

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

### 两个生产区块

| 区块 | 目标 | 大小 | 内容 |
| --- | --- | --- | --- |
| au | `au` | 6093 B | au 虚拟卡 + 7F20 透传 |
| NTT+SB | `ntt_sb` | 7004 B（STK 关） | SB1/NTT1/SB2/SB3 四合一 |

- 四个 GSM profile 共用同一份 `common/` 例程，镜像里不存在重复的例程副本；
  差异只有 `sks_profiles[4][10]` 行为表和 `sks_imsi_table[4][8]` IMSI 表，
  四合一比单 profile 只多约 210 B。
- `ntt_sb` 默认 `SKS_STK_ENABLED=0`：STK welcome/REFRESH 占 227 B，
  关掉后 7231 → 7004 B。需要 STK 菜单时改为 1（17 KB 版）。
- 运行时 `sks_active_mode()` 目前固定返回 `SKS_MODE_SB1`；等 PCSC 配置层
  接入后，按存储的 mode 选择实际 profile。
- **1K08A 的存储结构**：同一片 **12 KB 物理 Flash** 中固定划分为 8 KB 代码
  （0000h–1FFFh）+ **4 KB EEPROM**（IAP 地址 0000h–0FFFh，MOVC 2000h–2FFFh）；
  不是两颗独立存储器，也不能在 ISP 下载时自定义这个比例。4 KB EEPROM 可以存
  config，但 **code 区不能通过 IAP 自写**，EEPROM 区也不能取指，所以不能用自定义
  BL 更新 app；可写 `IAP_CONTR=0x60` 软复位到系统区，用 STC 系统 ISP（UART，
  或 1K08A 的软件 USB）更新，不需要编程器（手册附录 M）。
- **1K17A 是 IAP 型**：ISP 下载时可自定义 EEPROM 大小，整个 17 KB 都可执行，
  用户程序能改写 app 所在区域，才能实现 PCSC 无编程器更新。典型布局是
  **BL 放 code 区、app 放 EEPROM 区**（BL 受保护，app 可被 IAP 擦写）。
  示例布局 BL 512 + au 6093 + ntt_sb 7231 + config 512 = 14348 B，
  在 17408 B 内余约 3 KB。
- **开发路线**：先用 **1K08A 测试板**调单个 profile 的时序（ETU/软件 UART），
  时序稳定后生产 FPC 换 **1K17A**，再做 PCSC bootloader/app 分区。
  1K08A 板继续保留作台架测试和在线仿真。
- 1K08A 支持软件 USB 直接下载和在线仿真（仿真占 XDATA 0x0100–0x03FF；
  当前固件 XDATA 只有 158 B，可用）；1K17A 官方选型表这两项标为不支持。
- 单看 8 KB 代码空间：`ntt_sb` 7231 B（STK 开）或 7004 B（STK 关）都放得下；
  config 放 4 KB EEPROM 时不占代码空间。但固件自更新仍需 1K17A。
- 两个区块仍不能同时放进 8 KB 代码（6093 + 7231 > 8192）。

## 5. 硬件与 EasyEDA 工程

所有板子在 EasyEDA Pro 里都有**原生工程**（不是 KiCad 转换器导入），用于在线协作；
仓库里保留 KiCad/生成器源文件和导入包。

| 板子 | EasyEDA 工程 | 规模/结构 | 状态 |
| --- | --- | --- | --- |
| C8051F300 单槽测试板 | C8051 工程 `C8051_Native` | 8 器件，35×50 mm，2 层 | 10/10 布线，DRC 0 |
| STC8G1K08A DFN8 测试板 | `STC8G_Native` | 6 器件，4 层（内层 GND/+3V3） | 8/8 布线，铺铜已重建，DRC 0 |
| STC8G 生产卡贴 FPC | FPC 工程 Board1 | 25×15 mm，2 层；正面 6 用户触点 + U1，背面 9 手机触点（含 GND） | DRC 0；B.Cu 整片 GND 铜皮 |
| SIM-105 下载板 | `2a14f5de...` 工程 Board1/PCB1 | 60×40 mm，2 层；21 器件（17 + 4 TP） | 18/18 布线，DRC 0 |
| 2FF mini-SIM 转接卡 | 生成器出 Gerber | 25×15×0.8 mm | 见 `hardware/mini-sim-breakout/` |

- 生产 FPC 方向：缺口/芯片在左下，丝印在右下；C8051 生产 FPC 的 `SIM2`
  pad 13 已在 **footprint 源**里修正为 (178.1299, −54.3425)、157.48×98.43 mil，
  不是逐个 PCB 改 pad。
- 下载板：J1（SIM-105-ARP8）在左，USB-C 在底边，TP1–TP4 在左下（5 mm 间距），
  SW1 在左上；BOM 见 `hardware/sim105-download-board/BOM.csv`。
- EasyEDA API 两个坑：
  1. `createNetLabel()` 生成 30 单位长的引线；相邻引脚正好 30 单位时会短接。
     原生工程用 10 单位短引线，并回读 `sch_Netlist.getNetlist()` 逐脚验证。
  2. 任一元件 `footprint.uuid` 为空时，`pcb_Document.importChanges()` 整体返回
     false。C5446/XC6206、C165948/USB-C、C15850/10µF 的基础库条目没有封装，
     需改用系统库里带封装的同名器件（`XC6206P332MR-G_C5446`、
     `TYPE-C-31-M-12`、`CL21A106KAYNNNE_C15850`）。
- 自动布线前先 `clearRouting()`；保留旧走线时 `autoRouting()` 只会补少数网络。

## 6. 构建与验证状态

| 目标 | 命令 | 状态 |
| --- | --- | --- |
| SKS SDCC | `cd stc8g/sks && make` | 两个区块 `au` 6093 B / `ntt_sb` 7004 B，另有单 profile 与时序测试；1627–7021 字节 |
| SKS Keil | `stc8g/keil/SKS_<profile>.uvproj` | 0 警告 0 错误；AU code=5838，SB1 code=6720；Eval 2 KB 限制 |
| C8051 SDCC | `C8051` 分支 `firmware && make` | 通过，约 5.9 KB |
| C8051 0x0200 | `make app0200` | 代码 0x0200–0x1739，避开配置页/0x1A00 |

- 所有构建均未在真实硬件上运行验证。
- C8051 重建版与 2.23 镜像不是逐字节一致（约 1.2% 相同，14/14 数据表一致）。
- SKS 源码与 2.23 也不是同一版本（SKS 有 SuperKeitaiSim/多 profile 结构）。

## 7. 工具链环境

- Wine 前缀：`~/.local/share/wineprefixes/keil`（wine 11.21）。
- Keil C51 v9.61：`C:\Keil_v5`，Eval 版（2 KB 链接限制）。
- STC-ISP 6.97C：`~/tools/stc-isp/STC-ISP-v6.97C.exe`，启动器
  `~/tools/stc-isp/stc-isp.sh`；MFC42 已通过 winetricks 安装。
- STC8G 头文件：`C:\Keil_v5\C51\INC\STC\STC8G.H`；项目内 `stc8g/inc/` 也有一份。
- SDCC 4.6.0、CMake、g++、gh CLI 可用；sudo 在工具沙箱内不可用，
  系统包由用户手动安装。

## 8. 已知限制与后续

1. 未做真实 STC8G1K08A 板级验证（ETU 测量、软件 UART 时序、P5.4 T0 复用）。
2. 无手机时钟时 ETU 回退固定值，可能与实际手机不匹配。
3. 没有硬件 UART 日志；调试需逻辑分析仪或临时加输出。
4. SKS 的 au 实现与 2.23 二进制是不同版本；2.23 的 0x0000–0x01FF、
   0x1800 默认值、0x1A00 例程仍未恢复。
5. `stc8g/cpp/` 尚未按 SKS 重写；C++ 只是主机参考。
6. 需要正式 C51 授权时，可在 µVision 的 License Management 导入合法 LIC。
