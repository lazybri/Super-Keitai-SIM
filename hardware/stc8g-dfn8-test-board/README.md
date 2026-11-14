# STC8G1K08A-DFN8 单用户卡测试板（重制版）

按 `au_Dual-SIM_Test-Board_V0.6` 的机械结构重画、但只保留**一张用户实体卡**
的 STC8G 测试板，可直接打板。对应 SKS 固件的实际结构：

```text
手机侧 ── SKS ── 虚拟 au 卡（ATR + MF/7F10/7F25 EF，全在固件里）
                    └── 只有 7F20（GSM/网络）透传 ── 用户实体卡
```

因此板上只需要**一个 SIM 卡座**、一根卡侧 I/O（P5.5），不需要原 au 卡，
也不需要 au/GSM 二选一跳线。

- 生成脚本：[gen/board.py](gen/board.py)
- KiCad 工程：[kicad/stc8g_test_kicad.zip](kicad/stc8g_test_kicad.zip)（4 层，已走线，DRC 0/0）
- 原理图：[out/schematic.pdf](out/schematic.pdf)
- PCB 图：[out/pcb_top.pdf](out/pcb_top.pdf)、[out/pcb_assembly.pdf](out/pcb_assembly.pdf)
- 可直接下单的 Gerber：`out/gerber/STC8G_test_gerber.zip`

> 旧的两卡座改造方案保留在 [rework-v0.6.md](rework-v0.6.md)，仅作历史参考；
> 当前设计和固件都以“一张用户卡”为准。

## 1. 交付物

| 文件 | 内容 |
| --- | --- |
| `out/schematic.svg/pdf` | 原理图（网络标签式，含引脚表和注意事项） |
| `out/pcb_top.svg/pdf` | 顶层布线 + 丝印，1:1 |
| `out/pcb_bottom.svg/pdf` | 底层布线（Gerber 坐标，非镜像），1:1 |
| `out/pcb_assembly.svg/pdf` | 装配/打板图，带 35 × 50 mm 尺寸 |
| `out/pcb_gnd.svg/pdf` | L2 地平面与隔离孔 |
| `out/pcb_vcc.svg/pdf` | L3 电源平面与隔离孔 |
| `out/gerber/STC8G_test_gerber.zip` | 4 层 Gerber + 钻孔，**下单用这个** |
| `out/netlist.csv` | 网络表 |
| `out/bom.csv` | BOM（含建议料号） |
| `out/cpl.csv` | SMT 贴片坐标（U1/J1/U3/C1/C2） |
| `out/drc.txt` | 生成时的 DRC/连通性/板边检查结果 |

顶层同名的 `netlist.csv`、`BOM.csv` 是 `out/` 的副本，方便直接查看。

## 2. 机械与层叠

- 板框：**35 × 50 mm**，四角 R1.0 mm，与原 V0.6 一致。
- 定位沿用原板（mm，原点在左下角）：
  - 手机 FPC `J1`：(5.5, 25.0)，旋转 270°；
  - 5-pin 头 `J2`：(9.46, 44.75)，丝印 `V G C D K`；
  - 用户卡座 `U3`：(25.0, 11.75)，旋转 90°。
- 原 au 卡座位置（25.0, 30.75）和 J3 位置留空；板子仍保持原 V0.6 外形。
- 层叠（4 层，1.6 mm FR4）：

| 层 | 用途 | Gerber |
| --- | --- | --- |
| L1 | 信号/元件面 | `F_Cu` |
| L2 | **GND 平面** | `In1_Cu` |
| L3 | **VCC 平面** | `In2_Cu` |
| L4 | 信号/焊接面 | `B_Cu` |

> 不是 2 层板。内层是整片 GND/VCC，所有 SMD 电源脚通过过孔下到平面。
> 下单时选 4 层、1.6 mm、1 oz、沉金/喷锡均可。

制作参数（生成时已按此检查）：

- 最小线宽 0.25 mm；电源/地过孔扇出 0.25 mm；
- 过孔 0.60/0.30 mm（钻 0.30 mm），全部盖油；
- 铜-铜间距 ≥ 0.20 mm；内层平面隔离 0.30 mm；
- 插件孔 1.00 mm（J2），板边留 0.30 mm 以上。

## 3. 电路说明

### 3.1 STC8G 引脚

`STC8G1K08A-36I-DFN8` / `STC8G1K17A-36I-DFN8`，DFN-8 3×3 mm，0.65 mm 间距，
底部散热焊盘接 GND。**NTT+SB 四合一的优化版（STK 关，7004 B）可以放进
8 KB 的 1K08A**；STK 开、或要同时放 au + NTT/SB 时用 17 KB 的 1K17A。
两者封装/脚位相同，PCB 不用改。

