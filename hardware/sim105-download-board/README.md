# SIM-105-ARP8 8 触点下载座 + USB-TTL 下载板

用于 STC8G 生产卡贴的工厂烧录/救砖。卡贴**背面（手机侧 8 脚）朝下**放进卡座，
正面芯片朝上；下载板只接触背面的 C1/C5/C4/C8，不碰芯片。

## 1. 卡座

- XUNPU **SIM-105-ARP8**，LCSC **C920195**。
- 8 触点 **C1–C8**（EasyEDA 符号确认：C1–C4 一侧，C8–C5 另一侧），无卡检测。
- 翻盖 + 退卡，29.9 × 17.35 × 2.5 mm。
- 不要选 `SIM-105B-ARP8`：它是带 CD 的 1.8 mm 版本，多出的脚不是 C4/C8。

## 2. 接线

| 卡座脚 | 网络 | 说明 |
| --- | --- | --- |
| C1 VCC | +3V3 | 下载板 3.3 V |
| C2 RST | TP1 | 可选测试点 |
| C3 CLK | TP2 | 可选测试点 |
| C4 | ISP_RX | 330Ω → CH340 TXD；10k 上拉到 VCC_CARD |
| C5 GND | GND | |
| C6 VPP | TP3 | 卡贴内已直通，**不要供电** |
| C7 I/O | TP4 | 可选测试点 |
| C8 | ISP_TX | 330Ω → CH340 RXD；10k 上拉到 VCC_CARD |

```text
USB-C ── 5V ── 3.3V LDO ── +3V3 ── SW1 ── VCC_CARD ── J1.C1
                 │                              ├── 10k ── J1.C4
                 ├── CH340N VCC                 └── 10k ── J1.C8
                 └── GND

CH340N TXD ── 330Ω ── C4 (ISP_RX → FPC P3.0)
CH340N RXD ── 330Ω ── C8 (ISP_TX → FPC P3.1)
USB D+/D- ── USB-C
```

- 上拉、串联电阻、电源开关都放在下载板上，卡贴不加器件。
- SW1 用按钮/load switch 给 STC-ISP 做上电；也可以让 1K08A/1K17A 固件检测
  8 个 `0x7F` 后 `IAP_CONTR=0x60` 软复位，省掉按键。

## 3. 使用

1. 卡贴背面朝下放进卡座，翻盖锁紧；确认芯片面朝上、不被翻盖压到。
2. USB 接 PC，打开 STC-ISP，选芯片、hex、IRC 频率。
3. 点“下载”，按 SW1 上电。
4. 系统区握手并烧录。
5. 1K08A 和 1K17A 都走 UART ISP；1K17A 可以先烧 BL，再走 SIM 触点做 PCSC 更新。

## 4. BOM

见 [BOM.csv](BOM.csv)。关键料：

| Ref | 器件 | LCSC |
| --- | --- | --- |
| J1 | SIM-105-ARP8 | C920195 |
| U2 | CH340N（SOP-8） | C2977777 |
| U3 | XC6206P332MR-G（SOT-23-3） | C5446 |
| J2 | TYPE-C-31-M-12（16P） | C165948 |
| SW1 | 2.54 mm 2P 排针 + 跳帽 | C492401 |
| TP1–TP4 | TESTPOINT-TH_BD3.2 | C9900007422 |

PCB 为 EasyEDA Pro 原生工程，60 × 40 mm、2 层，J1 在左侧、USB-C 在底边，
TP1–TP4 在左下角（5 mm 间距）。

## 5. 机械注意

- 卡贴 0.8 mm + 芯片；ARP8 高 2.5 mm，翻盖通常有余量，但务必用实物试压。
- 卡座 29.9 × 17.35 mm，下载板建议 ≥ 45 × 30 mm，方便放 USB-C 和按钮。
- 卡贴的 4.0 × 2.5 mm 大焊盘比 ISO 2FF 大，ARP8 的触点应能覆盖；
  仍建议先用万用表逐脚确认 C1/C5/C4/C8 通断。
