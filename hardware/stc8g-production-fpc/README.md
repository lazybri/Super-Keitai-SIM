# STC8G 生产卡贴 FPC（基于原 C8051 工程）

来源：`ProPrj_SIM卡_2026-11-14.epro2`（EasyEDA Pro，25 × 15 mm 双面 2FF）。
本目录给出改 STC8G1K08A/1K17A DFN8 的设计约束、修正后的 `SIM2` 焊盘表和网络表；
具体走线在 EasyEDA 里复制原工程后修改。

## 1. 原工程里损坏的焊盘

原主 PCB 使用的 `SIM2` footprint 中，**U2 pad 13（DATA(U)）被改坏**：

| 项目 | 当前（坏） | 正确 |
| --- | --- | --- |
| 中心 | (230, -65) mil | (178.1299, -54.3425) mil |
| 尺寸 | 72.04 × 98.43 mil | 157.48 × 98.43 mil |
| 层 | Bottom | Bottom |

其余 14 个 pad 都是 157.48 × 98.43 mil（pad 1 是 165 × 425 mil 的中央 GND/机械焊盘）。
修正后与工程里 `f4324b..._e1` 的正确副本一致。

EasyEDA 修法：

1. 打开 `SIM2` footprint（或主 PCB 的 U2）；
2. 选中 pad 13（DATA(U)）；
3. 中心 X = 178.1299 mil，Y = -54.3425 mil；
4. 宽 157.48 mil，高 98.43 mil；
5. 确认在 Bottom 层，和 pad 7（DATA）上下对齐。

## 2. 机械结构

- 板框 **25 × 15 mm**，右下角 **3 × 3 mm 倒角**，沿用原工程。
- **正面**（用户卡侧）：6 触点 + U1 芯片。
- **背面**（手机侧）：8 触点。
- 焊盘 **4.0 × 2.5 mm**，行距约 **2.727 mm**，两列中心距约 **9.05 mm**（沿用原工程，不改成 ISO 2FF）。
- U2 pad 1 是中央大 GND/机械焊盘，保留。

## 3. 焊盘表

见 [sim2_pads.csv](sim2_pads.csv)。坐标同时给出 EasyEDA 的 mil 值和相对板左下角的 mm 值。

关键修正：pad 13 必须回到 `(178.1299, -54.3425)`、`157.48 × 98.43 mil`。

## 4. 网络表

见 [netlist.csv](netlist.csv)。

| 网络 | U2 pad | STC8G |
| --- | --- | --- |
| VCC | 2 / 10 | pin 2 |
| GND | 1 / 9 / 15 | pin 4 + EP |
| CLK | 4 / 12 | pin 1 P5.4 / T0 |
| RST + RST(U) | 3 / 11（短接） | pin 8 P3.3 |
| DATA（手机） | 7 | pin 7 P3.2 |
| DATA(U)（用户卡） | 13 | pin 3 P5.5 |
| NET9（C4） | 5 | pin 5 P3.0 / RxD |
| NET5（C8） | 6 | pin 6 P3.1 / TxD |
| VPP + VPP(U) | 8 / 14（直通/0Ω） | 不接 MCU |

- 手机不接 C4/C8，所以 pad 5/6 可以只为下载座优化位置；
- 其余 6 个手机触点保持原位置；
- VPP 直通，不占用 GPIO。

## 5. 芯片

- 原 U1：C8051F300-GMR，WSON-10 3 × 3 mm、0.5 mm、EP。
- 新 U1：STC8G1K08A/1K17A，DFN8 3 × 3 mm、0.65 mm、EP。
- **芯片中心和区域保持原位**；DFN8 用立创/EasyEDA 标准 footprint。
- EP 接 GND；VCC-GND 加 100 nF（空间允许时）。
- 旋转按走线选：建议 P5.4（pin 1）朝 CLK，P3.0/P3.1（pin 5/6）朝 NET9/NET5，
  P3.2/P5.5（pin 7/3）朝 DATA/DATA(U)，P3.3（pin 8）朝 RST。

## 6. 下载口

- 背面 C4（U2 pad 5 / NET9）→ **P3.0 / RxD**；
- 背面 C8（U2 pad 6 / NET5）→ **P3.1 / TxD**；
- 下载座使用 XUNPU **SIM-105-ARP8**（LCSC C920195），8 触点 C1–C8。
- 详见 [../sim105-download-board/README.md](../sim105-download-board/README.md)。

## 7. KiCad 工程与原生 EasyEDA 工程

- [kicad/stc8g_fpc.kicad_pcb](kicad/stc8g_fpc.kicad_pcb)：KiCad 8 板框 + U2/U2B + DFN8 + 网络，
  **仅作导入源**；原生 EasyEDA 工程已经完成布局、走线与 DRC。
- [kicad/README.md](kicad/README.md)：导入步骤、芯片引脚、需要替换的占位。
- 原生 EasyEDA 工程（FPC 工程 Board1）：15 个焊盘，正面 10–15 为用户卡触点 + U1，
  背面 1–9 为手机触点（含 GND）；缺口/芯片在左下，丝印在右下；B.Cu 整片 GND 铜皮，
  **DRC 0**，用作打板版本。
- 修正后的 C8051 工程：
  `/home/zsyizh/proj/FOMACracker.worktrees/C8051/ProPrj_SIM卡_pad13fix.epro2`
  （只修了 SIM2 的 pad 13，其余保持原样；原工程未改动）。

## 8. 未完成

- KiCad 源文件未走线；DFN8 是占位 footprint，实际打板以原生 EasyEDA 工程为准。
- 柔性板的覆盖膜/补强/厚度按原工程工艺，不要按普通 1.6 mm FR4 下单。
- 本机未安装 KiCad；`.kicad_pcb` 只用 `kiutils` 解析过，未跑 DRC/ERC。
