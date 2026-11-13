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
| 手机 SIM CLK 输入 | **P0.2**（T0 外部计数，XBR0=0x03/XBR2=0x42 路由） |
| ETU/位宽输出 | **P0.0** |
| GND | GND |
| VDD | 3.3 V |
| 下载/调试 | C2CK = RST，C2D = P0.7（P0.7 不用于测试输出） |

- `c8051_etu.hex` 和 `c8051_tx.hex` 都输出 P0.0，二选一烧录。
- C8051 的 P0.7 是 C2D，保留给下载器。
- **P0.2/P0.3 不能装外部晶振**：测试固件用内部振荡器，P0.2 要作为 T0 输入；
  如果最小板焊了晶振，需要拆掉或改用没有晶振的板子。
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

## 2.1 从 au Dual-SIM Test Board 引真实手机时钟

`au_Dual-SIM_Test-Board_V0.6` 的网表显示，**CLK 是一个共享网络**：

- C8051F300 U1 **pin 4 = P0.2/XTAL1**，在 SKS 初始化里通过
  `XBR0=0x03`（跳过 P0.0/P0.1）+ `XBR2=0x42`（XBARE + T0E）把 **T0 路由到 P0.2**；
- 手机侧连接器 `a762…`：pin 4 = CLK，pin 3 = I/O_Phone，pin 5 = RST_Phone，pin 6 = VCC；
- au 卡座 `7a98…`：pin 3 = CLK；
- GSM 卡座 `50c8…`：pin 3 = CLK；
- **5-pin C2 下载头 `e62af…`：pin 3 = CLK**，pin 4 = C2D，pin 5 = C2CK，pin 1 = VCC，pin 2 = GND。

实物板照片（V0.6）对应关系：

- 左上角 5-pin 头丝印 **`V G C D K`**：pin1=VCC、pin2=GND、
  **pin3=CLK（手机 SIM 时钟）**、pin4=C2D、pin5=C2CK；
- 左侧 FPC 座标 **Phone**，是手机侧连接器；
- 右侧两个 SIM 卡座分别是 **au** 和 **GSM**；
- 左侧两个 2-pin 测试点是 `au D R` / `Phone D R`（数据/复位），不是时钟；
- 左下 5-pin `GND VPP I/O RST VCC` 是卡侧测试点，也不是手机时钟。

因此可以直接引出：

- **最方便**：左上 5-pin C2 头的 **pin 3（丝印 C = CLK）**；
- 或手机 FPC 连接器的 CLK 引脚；
- 或任一 SIM 卡座 pin 3；
- 或用示波器探 C8051 U1 pin 4（P0.2）。

注意：这个 `CLK` 是**输入网络**，由手机提供；5-pin 头的 C 脚不是 C8051
输出的时钟。用 C2 头烧录 C8051 测试固件时，最好断开手机，避免手机和
编程器同时驱动 CLK。

把 CLK 接到 STC8G 的 **P5.4**，两板共地；建议串 100 Ω，先确认电压摆幅。

注意：

1. CLK 由**手机**产生，不是 C8051 产生；手机不在 SIM 活动状态时可能没有时钟，
   或时钟被停/变频。先用示波器确认频率和连续性。
2. 手机 SIM 可能是 1.8 V/3.0 V；STC8G 在 3.3 V 下的 VIH 约 2.3 V。
   如果实测高电平只有 1.8 V，需要电平转换/比较器后再进 P5.4。
3. 板上的 C8051 早期 SKS au 固件只把 CLK 当 T0 输入，不会从该脚输出 ETU。
   要做 C8051 侧 A/B，需要通过 C2 头重新烧录 `timing-tests/c8051/c8051_etu.hex`
   或 `c8051_tx.hex`（会覆盖原测试固件，先备份）。
4. 如果手机时钟不稳定，可以断开手机，用 3.57 MHz 信号源直接注入 CLK 网络，
   同时供 C8051 和 STC8G 使用。
5. C2 头的 CLK 与手机侧 CLK 是同一网络，接线时不要同时让手机和外部信号源驱动。

## 2.2 用 au 板做时钟中介（推荐接法）

把 au Dual-SIM Test Board 当成“手机时钟分配器”：

```text
au 板 C2 头 pin 3 (C/CLK) ──┬── C8051 最小板 P0.2 (T0)
                            └── STC8G 最小板 P5.4 (T0)
au 板 GND ─────────────────── 两块最小板 GND
```

- C8051 最小板：`XBR0=0x03` 跳过 P0.0/P0.1，`XBR2=0x42` 打开 T0E，T0 自动落到
  **P0.2**；不要接 P0.4。
- STC8G 最小板：T0 固定为 **P5.4**。
- 两块最小板用各自的 **3.3 V** 供电，只与 au 板共地；不要把 au 板的 VCC
  直接并到最小板 VCC（手机 SIM VCC 可能是 1.8 V/3.0 V，电流也不足）。
- CLK 是手机输入网络；au 板上的 C8051 只把它当 T0 输入，不会驱动它。
- 先示波器确认 C 脚的频率/高电平/连续性：
  - 1.8 V 高电平需要电平转换后再进最小板；
  - 手机空闲可能停时钟，此时测试固件会走回退值；
  - 需要稳定时钟时，断开手机，用 3.57 MHz 信号源注入 C 脚，
    同时供两块最小板使用。
- 不要把手机和外部信号源同时接到 CLK。

如果目标是**完整 SKS 协议**而不是只测时序，au 板不能当“手机”用：它是
手机与 SIM 卡之间的卡贴/桥接板。真机协议测试应把手机 SIM 适配器直接接到
最小板的 VCC/CLK/RST/IO/GND，跑完整的 SKS 固件；au 板只作为参考/时钟源。

## 3. 期望波形

| 项目 | 期望 |
| --- | --- |
| ETU | 372 / 3.57 MHz ≈ **104.2 µs** |
| ETU 方波周期 | 2 × ETU ≈ **208.3 µs** |
| `0x55` 单 bit 宽度 | **104.2 µs** |
| 10 位帧（8 数据 + 奇偶 + 停止） | ≈ **1.04 ms** |

## 4. 测试步骤

1. 两板共地，信号发生器 3.57 MHz 接到 C8051 **P0.2** 和 STC8G P5.4。
2. 分别烧录 `*_etu.hex`，示波器：
   - CH1 接手机 CLK（C8051 P0.2 / STC8G P5.4）；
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