> 注意：1K08A 的 8 KB 代码和 4 KB EEPROM 是**同一片 12 KB 物理 Flash 里的固定划分**
> （不是两颗独立存储器，也不能在 ISP 下载时自定义比例）；code 区不能通过 IAP 自写，
> EEPROM 区也不能取指。可用 `IAP_CONTR=0x60` 软复位到系统区，由 STC 系统 ISP
> （UART 或软件 USB）更新，不需要编程器。PCSC/自定义 BL 更新固件必须用 IAP 型的 1K17A。
> 1K08A 适合固定固件、台架测试和在线仿真（1K17A 不支持仿真/USB 下载）。
>
> 当前开发顺序：先用本测试板的 **1K08A** 调单个 profile 的 ETU/软件 UART 时序；
> 时序稳定后，生产 FPC 换 **1K17A**，再做 PCSC bootloader/app 分区。

| 引脚 | 名称 | 板上连接 | 网络 |
| --- | --- | --- | --- |
| 1 | P5.4 / **T0** | 手机 FPC CLK、用户卡 CLK、J2-C | `CLK` |
| 2 | VCC | 手机 SIM VCC、用户卡 VCC、J2-V | `VCC` |
| 3 | P5.5 | 用户卡 I/O（U3 pin6） | `CARD_IO` |
| 4 | GND | 公共地、J2-G、散热焊盘 | `GND` |
| 5 | P3.0 | J2-D（STC-ISP 下载） | `P3_0` |
| 6 | P3.1 | J2-K（STC-ISP 下载） | `P3_1` |
| 7 | P3.2 | 手机 FPC I/O | `PHONE_IO` |
| 8 | P3.3 | 手机 FPC RST + 用户卡 RST | `PHONE_RST` |
| EP | GND | 地平面 | `GND` |

P5.4 是 STC8G1K08A-8PIN 的 T0 输入，正好用于 SKS 的“数 256 个手机 SIM 时钟”。

### 3.2 手机侧与用户卡

```text
Phone FPC J1
  pin1 GND ─────────────── GND
  pin2 NC
  pin3 I/O ─────────────── U1 P3.2 (PHONE_IO)
  pin4 CLK ─────────────── U1 P5.4 (T0) + U3 pin3 (CLK) + J2-C
  pin5 RST ─────────────── U1 P3.3 (PHONE_RST) + U3 pin2 (RST)
  pin6 VCC ─────────────── VCC（U1、U3、J2-V）

用户卡 U3
  pin1 VCC   pin2 RST   pin3 CLK
  pin4 GND   pin5 VPP(NC)
  pin6 I/O ─────────────── U1 P5.5 (CARD_IO)
```

- **只需要一张用户卡**：au 的 ATR 和 MF/7F10/7F25 EF 由固件虚拟；
  只有 7F20（GSM/网络）目录会透传到这张物理卡。
- **CLK 是一个共享网络**：手机产生的 SIM 时钟送到用户卡和 P5.4。
- **卡复位与手机复位硬件并联**：`RST_GSM` 在固件里是空写位，正常流程跟随
  `RST_Phone`；故障时不能单独拉低卡复位。
- VPP（卡座 pin5）不接。
- 原 au 卡座的网络已经删除，板子上没有第二个卡座。

### 3.3 5-pin 头 J2

| 丝印 | 引脚 | 功能 |
| --- | --- | --- |
| V | 1 | VCC（手机 SIM VCC） |
| G | 2 | GND |
| C | 3 | CLK（手机 SIM 时钟，也是 P5.4/T0） |
| D | 4 | P3.0（STC-ISP RX） |
| K | 5 | P3.1（STC-ISP TX） |

用 STC-ISP 下载时接 **D/K/G**（可选 **V** 只在手机不供电时给板子供电，
两者不要同时接）。C 脚可继续用示波器测手机时钟。

### 3.4 去耦

- `C1` 100 nF：U1 电源去耦；
- `C2` 100 nF：用户卡座去耦。

## 4. BOM

见 [BOM.csv](BOM.csv)。关键料：

| Ref | 器件 | 立创料号 |
| --- | --- | --- |
| U1 | STC8G1K17A-36I-DFN8（STK 开/双区块） | C3013133 |
| U1 | STC8G1K08A-36I-DFN8（ntt_sb 优化版，固定固件） | C915664 |
| J1 | 1.0-6P CTXJ-H2.5 119（首韩，下接/抽屉式，H2.5） | C5373507 |
| J2 | PZ254V-11-05P 2.54 mm 5P 排针 | C492404 |
| U3 | HYCW209-SIM06-180B 6P mini-SIM 卡座 | C42421473 |
| C1/C2 | 100 nF 0805 25 V X7R | C53084462 |

表头为 `Designator,Quantity,Value,Footprint,MPN,LCSC,Note`，可被 EasyEDA Pro
的「AI 器件标准化 → 通过 BOM 匹配」直接解析。导入后在「匹配依据列」里只勾
`LCSC`，即可按 C 编号精确绑定；只勾 `Value` 时会按型号关键词搜索。

`out/cpl.csv` 只含 SMT 器件；J2 是插件，不参与贴片。

## 5. 装配与上电检查

1. 先焊 U1（DFN8 底部散热焊盘必须吃锡并接地），再焊 FPC/卡座/排针。
2. 万用表检查：
   - VCC-GND 不短路；
   - J2 的 V/G 与板上的 VCC/GND 通断；
   - U3 的 pin6 与 U1 pin3（P5.5）通断；
   - U3 的 pin3（CLK）与 J2-C 通断，pin2（RST）与手机 FPC pin5 通断。
