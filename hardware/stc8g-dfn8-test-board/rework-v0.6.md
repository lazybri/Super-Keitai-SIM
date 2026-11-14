> 历史方案：这是早期“保留 au+GSM 两个卡座、用跳线二选一”的改造稿。
> 现行 SKS 固件只需要一张用户卡（au 数据为固件虚拟），当前设计见
> [README.md](README.md)，本文件仅作历史参考。

# STC8G1K08A-DFN8 完整测试板改造方案

基于 `au_Dual-SIM_Test-Board_V0.6` 的接口和 STC8G1K08A-36I-DFN8 设计。
目标：保留手机侧 FPC、au/GSM 两个 SIM 卡座、CLK 网络和测试点，用 DFN8
STC8G 替换 C8051F300。

## 1. 先看引脚预算

原板 C8051F300 使用的信号：

| 信号 | C8051F300 |
| --- | --- |
| I/O_Phone | P0.0 |
| RST_Phone | P0.1 |
| CLK | P0.2（T0） |
| I/O_au | P0.3 |
| RST_au | P0.4 |
| I/O_GSM | P0.5 |
| RST_GSM | P0.6 |
| C2D / C2CK | P0.7 / RST |

共 **7 个信号** + 编程口。STC8G1K08A-DFN8 只有 **6 个 GPIO**：

```text
1 P5.4   2 VCC   3 P5.5   4 GND
5 P3.0   6 P3.1  7 P3.2   8 P3.3   EP=GND
```

所以 **DFN8 无法同时、独立地接手机 + au + GSM 三组 I/O/RST**。
能实现的最完整方案是：

- 手机侧完整（I/O、RST、CLK）；
- au/GSM 两个卡座都在，但通过跳线/拨码 **二选一**；
- 两个卡座的复位与手机复位复用；
- P3.0/P3.1 专用于 STC-ISP 下载。

如果必须两卡同时独立工作，需要换 SOP16/20 等更多 GPIO 的 STC8G，或加
外部模拟开关/多路复用器。

## 2. 推荐方案（DFN8，二选一卡座）

### 引脚分配

| DFN8 引脚 | STC8G 信号 | 连接 |
| --- | --- | --- |
| 1 | P5.4 / T0 | 手机 CLK（与 au/GSM 卡座 CLK 共用） |
| 2 | VCC | 手机 SIM VCC（典型 3.0 V）或外部 3.0/3.3 V |
| 3 | P5.5 | `CARD_IO`：SW1 选择 au 或 GSM 卡座 I/O |
| 4 | GND | 公共地 |
| 5 | P3.0 | STC-ISP RX（5-pin 头的 D 脚） |
| 6 | P3.1 | STC-ISP TX（5-pin 头的 K 脚） |
| 7 | P3.2 | `PHONE_IO`：手机 FPC I/O |
| 8 | P3.3 | `PHONE_RST`：手机 FPC RST（输入） |
| EP | GND | 散热焊盘接地 |

### 卡座选择

- `SW1`：2 位拨码/3-pin 跳线，公共端接 P5.5；
  - 位置 1 接 **au 卡座 I/O**；
  - 位置 2 接 **GSM 卡座 I/O**；
  - 未选中的卡座 I/O 加 10 kΩ 上拉到 VCC。
- `AU_RST`、`GSM_RST` 都接 **PHONE_RST**（跟手机复位一起）。
- VCC/CLK/GND 三个卡座全部并联（原板已经是共享 CLK）。

### 5-pin 头复用

原板 5-pin 头丝印 `V G C D K` 改成：

| 丝印 | 新功能 |
| --- | --- |
| V | VCC |
| G | GND |
| C | CLK（手机时钟测试点） |
| D | P3.0（ISP RX） |
| K | P3.1（ISP TX） |

这样同一个头既能烧录 STC8G，也能继续测手机 CLK。

### 接线网络

见 [netlist.csv](netlist.csv)；器件见 [BOM.csv](BOM.csv)。

```text
Phone FPC ── I/O ── P3.2
          ── RST ── P3.3 ──┬── AU_RST
          ── CLK ── P5.4    └── GSM_RST
          ── VCC/GND ── 公共 VCC/GND

AU 卡座 I/O ── SW1-1 ┐
GSM 卡座 I/O ─ SW1-2 ┴─ SW1 common ── P5.5
AU/GSM CLK ─────────────── P5.4（与手机 CLK 同网）
AU/GSM VCC/GND ─────────── 公共 VCC/GND

5-pin: V=VCC G=GND C=P5.4 D=P3.0 K=P3.1
```

