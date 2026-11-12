# 项目上下文

本文件记录 FOMACracker 项目的背景、分支结构、关键结论和工具链状态，方便后续接手。

## 1. 项目背景

- 目标固件是 **SIM 卡贴（卡贴单片机）** 固件，属于 Mr.SIM 系列。
- 原始镜像 `2.23_analysis.bin`（5376 字节）从 **PC 端固件更新软件** 中拆出，
  是 C8051F300 的**应用段更新包**，不是完整 8 KB Flash。
- 卡贴的用途：串在手机与 SIM 卡之间，拦截/改写手机对 ICCID、IMSI、SST、LOCI
  等 SIM 文件的读取，返回伪造内容，使手机接受该 SIM/网络。

## 2. 分支与目录

| 位置 | 内容 |
| --- | --- |
| `main` | STC8G1K08A 移植工程（`stc8g/`）+ C++17 参考实现 |
| `C8051` | 原始 C8051F300 固件、反汇编、Keil/SDCC 工程、业务逻辑与对比文档 |

`main` 目录：

- `stc8g/src/`：STC8G C 固件（协议逻辑与 C8051 版一致）
- `stc8g/keil/`：Keil C51 工程 `STC8G1K08A.uvproj`、`STARTUP.A51`
- `stc8g/inc/`：STC8G 头文件（Keil / SDCC）
- `stc8g/cpp/`：C++17 主机参考实现 + 8 组协议测试
- `stc8g/docs/porting.md`：移植细节

`C8051` 分支关键文档：

- `docs/business-logic.md`：设备定位、双 UART、帧协议、INS 分派、EF/配置流程
- `docs/reversing/analysis.md`：镜像布局、基址判定、函数/数据表
- `docs/reversing/comparison.md`：0x0200 重建版与原固件对比
- `docs/reversing/disassembly.asm`：完整递归反汇编

## 3. C8051F300 镜像结论

- 文件 0x1500 字节，对应 Flash **0x0200–0x16FF**；逻辑地址 = 文件偏移 + 0x200。
- 0x0200 入口：`LJMP 0x16DE`（启动）、`LJMP 0x1A00`（外部例程）。
- 0x16DE 启动：`MOV SP,#0A2h` / `LJMP main`。
- 未包含：0x0000–0x01FF（向量表/bootloader/初始化）、0x1800 配置页默认值、
  0x1A00 例程。PC 升级工具很可能只下发 0x1500 字节应用窗口。
- 配置记录：49 字节，原址 0x1800；STC8G 版改到 0x1E00。
- 主要硬件：P0.0 卡侧软件 UART、P0.1 主机侧软件 UART、P0.2 卡复位；
  Timer0 位定时；硬件 UART 仅日志/致命错误。

### EF 对照（卡贴业务）

| FID | 文件 | 固件行为 |
| --- | --- | --- |
| 2FE2 | ICCID | 返回伪造的 10 字节 ICCID |
| 6F07 | IMSI | 专用配置更新流程 |
| 6F31 | HPPLMN | 返回 1 字节 `FF` |
| 6F38 | SST | 伪造服务表 |
| 6F40 | MSISDN | READ RECORD，14 字节记录 |
| 6F48 | CBMID | 返回全 0 |
| 6F7B | FPLMN | 返回全 `FF` |
| 6F7E | LOCI | 7 字节卡数据 + 4 字节配置 = 11 字节 |
| 6FAD | EF_AD | 返回 4 字节 `00 00 01 02` |
| 6F53 | 未确认 | 14 字节配置块，SELECT 返回 `9F 0F` |

## 4. STC8G1K08A 移植决策

| 项目 | 选择 |
| --- | --- |
| 包型 | STC8G1K08A-8PIN（SOP8/DIP8） |
| 卡 I/O | P3.2 |
| 主机线 | P3.3 |
| 卡复位 | P5.4（下载时不要配成 nRST） |
| LED | P5.5，低电平点亮 |
| UART1 | P3.0/P3.1，日志/致命错误，也是 ISP 下载口 |
| 系统时钟 | 24 MHz（`F_CPU_MHZ`） |
| Timer0 | 模式 0（16 位自动重装），12T，沿用原重装值 |
| Timer1 | 模式 2，UART1 模式 1，约 8.9 kbaud（TH1=0xF9） |
| 配置存储 | IAP/EEPROM 0x1E00–0x1FFF（512 字节扇区） |
| 协议缓冲 | 1 KB XRAM 中的 `ram63[0x30]` |
| 栈 | IDATA，SP=0xFF |

注意事项：

- STC8G 的 XFR 访问需要 `P_SW2 |= 0x80`；IAP 用 `IAP_CONTR/IAP_TPS/...`。
- STC-ISP 下载时把 EEPROM 大小设为 ≥512 字节。
- 软件 UART 位时间依赖 IRC；若换时钟，改 `F_CPU_MHZ` 并调整 `serial.c` 重装值。
- Keil 工程使用通用 8052 模型 + STC8G 参数（Keil 器件库没有 STC8G）；
  C51 编译/链接 0 警告 0 错误，但本机 Eval 版有 2 KB 链接限制。

## 5. 构建与验证状态

| 目标 | 命令 | 状态 |
| --- | --- | --- |
| STC8G SDCC | `cd stc8g && make` | 通过，6845 字节，0x0000–0x1ABC |
| STC8G Keil | 打开 `stc8g/keil/STC8G1K08A.uvproj` | 0 警告 0 错误，code=5694；仅 Eval 2 KB 限制 |
| C++ 参考 | `cmake -S stc8g/cpp -B stc8g/cpp/build && cmake --build ... && ./build/firmware_tests` | 8 组测试全部通过 |
| C8051 SDCC | `C8051` 分支 `firmware && make` | 通过，约 5.9 KB |
| C8051 0x0200 | `make app0200` | 代码 0x0200–0x1739，表 0x1740/0x1C00，避开配置页/0x1A00 |

- 所有构建均未在真实硬件上运行验证。
- C8051 重建版与原固件不是逐字节一致（约 1.2% 相同，14/14 数据表一致）。

## 6. 工具链环境

- Wine 前缀：`~/.local/share/wineprefixes/keil`（wine 11.21）。
- Keil C51 v9.61：`C:\Keil_v5`，Eval 版（2 KB 链接限制）。
- STC-ISP 6.97C：`~/tools/stc-isp/STC-ISP-v6.97C.exe`，启动器
  `~/tools/stc-isp/stc-isp.sh`；MFC42 已通过 winetricks 安装。
- STC8G 头文件：`C:\Keil_v5\C51\INC\STC\STC8G.H`（项目内也有一份 `stc8g/inc/STC8G.H`）。
- SDCC 4.6.0、CMake、g++、gh CLI 可用；sudo 在工具沙箱内不可用，系统包由用户手动安装。

## 7. 已知限制与后续

1. 未做真实 STC8G1K08A 板级验证（软件 UART 时序、IRC、EEPROM 分区）。
2. 原 C8051 镜像缺 0x0000–0x01FF、0x1800 默认值、0x1A00 例程；
   `cmd43` 的 0x33 分支为空桩。
3. C++ 工程是主机侧参考/仿真，不能直接用 Keil C51 编译为 8051 固件。
4. 若后续拿到完整 8 KB dump，可补齐 C8051 初始化、配置默认值与 0x1A00；
   STC8G 侧只需同步配置/时序。
5. 需要正式 C51 授权时，可在 µVision 的 License Management 导入合法 LIC。
