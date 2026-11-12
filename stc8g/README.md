# FOMACracker for STC8G1K08A

把 C8051F300 卡贴固件移植到 **STC8G1K08A-8PIN** 的完整工程，并附带一个
可构建、可测试的 **C++17 参考实现**。

> 原始 C8051F300 固件、反汇编、业务逻辑文档在仓库的 **`C8051`** 分支。
> 本目录位于 `main` 分支。

## 目录

| 路径 | 内容 |
| --- | --- |
| `src/` | STC8G C 固件（协议逻辑与 C8051 版一致，HAL 重新实现） |
| `inc/STC8G.H` | Keil C51 用最小 STC8G 头文件 |
| `inc/stc8g_sdcc.h` | SDCC 用 SFR 定义 |
| `keil/` | Keil C51 工程 `STC8G1K08A.uvproj`、`STARTUP.A51` |
| `Makefile` | SDCC 完整构建（可直接产出 HEX） |
| `cpp/` | C++17 参考实现 + 单元测试（主机运行） |
| `docs/porting.md` | 移植细节、引脚、时钟、IAP、已知限制 |

## 引脚映射（STC8G1K08A-8PIN）

| 信号 | 引脚 | 说明 |
| --- | --- | --- |
| `CARD_IO` | **P3.2** | SIM 卡 I/O，软件 UART（mask bit0） |
| `HOST_IO` | **P3.3** | 主机线，软件 UART（mask bit1） |
| `CARD_RST` | **P5.4** | 卡复位输出；**不要**在 STC-ISP 中把 P5.4 配成 nRST |
| `STATUS_LED` | **P5.5** | 低电平点亮 |
| UART1 TX/RX | **P3.1 / P3.0** | 日志/致命错误；也是 STC-ISP 下载口 |

选择 P3.2/P3.3 做软件 UART，是为了保留 P3.0/P3.1 给 STC-ISP 下载和硬件 UART。

## 硬件/时序假设

- 系统时钟 **24 MHz**（`F_CPU_MHZ`），Timer0/Timer1 均 12T。
- Timer0：STC8G 模式 0（16 位自动重装），沿用原固件的重装值
  （0xFE8F/0xFE91/0xFE92/0xFE8C）。24 MHz 下位时间约 184 µs（约 5.4 kbaud）。
- Timer1：模式 2（8 位自动重装），UART1 模式 1，约 8.9 kbaud（TH1=0xF9）。
- 软件 UART 为 8 数据位、LSB 先发、第 9 位奇偶校验。
- 配置记录 49 字节放在 **0x1E00**（最后一个 512 字节扇区）。
  STC-ISP 下载时把 EEPROM 大小设为 **≥512 字节**（建议 1 KB），
  并确保代码不超过 0x1E00（当前 C51 版 5694 字节）。

如果实际 IRC 不是 24 MHz，修改 `src/app.h` 的 `F_CPU_MHZ`，并按比例调整
`serial.c` 中的 Timer0 重装值；`docs/porting.md` 有说明。

## 构建

### SDCC（可完整产出 HEX）

```bash
cd stc8g
make
# 产物：build/stc8g.ihx（约 6.8 KB，0x0000-0x1ABC）
```

### Keil C51

打开 `keil/STC8G1K08A.uvproj`。

- 工程当前使用通用 8052 模型 + STC8G 参数（8 KB ROM、256 B IRAM、1 KB XRAM），
  因为 Keil 自带器件库没有 STC8G。C51 编译/链接已验证 **0 警告 0 错误**，
  code=5694 字节；本机 Eval 版有 2 KB 链接限制。
- 如已在 STC-ISP 中执行“添加 STC 单片机到 Keil”，可在 Options for Target
  中改选 `STC8G1K08A`。
- 头文件路径为 `..\inc;..\src`。

### 烧录

STC-ISP 6.97C 已安装在 Wine 前缀：

```bash
~/tools/stc-isp/stc-isp.sh
```

步骤：选择 `STC8G1K08A` → 打开 `build/stc8g.ihx` → IRC 选 24 MHz →
EEPROM 大小 ≥512 字节 → 通过 P3.0/P3.1 下载。注意不要把 P5.4 配成复位脚。

### C++17 参考实现

```bash
cd stc8g/cpp
cmake -S . -B build
cmake --build build
./build/firmware_tests
```

> Keil C51 不支持 C++，SDCC 也没有 C++ 前端；`cpp/` 是**主机侧参考实现/仿真器**，
> 用同一套业务逻辑做协议回归测试，不能直接烧到 STC8G。

## 与 C8051F300 版的主要差异

| 项目 | C8051F300 | STC8G1K08A |
| --- | --- | --- |
| 复位/布局 | 0x0200 应用段 + bootloader | 0x0000 独立固件 |
| 配置存储 | Flash 0x1800（PSCTL/FLKEY） | EEPROM 0x1E00（IAP 寄存器） |
| 卡片/主机线 | P0.0 / P0.1 | P3.2 / P3.3 |
| 卡复位 | P0.2 | P5.4 |
| 硬件 UART | SBUF0/SCON0 | SBUF/SCON（UART1） |
| 缓冲区 | 内部 RAM | 1 KB XRAM（`ram63`） |
| 初始化 | 缺失（bootloader 中） | `board.c` 显式配置 |

## 已知限制

- 未在真实 STC8G1K08A 目标板上运行验证。
- 软件 UART 的波特率依赖 IRC；需要与原上位机/手机侧速率匹配时，按实测调整。
- 配置区默认为 0xFF（未配置）；需要一套有效的 49 字节配置才能完整模拟。
- `0x1A00` 外部例程（原 C8051 镜像中缺失）仍为空桩。
- Keil 工程使用通用 8052 器件模型不是 STC8G 官方器件条目；不影响编译，由 STC-ISP 负责烧录。
