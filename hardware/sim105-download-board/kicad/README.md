# KiCad 10 PCB — SIM-105-ARP8 下载板

> **原理图（传统连线版）**：元件在顶部一排，下面每条水平线是一个网络，
> 每个引脚用竖线接到对应网络，交叉处有节点；NC 引脚有非连接标记。
> 网表与 PCB 的 `PAD_NET` 一致。

> **只导入 PCB（最干净）**：`download_board_pcb_eprj3.zip`，单个闭合板框、含 `PAD_NET`/走线，不含原理图；适合直接打板或并入现有工程。

> **立创 EDA 直接打开（推荐）**：解压 `download_board_eprj3.zip`，用 EasyEDA Pro 打开 `download_board.eprj3`。
> 这个版本由官方 `kicad-to-easyeda-eprj3` 转换，PCB 含 `PAD_NET` 和走线网络。
> `*_kicad.zip` 保留给 KiCad 编辑；直接把 KiCad zip 导入立创可能丢网络。


> 当前状态：已用 KiCad 10 走线，`kicad-cli pcb drc` 为 **0 违规 / 0 未连接**。
> 工程压缩包：`download_board_kicad.zip`（导入立创 EDA 用这个）。
> J1/J2/U3 仍是占位 footprint，导入后按立创实际封装替换。

文件：

- [download_board.kicad_pcb](download_board.kicad_pcb)：KiCad 10 板，已走线
- [download_board.kicad_sch](download_board.kicad_sch)：原理图（网络已连）
- [download_board.kicad_pro](download_board.kicad_pro)：工程文件
- [download_board.kicad_dru](download_board.kicad_dru)：USB-C 孔间距规则
- 生成脚本：`build_download_pcb.py`、`gen_download_sch.py`

## 导入

EasyEDA Pro：`文件 → 导入 → KiCad`，选 `download_board_kicad.zip`
（包含 `.kicad_pro`、`.kicad_sch`、`.kicad_pcb`、`.kicad_dru`）。

## 内容

- 板框 60 × 40 mm，2 层 FR4。
- `J1`：SIM-105-ARP8 占位 footprint（8 触点 C1–C8 + 4 个机械 pad）。
- `U2`：CH340N，SOP-8。
- `U3`：3.3 V LDO，SOT-23 占位（按 XC6206 的 1 GND / 2 VOUT / 3 VIN）。
- `J2`：USB-C 16P 占位。
- 电阻/电容/按键/LED/测试点。
- 网络：VBUS、GND、+3V3、VCC_CARD、ISP_RX、ISP_TX、UART_TX、UART_RX、
  USB_DP、USB_DM、CC1、CC2、V3、LED_A、TP_RST/CLK/VPP/IO。
- 已走线，PCB DRC 0/0（板级 `min_hole_clearance` 设为 0.15 mm，适配 USB-C 封装）。

## 导入后要做的

1. **替换 J1**：用立创 **SIM-105-ARP8（C920195）** 的 EasyEDA 符号/封装。
   替换后把 8 个焊盘的网络按下面接回去：
   C1=VCC_CARD、C2=TP_RST、C3=TP_CLK、C4=ISP_RX、C5=GND、C6=TP_VPP、
   C7=TP_IO、C8=ISP_TX。
2. **替换 J2**：用立创的 USB-C 16P 封装；D+/D-、VBUS、GND、CC1/CC2 对应
   本文件的 USB_DP/USB_DM/VBUS/GND/CC1/CC2。
3. **核对 U2 CH340N 引脚**（SOP-8）：1 UD+、2 UD-、3 GND、4 RTS、5 VCC、
   6 TXD、7 RXD、8 V3。当前 PCB/原理图已按这个顺序接。
4. **核对 U3 LDO**：XC6206 SOT-23 为 1 GND、2 VOUT、3 VIN；若用 AMS1117，
   引脚顺序不同，要改 footprint。
5. **走线**：USB D+/D- 尽量短且等长；UART TX/RX 串 330Ω；C4/C8 各 10k 上拉；
   VCC_CARD 经 SW1 到 J1.C1，便于 STC-ISP 上电复位。
6. **DRC/ERC**：PCB DRC 已 0/0（`min_hole_clearance` 0.15 mm）；原理图 ERC 导入后跑一遍。

## 注意

- J1/J2/U3 是占位 footprint，**不要直接拿去打板**；先在 EasyEDA 里替换成立创
  的实际封装。
- C6（VPP）只引测试点，不要供电；卡贴内部 C6 与 C6(U) 直通。
- 卡贴背面（8 脚）朝下放进卡座，正面芯片朝上；确认翻盖不压芯片。