3. 不插手机、不插卡，先用外部 3.0/3.3 V 从 J2-V/G 供电，测静态电流。
4. 接 STC-ISP：J2-D/K/G，给板子上电，确认能识别芯片；IRC 按固件选
   24 MHz 或 36 MHz。若识别不到，先断开手机和卡座。
5. 烧录 `timing-tests/stc8g/timing_test_*.hex`，示波器测 P3.1 的 ETU 方波
   （≈208 µs 周期），再用手机/信号源看 P5.4 的时钟。
6. 插卡测试前，先用示波器确认手机 SIM CLK 的幅值：3.0 V 可以直接用；
   1.8 V 见第 6 节。

## 6. 注意事项

1. **1.8 V SIM**：STC8G1K08A 最低 1.9 V。若手机 SIM VCC 是 1.8 V，
   不能直接用手机 VCC 给 U1 供电，需要外部 3.3 V + 电平转换（SIM I/O
   为开漏，可用双向电平转换/模拟开关），并注意 CLK/RST 的 1.8 V 电平。
2. **P5.4 上电拉高**：P5.4 作 I/O 时内部约 4 kΩ 上拉会保持约 6.5 ms。
   它是 CLK 输入，不要把它配置成输出；上电瞬间对手机 CLK 只是轻微上拉。
3. **P3.0/P3.1 上电电平**：STC8G 在 P3.0/P3.1/P3.2 同时为低时可能进入
   USB-ISP 等待。本板 P3.2 接手机 I/O（通常上拉为高），不会同时为低；
   板上没有给 P3.0/P3.1 加外部上拉，若遇到不启动，可各加 10 kΩ 到 VCC。
4. **CLK 只能有一个驱动源**：手机插着时，J2-C 是手机输出；不要再用外部
   信号源同时驱动 C 脚。做台架测试时拔掉手机，用 3.57 MHz 信号源注入。
5. **不要用 J2-V 给其他板子供电**：手机 SIM VCC 电流有限。
6. **一张卡**：用户卡插在 U3 即可；固件不需要第二张卡，也不要再找“原 au 卡”。
7. **DFN8 引脚顺序**：本设计按 SOP8/DFN8 标准顺序
   （1=P5.4, 2=VCC, 3=P5.5, 4=GND, 5=P3.0, 6=P3.1, 7=P3.2, 8=P3.3）。
   打板前请对照 STC8G 数据手册第 81 页的 DFN8 引脚图再确认一次。
8. **4 层板**：Gerber 压缩包是 4 层；不要按 2 层下单。

## 7. 与固件的对应

`stc8g/sks` 的引脚映射与本板一致，**不需要改固件**：

| 固件信号 | 本板 |
| --- | --- |
| `IO_Phone` | P3.2 |
| `RST_Phone` | P3.3（输入） |
| `PHONE_CLK` / T0 | P5.4 |
| `IO_GSM`（卡侧 I/O） | P5.5 → U3 pin6 |
| `RST_GSM` | 空写位；硬件跟随 `RST_Phone` |
| ISP | P3.0/P3.1（J2-D/K） |

SKS 的 au profile 只把 7F20 透传给物理卡，其余 au EF 由固件虚拟。
au 和 NTT+SB 是两个独立镜像；NTT+SB 镜像里四个 GSM profile 的选取
目前固定为 SB1，等 PCSC 配置层接入后由存储的 mode 决定。

## 8. 重新生成与校验

```bash
cd hardware/stc8g-dfn8-test-board
python3 gen/board.py          # 重新生成 Gerber/SVG/CSV/DRC
cd out
for f in schematic pcb_top pcb_bottom pcb_assembly pcb_gnd pcb_vcc; do
    rsvg-convert -f pdf "$f.svg" -o "$f.pdf"
done
```

`gen/board.py` 内置三类检查，任何一项不为 0 都会拒绝生成：

- `clearance`：同层不同网络铜-铜间距 ≥ 0.20 mm；
- `connectivity`：每个网络的焊盘/过孔/走线必须连通（电源网络通过平面）；
- `edge`：铜和过孔距板边 ≥ 0.30 mm。

当前结果见 `out/drc.txt`（0 / 0 / 0）。Gerber 另用 `gerbonara` 解析验证过
层数、孔径和钻孔数量。

## 9. 未验证项

- 本板尚未实际打样/装配；Gerber 只做了软件级解析和间距检查。
- STC8G1K08A-DFN8 的实际引脚顺序、DFN 焊盘尺寸需对照数据手册复核。
- 手机 SIM VCC 的实际电压/电流、1.8 V 机型是否需要电平转换。
- SIM 卡座的具体料号与原板丝印的对应关系（原板使用 HYCW209-SIM06-180B
  与 XKSIM-004 两种封装，需按实物确认焊盘）。
- J1 FPC 座与手机排线的 pin1 方向（本设计沿用原板 placement 和角度）。
