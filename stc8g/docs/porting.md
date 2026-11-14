# SKS → STC8G1K08A 移植说明

## 1. 源码结构

SKS 采用“单一翻译单元 + profile”结构：

- `sks/SuperKeitaiSim.c`：目标组合入口。先由 `firmware_targets/<name>.c`
  选中 profile，再依次包含 board、EF/ATR、io、clock，以及 au 的
  `component.inc` 或非 au 的 `hal.h`/`bridge.h`。
- `firmware/common/`：GPIO、时钟/ETU、延时、T=0 会话、状态机、桥接逻辑。
- `firmware/profiles/<name>/`：每个 profile 自己的 EF 数据、ATR、STK、
  10 字节行为记录和入口组件。
- `firmware_targets/`：本次新增的五个入口包装，负责定义 profile 并包含
  `SuperKeitaiSim.c`。

au 是原始 Mr.SIM/au 实现（`component.inc` 直接定义 `main`）；
SoftBank/NTT 走 `bridge.h` + `session.inc` 的通用桥接/重写路径。

## 2. 硬件信号

SKS 原始 C8051F300 使用：

| 信号 | C8051F300 |
| --- | --- |
| `IO_Phone` | P0.0 |
| `RST_Phone` | P0.1（输入） |
| `IO_GSM` | P0.5 |
| `RST_GSM` | P0.6 |
| 手机 SIM CLK | P0.2（T0 外部计数，XBR0/XBR2 路由） |

STC8G1K08A-8PIN 只有 6 个 GPIO，映射为：

| 信号 | STC8G1K08A |
| --- | --- |
| `IO_Phone` | P3.2 |
| `RST_Phone` | P3.3（输入） |
| `IO_GSM` | P5.5 |
| `CARD_RST` | 与 `RST_Phone` 并联（不占 GPIO） |
| 手机 SIM CLK | P5.4（T0 外部计数） |
| 预留 | P3.0/P3.1（STC Monitor-51 / ISP） |

选择理由：

- P3.0/P3.1 留给 STC Monitor-51 串口仿真和 ISP 下载，固件不驱动。
- 卡复位与手机复位硬件并联，省出一个 GPIO；正常流程与 SKS 的
  `RST_GSM = RST_Phone` 一致，但故障时不能单独拉低卡复位。
- P5.4 是 STC8G1K08A 的 T0 输入，正好用于 ETU 自动测量。
- 卡侧 CLK 由手机 SIM 时钟直连卡座，不需要额外 GPIO。
- 没有余量做硬件 UART；SKS 本身也不需要 UART。

## 3. 端口模式

SKS 通过 `P0MDOUT |= 0x01/0x20` 在发送 1 时短暂切推挽，发送 0 时回到准双向。
STC8G 对应寄存器是 `P3M0/P3M1`、`P5M0/P5M1`，`board.h` 提供：

```c
IO_PHONE_PUSH()    P3M0 |= 0x04; P3M1 &= ~0x04;
IO_PHONE_RELEASE() P3M0 &= ~0x04; P3M1 &= ~0x04;
IO_GSM_PUSH()      P5M0 |= 0x20; P5M1 &= ~0x20;
IO_GSM_RELEASE()   P5M0 &= ~0x20; P5M1 &= ~0x20;
```

`RST_GSM` 在 `board.h` 里是**不占引脚的空写位**（`__bit`/`bit`），
卡复位在硬件上与 `RST_Phone` 并联；`RST_Phone`（P3.3）、`IO_Phone`（P3.2）、
`IO_GSM`（P5.5）、`P5.4` 默认准双向。`P3.0/P3.1` 保持复位默认值，
留给 STC-ISP / Monitor-51，固件不驱动。

## 4. 定时器重排

SKS 原实现：

- **Timer2**：ETU 位定时（16 位自动重装，1T）。
- **Timer0**：`Delay_Ticks`（16 位，强制 1T）。
- **Timer0 外部计数 + Timer1**：测量手机 SIM CLK，得到 `ETU_TICKS`。

STC8G1K08A 没有 Timer2，因此：

| 功能 | STC8G 实现 |
| --- | --- |
| ETU 位定时 | **Timer0**，16 位自动重装，1T |
| `Delay_Ticks` | **Timer1**，16 位，1T |
| 手机时钟测量 | **T0 外部计数（P5.4） + Timer1 1T** |

关键代码：

```c
AUXR = 0xC0;      /* T0x12 = T1x12 = 1 */
TMOD = 0x15;      /* T1 timer mode 1, T0 counter mode 1 */
TH0=TL0=TH1=TL1=0;
TR1=1; TR0=1;
while (TH0 == 0) ;              /* 256 external clocks */
TR1=0; TR0=0;
timer1_val = (TH1<<8)|TL1;
ETU_TICKS = (unsigned long)timer1_val * 93 / 64;
TMOD = (TMOD & 0xF0) | 0x00;    /* T0 mode 0 auto-reload */
```

`ETU_START()`/`ETU_WAIT()`（`board.h`）封装 Timer0 的 1T ETU 计时；
`Delay_Ticks()`（`io.inc`）封装 Timer1。

核心速度与 ETU 的关系：ETU 由手机 SIM 时钟测量得到，`ETU_TICKS` 是 CPU tick
数；CPU 变快时 `ETU_TICKS` 同比增大，实际 ETU 时间不变。需要校准的是
`SKS_DELAY_1US_LOOPS`（推挽脉冲）和 `SKS_DELAY_OVERHEAD`（`Delay_Ticks` 开销）。
无手机时钟时用 `SKS_FALLBACK_ETU_TICKS` 按 `SKS_F_CPU_HZ` 计算回退值。

如果卡座没有时钟，测量会超时，`ETU_TICKS` 回退到
`SKS_FALLBACK_ETU_TICKS`（24 MHz → 2500，36 MHz → 3751 ticks）。
示波器验证见 `docs/timing-test.md`。

## 5. 内存

- SKS 的 `buffer[112]`、`SKS_State`、`sks_loci_saved` 在 STC8G 上放到
  **1 KB XRAM**：`#define idata xdata`（C51）/ `__xdata`（SDCC）。
- IDATA 0x80–0xFF 全部留给栈（启动文件 `SP=0xFF`）。
- 代码/EF 表在 code 区；当前最大 profile 约 7 KB，8 KB Flash 内。

## 6. 构建

```bash
cd stc8g/sks
make                # SDCC，五个 profile
```

Keil：`stc8g/keil/SKS_<profile>.uvproj`，器件参数为 8052 + 8 KB ROM +
256 B IRAM + 1 KB XRAM；C51 编译/链接 0 警告 0 错误，Eval 版只受 2 KB 链接限制。
时序测试工程 `SKS_timing_test.uvproj` / `SKS_timing_tx.uvproj` 小于 2 KB，
Eval 版可直接生成 HEX。

## 7. 未验证项

1. 真实 STC8G1K08A 板上的 ETU 测量与软件 UART 眼图。
2. P5.4 的 T0 复用是否与具体封装一致。
3. 手机 SIM CLK 的频率范围与 `ETU_TICKS` 回退值。
4. 卡侧复位与手机复位的时序（SKS 逻辑把 `RST_GSM` 跟随 `RST_Phone`）。
5. 各 profile 对应的运营商/机型实测。
