# KiCad 10 PCB — STC8G 生产卡贴 FPC

> **原理图（传统连线版）**：元件在顶部一排，下面每条水平线是一个网络，
> 每个引脚用竖线接到对应网络，交叉处有节点；NC 引脚有非连接标记。
> 网表与 PCB 的 `PAD_NET` 一致。

> **只导入 PCB（最干净）**：`stc8g_fpc_pcb_eprj3.zip`，单个闭合板框、含 `PAD_NET`/走线，不含原理图；适合直接打板或并入现有工程。

> **立创 EDA 直接打开（推荐）**：解压 `stc8g_fpc_eprj3.zip`，用 EasyEDA Pro 打开 `stc8g_fpc.eprj3`。
> 这个版本由官方 `kicad-to-easyeda-eprj3` 转换，PCB 含 `PAD_NET` 和走线网络。
> `*_kicad.zip` 保留给 KiCad 编辑；直接把 KiCad zip 导入立创可能丢网络。


> 当前状态：已用 KiCad 10 走线，`kicad-cli pcb drc` 为 **0 违规 / 0 未连接**。
> 工程压缩包：`stc8g_fpc_kicad.zip`（导入立创 EDA 用这个）。

文件：

- [stc8g_fpc.kicad_pcb](stc8g_fpc.kicad_pcb)：KiCad 10 板，已走线
- [stc8g_fpc.kicad_sch](stc8g_fpc.kicad_sch)：原理图（网络已连）
- [stc8g_fpc.kicad_pro](stc8g_fpc.kicad_pro)：工程文件
- `build_fpc_pcb.py` / `gen_fpc_sch.py`：PCB 与原理图生成脚本

## 导入

EasyEDA Pro：`文件 → 导入 → KiCad`，选 `stc8g_fpc_kicad.zip`（包含 `.kicad_pro`、`.kicad_sch`、`.kicad_pcb`）。
导入后检查符号/封装映射和网络，再进入 PCB 调整。

## 内容

- 板框 25 × 15 mm，右下角 3 × 3 mm 倒角。
- `U2`：一个 footprint，F.Cu（手机侧）焊盘 1–9，B.Cu（用户卡侧）焊盘 10–15；
  pad 1 是中央 GND/机械焊盘。
- `U1`：STC8G DFN8（系统 `DFN-8-1EP_3x3mm_P0.65mm_EP1.7x2.05mm`），
  放在原芯片区域（中心约 20.17, 12.65 mm，B.Cu）。
- 网络：VCC、GND、CLK、RST、DATA、DATA_U、ISP_RX、ISP_TX、VPP。

## 芯片引脚（U1）

| DFN8 | 信号 | 网络 |
| --- | --- | --- |
| 1 | P5.4/T0 | CLK |
| 2 | VCC | VCC |
| 3 | P5.5 | DATA_U |
| 4 | GND | GND |
| 5 | P3.0 | ISP_RX |
| 6 | P3.1 | ISP_TX |
| 7 | P3.2 | DATA |
| 8 | P3.3 | RST |
| EP | GND | GND |

## 导入后要做的

1. **核对 U1 land pattern**：当前用的是 KiCad 系统 DFN-8 3×3 0.65 EP1.7×2.05；
   如果立创 STC8G 的 EP/焊盘不同，替换后要重新走线。
2. **已走线**：CLK/RST/VCC/GND 通过过孔连接正反面；C4/C8（pad 5/6）到
   P3.0/P3.1 已换层；VPP（pad 8/14）直通。
3. **柔性板参数**：KiCad 只给铜/阻焊/丝印；覆盖膜、补强、厚度在 EasyEDA/JLC
   的 FPC 工艺里设置，不要按 1.6 mm FR4 下单。
4. **DRC/ERC**：PCB DRC 已 0/0；原理图 ERC 请在导入后跑一遍。

## 注意

- 这根 FPC 的 pad 13（DATA_U）在原 EasyEDA 工程里被改坏；本 PCB 用的是正确值
  （4.0 × 2.5 mm，x=13.516 mm）。原工程的修正版见
  `FOMACracker.worktrees/C8051/ProPrj_SIM卡_pad13fix.epro2`。
- 原理图在 [stc8g_fpc.kicad_sch](stc8g_fpc.kicad_sch)；PCB 与原理图的网络已经对齐。