## 3. 改造步骤（在 V0.6 板上）

1. 拆掉 C8051F300（U1）及其 C2 相关元件，清理焊盘。
2. 用 **DFN8 转 2.54 mm 转接板** 或直接焊 STC8G1K08A-DFN8；EP 必须接地。
3. 手机 FPC 的 I/O、RST、CLK 分别飞线到 P3.2、P3.3、P5.4；VCC/GND 保持。
4. au/GSM 卡座的 I/O 分别接 SW1 两端，SW1 公共端接 P5.5；
   两个卡座的 RST 并联到手机 RST；CLK/VCC/GND 保持并联。
5. 原 5-pin 头的 D/K 改接 P3.0/P3.1；V/G/C 不变。
6. 加 0.1 µF 去耦（VCC-GND）；P3.0/P3.1 各加 10 kΩ 上拉；
   两个卡座 I/O 各加 10 kΩ 上拉。
7. 检查 VCC：手机 SIM VCC 应为 2.7–3.6 V。若是 1.8 V，
   STC8G 最低 1.9 V 不满足，需要外部 3.3 V + 电平转换，不能只飞线。
8. 用 STC-ISP 通过 5-pin 头的 D/K 下载，确认能识别芯片。
9. 烧录 `timing-tests/stc8g/timing_test_*.hex` 或 SKS profile 固件。

DFN8 很小，直接飞线困难；建议做一块 **DFN8 转 2.54 mm 的小转接板**，把
信号引到原 U1 焊盘附近再飞线。

## 4. 与现有 STC8G 固件的匹配

`stc8g/sks` 当前引脚映射正好是：

| 固件信号 | 引脚 |
| --- | --- |
| IO_Phone | P3.2 |
| RST_Phone | P3.3 |
| PHONE_CLK / T0 | P5.4 |
| IO_GSM（卡侧 I/O） | P5.5 |
| RST_GSM | 空写，硬件跟 RST_Phone |
| ISP | P3.0/P3.1 |

因此推荐方案 **不需要改固件**：P5.5 接 SW1 选中的卡座 I/O，卡座复位跟手机复位，
au/GSM 由 SW1 选择，profile 由烧录的固件决定。

## 5. 如果必须两卡同时独立

DFN8 的 6 个 GPIO 放不下 7 个信号 + ISP。可选：

- 换 **STC8G1K08 SOP16/20**（14+ GPIO）或更大封装，重新分配：
  `PHONE_IO/RST/CLK, AU_IO/RST, GSM_IO/RST, ISP`；
- 或在 DFN8 外加 **模拟开关/多路复用器**（如 74LVC1G3157/74HC4052），
  但控制脚仍需 GPIO 或机械开关，且不能真正同时工作；
- 或者把两个卡座的复位都并到手机复位，用 P3.0 做第二个卡座 I/O，
  通过跳线在下载时断开。这能同时接两个 I/O，但失去独立复位，
  且 P3.0 在启动时被卡驱动可能影响 STC-ISP，**不推荐**。

## 6. 电源/电平注意

- 原板 C8051F300 工作在手机 SIM VCC（典型 3.0 V），没有明显电平转换；
  STC8G1K08A 支持 1.9–5.5 V，3.0 V 可直接工作。
- 若目标手机是 1.8 V SIM，DFN8 不能直接由 1.8 V 供电；需要 3.3 V 电源
  和双向电平转换（SIM I/O 为开漏），或换支持 1.8 V 的方案。
- 手机 SIM VCC 电流有限，不要用它给其他板子供电；本板只给 STC8G 和
  SIM 卡座使用。
- 加 ESD 保护（SIM I/O/CLK/RST 对地）可选，但测试板可以省略。

## 7. 验证清单

1. VCC-GND 无短路，3.0/3.3 V 正常。
2. 5-pin 头 D/K 与 P3.0/P3.1 通断正确，STC-ISP 能识别。
3. SW1 分别选 au/GSM 时，P5.5 与对应卡座 I/O 通断正确。
4. 手机 CLK 在 C 脚可见，频率约 3.57 MHz（或手机实际值）。
5. 烧录 timing_test，P3.1 输出 ETU 方波；烧录 SKS profile，检查 ATR/APDU。
