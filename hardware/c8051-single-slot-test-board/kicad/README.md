# C8051F300 单卡测试板（基于 au Dual-SIM V0.6）

> **原理图（传统连线版）**：元件在顶部一排，下面每条水平线是一个网络，
> 每个引脚用竖线接到对应网络，交叉处有节点；NC 引脚有非连接标记。
> 网表与 PCB 的 `PAD_NET` 一致。

> **只导入 PCB（最干净）**：`c8051_single_slot_pcb_eprj3.zip`，单个闭合板框、含 `PAD_NET`/走线，不含原理图；适合直接打板或并入现有工程。

> **立创 EDA 直接打开（推荐）**：解压 `c8051_single_slot_eprj3.zip`，用 EasyEDA Pro 打开 `c8051_single_slot.eprj3`。
> 这个版本由官方 `kicad-to-easyeda-eprj3` 转换，PCB 含 `PAD_NET` 和走线网络。
> `*_kicad.zip` 保留给 KiCad 编辑；直接把 KiCad zip 导入立创可能丢网络。


在 `au_Dual-SIM_Test-Board_V0.6` 的机械/接口基础上，改成**一张用户卡**的
C8051F300 测试板：

- 保留 V0.6 的 35 × 50 mm、R1.0 板框、手机 FPC J1、`V G C D K` 5-pin 头、
  用户 SIM 卡座、C2 编程接口和测试点布局。
- **移除 AU 卡座**（V0.6 中 25,30.75 位置）及 `I/O_AU` / `RST_AU` 网络；
  C8051 的 P0.3/P0.4 留空。
- 用户卡（V0.6 的 GSM 侧）保留在 25,11.75，接 P0.5/P0.6。
- 手机 FPC 的 VCC 走独立的 `VCC_PHONE`，板子/用户卡/C8051 走 `VCC`，
  与 V0.6 的电源分离保持一致。

## 文件

- [c8051_single_slot.kicad_pcb](c8051_single_slot.kicad_pcb)：KiCad 10 PCB，已走线，
  `kicad-cli pcb drc` **0 违规 / 0 未连接**
- [c8051_single_slot.kicad_sch](c8051_single_slot.kicad_sch)：原理图，网络已连
- [c8051_single_slot.kicad_pro](c8051_single_slot.kicad_pro)：工程文件
- [c8051_single_slot_kicad.zip](c8051_single_slot_kicad.zip)：导入立创 EDA 用这个
- `build_c8051_pcb.py` / `gen_c8051_sch.py`：生成脚本

## 接口

### 手机 FPC J1（6P）

| 脚 | 网络 | 说明 |
| --- | --- | --- |
| 1 | GND | |
| 2 | NC | |
| 3 | PHONE_IO | → U1 P0.0 |
| 4 | CLK | → U1 P0.2/T0、用户卡 CLK、J2-C |
| 5 | PHONE_RST | → U1 P0.1 |
| 6 | VCC_PHONE | 手机 SIM VCC，独立网络 |
| 7/8 | GND | 固定脚 |

### J2 `V G C D K`

| 脚 | 丝印 | 网络 |
| --- | --- | --- |
| 1 | V | VCC |
| 2 | G | GND |
| 3 | C | CLK |
| 4 | D | C2D |
| 5 | K | C2CK |

C2 编程器接 **V/G/D/K**；C 脚是 SIM 时钟测试点。R1 10k 把 C2CK 上拉到 VCC。

### 用户 SIM U3

| 脚 | 网络 |
| --- | --- |
| 1 VCC | VCC |
| 2 RST | RST_GSM（U1 P0.6） |
| 3 CLK | CLK |
| 4 GND | GND |
| 5 VPP | NC |
| 6 I/O | CARD_IO（U1 P0.5） |
| 7–10 | GND |

### C8051F300 U1（WSON-10）

| 脚 | 信号 | 网络 |
| --- | --- | --- |
| 1 | P0.0 | PHONE_IO |
| 2 | P0.1 | PHONE_RST |
| 3 | VDD | VCC |
| 4 | P0.2/T0 | CLK |
| 5 | P0.3 | NC（原 AU） |
| 6 | P0.4 | NC（原 AU） |
| 7 | P0.5 | CARD_IO |
| 8 | RST/C2CK | C2CK |
| 9 | P0.6 | RST_GSM |
| 10 | P0.7/C2D | C2D |
| 11/EP | GND | GND |

## 测试点

- TP1 `PHONE_IO`、TP2 `PHONE_RST`；
- TP3 `CARD_IO`、TP4 `RST_GSM`、TP5 `CLK`。

## 打板/焊接

- 2 层 FR4，1.6 mm，35 × 50 mm，R1.0。
- U1：C8051F300-GMR，WSON-10 3 × 3 mm、0.5 mm、EP；
  当前用 KiCad 系统 `DFN-10-1EP_3x3mm_P0.5mm_EP1.58x2.35mm`。
- J1/J2/U3 是 V0.6 的自定义 footprint；打板前请按实物/立创料号核对焊盘。
- VCC 由 J2-V 外部 3.0/3.3 V 提供；手机 `VCC_PHONE` 独立，不要并到 VCC。
- 1.8 V SIM 手机不能直接给 C8051 供电（C8051F300 最低 2.7 V）。

## 导入

EasyEDA Pro：`文件 → 导入 → KiCad`，选 `c8051_single_slot_kicad.zip`。
导入后检查符号/封装映射和网络，再进入 PCB 调整。

## BOM 与 AI 器件标准化

- [BOM.csv](BOM.csv)：表头为 `Designator,Quantity,Value,Footprint,MPN,LCSC,Note`，
  可被官方的 **AI 器件标准化** 插件按「通过 BOM 匹配」直接解析。
- 导入后点「匹配依据列」，只勾 **`LCSC`**，再点「匹配」。C 编号会精确对应立创库器件；
  若 C 编号搜不到，改勾 `Value` + `Footprint`，或在该行详情里手动用 C 编号检索。
- TP1–TP5 是 PCB 焊盘、SW1 类焊接跳线没有 LCSC 编号，显示“未匹配”是正常的，不绑定即可。
- 插件只认 `Designator`（或 `位号`）作为位号列；用 `Ref` 会导致导入后**一行都没有**，
  控制台只打印 `No designator column found in headers`。
