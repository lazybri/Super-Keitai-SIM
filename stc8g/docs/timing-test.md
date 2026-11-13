# STC8G1K08A 时序对比测试

目标：用示波器/逻辑分析仪确认 SKS 在 STC8G 上的 ETU、位宽和手机时钟对齐，
尤其是 STC8G 内核比 C8051F300 快时，软件开销是否影响 SIM 时序。

## 1. 测试固件

| 固件 | 输出 | 用途 |
| --- | --- | --- |
| `timing_test` | P3.1 每个 ETU 翻转 | 直接测 ETU 周期 |
| `timing_tx` | P3.2 反复发送 `0x55` | 测实际数据位宽/帧长 |

构建（SDCC）：

```bash
cd stc8g/sks
make F_CPU_HZ=36000000     # 36 MHz；24 MHz 时用默认值
```

或 Keil：`keil/SKS_timing_test.uvproj`、`keil/SKS_timing_tx.uvproj`
（Eval 版可链接，生成 `keil/build/SKS_timing_*.hex`）。

烧录到 STC8G1K08A；IRC 频率必须与构建时的 `SKS_F_CPU_HZ` 一致。
`timing_test` 会驱动 P3.1，**不要同时使用 STC Monitor-51 硬件仿真**
（Monitor 也占用 P3.0/P3.1）；用普通烧录 + 示波器测量。

## 2. 接线

| 信号 | 引脚 | 说明 |
| --- | --- | --- |
| 手机 SIM CLK | P5.4 | 输入到 T0，测量 ETU 的参考 |
| ETU 测试输出 | P3.1 | `timing_test` 方波 |
| 手机 I/O | P3.2 | `timing_tx` 数据波形 |
| GND | GND | 示波器地 |

## 3. 期望值

手机 SIM CLK 假设 3.57 MHz（T=0，372 clocks/ETU）：

| 项目 | 期望 |
| --- | --- |
| ETU | 372 / 3.57 MHz ≈ **104.2 µs** |
| `timing_test` P3.1 周期 | 2 × ETU ≈ **208.3 µs** |
| `timing_tx` 位宽 | **104.2 µs** |
| `timing_tx` 10 位帧（8 数据 + 校验 + 停止） | ≈ **1.04 ms** |

Timer0 重装值随 CPU 频率变化，但 ETU 时间不变：

| F_CPU | 有手机时钟时的 ETU_TICKS（约） | 无手机时钟回退值 |
| --- | --- | --- |
| 24 MHz | 2501 | 2500 |
| 36 MHz | 3751 | 3751 |

## 4. 测量步骤

1. 烧录 `timing_test`，示波器 CH1 接 P5.4（手机 CLK），CH2 接 P3.1。
2. 确认 P3.1 方波周期 = 2 × ETU；ETU 应等于 372 个手机 CLK 周期。
3. 烧录 `timing_tx`，CH2 接 P3.2，测 `0x55` 的每个 bit 宽度和帧长。
4. 对比 C8051F300 原始固件的同一波形（如果有原机）：
   - ETU/位宽应一致；
   - 允许的偏差主要来自 `Delay_1us` 推挽脉冲和 `Delay_Ticks` 固定开销。
5. 若偏差明显：
   - 确认 STC-ISP 的 IRC 与 `SKS_F_CPU_HZ` 一致；
   - 确认 Timer0/Timer1 都是 1T（`AUXR=0xC0`）；
   - 微调 `SKS_DELAY_OVERHEAD`（默认 45 ticks）；
   - 微调 `SKS_DELAY_1US_LOOPS`（默认 4；36 MHz 可试 6）。

## 5. 关于“内核快 12 倍”

SKS 的 ETU 不是由 CPU 循环计数产生的，而是：

1. 用 T0 数 256 个**手机 SIM 时钟**；
2. 用 T1 (1T) 测这 256 个时钟对应多少 CPU tick；
3. 按 `ETU_TICKS = timer1_val * 93 / 64` 得到 372 clocks/ETU 的 CPU tick 数；
4. Timer0 以 1T 自动重装产生 ETU。

因此 CPU 频率升高时 `ETU_TICKS` 同比增大，**实际 ETU 时间不变**。需要校准的
只是软件开销（推挽脉冲、`Delay_Ticks` 进入/退出、位循环中的几条指令），
这些都可以用上面的测试固件量出来。

## 6. 复位复用说明

`CARD_RST` 与 `RST_Phone` 在硬件上并联，P3.0/P3.1 留给 STC Monitor-51。
源码里的 `RST_GSM` 是空写，正常流程下卡复位跟随手机复位；故障时不能再
单独把卡复位拉低。测试时如果需要手动复位卡，直接拉低手机复位即可。
