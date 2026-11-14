# STC8G1K08A/1K17A 单卡测试板（KiCad）

> **原理图（传统连线版）**：元件在顶部一排，下面每条水平线是一个网络（VCC/GND/CLK/...），
> 每个引脚用竖线接到对应网络，交叉处有节点；J1.2/U3.5 用非连接标记。
> 这是 bus 风格的实际连线图，网表与 PCB 一致。

> **只导入 PCB（最干净）**：`stc8g_test_pcb_eprj3.zip`，单个闭合板框、含 `PAD_NET`/走线，不含原理图；适合直接打板或并入现有工程。

> **立创 EDA 直接打开（推荐）**：解压 `stc8g_test_eprj3.zip`，用 EasyEDA Pro 打开 `stc8g_test.eprj3`。
> 这个版本由官方 `kicad-to-easyeda-eprj3` 转换，PCB 含 `PAD_NET` 和走线网络。
> `*_kicad.zip` 保留给 KiCad 编辑；直接把 KiCad zip 导入立创可能丢网络。


按 `au_Dual-SIM_Test-Board_V0.6` 的机械结构、只保留一张用户卡的 STC8G 测试板
KiCad 工程。对应原有的 `hardware/stc8g-dfn8-test-board`（Gerber/生成器）设计。

## 文件

- `stc8g_test.kicad_pcb`：KiCad 10，4 层（F.Cu / In1 GND / In2 VCC / B.Cu），已走线
- `stc8g_test.kicad_sch`：原理图
- `stc8g_test.kicad_pro`：工程文件
- `stc8g_test_kicad.zip`：导入立创 EDA 用这个
- `build_stc8g_test_pcb.py` / `gen_stc8g_test_sch.py`：生成脚本

PCB DRC：**0 违规 / 0 未连接**（内层平面已填充）。

## 机械

- 板框 35 × 50 mm，R1.0。
- J1 手机 FPC：(5.5, 25.0)，270°。
- J2 `V G C D K`：(9.46, 44.75)。
- U1：(25.0, 44.75)；U3 用户卡座：(25.0, 11.75)，90°。
- C1：(19.5, 46.6)；C2：(16.0, 8.0)。
- 4 层：L1 信号、L2 GND、L3 VCC、L4 信号。

## 引脚

### U1 STC8G1K08A/1K17A（DFN8）

| 脚 | 信号 | 网络 |
| --- | --- | --- |
| 1 | P5.4/T0 | CLK |
| 2 | VCC | VCC |
| 3 | P5.5 | CARD_IO |
| 4 | GND | GND |
| 5 | P3.0 | P3_0（J2-D） |
| 6 | P3.1 | P3_1（J2-K） |
| 7 | P3.2 | PHONE_IO |
| 8 | P3.3 | PHONE_RST |
| EP | GND | GND |

### J1 手机 FPC（6P）

1 GND、2 NC、3 PHONE_IO、4 CLK、5 PHONE_RST、6 VCC、7/8 GND。

### J2 `V G C D K`

1 VCC、2 GND、3 CLK、4 P3_0（STC-ISP D/RX）、5 P3_1（STC-ISP K/TX）。
STC-ISP 接 D/K/G；V 只在手机不供电时给板子供电。

### U3 用户 SIM

1 VCC、2 PHONE_RST、3 CLK、4 GND、5 VPP/NC、6 CARD_IO、7–10 GND。
SKS 的 `RST_GSM` 是空写位，卡复位与手机复位并联。

## 注意

- U1 当前用 KiCad 系统 `DFN-8-1EP_3x3mm_P0.65mm_EP1.7x2.05mm`；如果立创
  STC8G 的 EP/焊盘不同，替换后要重新走线。
- J1/J2/U3 是按 V0.6 尺寸做的自定义 footprint；打板前按实物核对。
- 1.8 V SIM 手机不能直接给 STC8G 供电（最低 1.9 V）；3.0 V 可直接用。
- 原有 4 层 Gerber 仍在 `../out/gerber/STC8G_test_gerber.zip`；本 KiCad 工程
  是同一机械/网络的可编辑版本。
- 原理图 ERC 有库表/网格警告；网表与 PCB 网络一致，PCB DRC 0/0。
