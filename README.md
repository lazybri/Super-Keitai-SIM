# FOMACracker

> 本分支的 `SKS/` 是用户提供的 **SuperKeitaiSim（SKS）** 源码树：Mr.SIM 的直系后代，
> 移除了 iPhone 4 相关内容并加入 au by KDDI 解锁。STC8G 平台的移植在 `main` 分支的
> `stc8g/sks/`。

FOMA / SIM **卡贴**固件的逆向分析与重建（私有仓库）。镜像取自 PC 端固件更新软件的应用段。

## 仓库内容

| 路径 | 说明 |
| --- | --- |
| `2.23_analysis.bin` | 原始固件应用段（5376 字节） |
| `firmware/` | 反编译重建的 C8051F300 Keil 工程 + SDCC 构建 |
| `firmware/src/` | 重建的 C 源码（main / protocol / serial / flashcfg / board / tables） |
| `firmware/inc/` | 厂商头文件 `C8051F300.H` |
| `firmware/keil/` | Keil µVision 工程 `FOMACracker.uvproj`、`STARTUP.A51` |
| `firmware/sdcc/` | SDCC 用寄存器定义 |
| `docs/business-logic.md` | 业务逻辑分析（设备定位、协议、命令流程、配置记录） |
| `docs/reversing/` | 带注释的完整反汇编与逆向分析报告 |
| `tools/mcs51_disasm.py` | 递归 8051 反汇编器（带 SFR/位名标注） |

## 固件概况

`2.23_analysis.bin` 是 **C8051F300 卡贴固件的应用段**（取自 PC 端升级软件），对应 Flash 地址 **0x0200–0x16FF**，不是完整 8 KB 镜像：

- 应用入口表在 0x0200：`LJMP 0x16DE`（启动）、`LJMP 0x1A00`（外部例程）。
- 启动代码 0x16DE：`MOV SP,#0A2h` / `LJMP main`。
- 0x0000–0x01FF（向量表/硬件初始化）与 0x1700–0x1FFF（配置页、0x1A00 例程）不在文件中。
- 设备通过 P0.0/P0.1 的软件 UART 在 SIM 卡和主机之间转发 ISO-7816 APDU，支持配置读写（Flash 0x1800 页）。

业务逻辑见 [docs/business-logic.md](docs/business-logic.md)，详细分析见 [docs/reversing/analysis.md](docs/reversing/analysis.md)，完整反汇编见 [docs/reversing/disassembly.asm](docs/reversing/disassembly.asm)，与原固件的对比见 [docs/reversing/comparison.md](docs/reversing/comparison.md)。

## 构建

### SDCC（可直接完整构建）

```bash
cd firmware
make
```

产物：`firmware/build/firmware.ihx`（约 5.9 KB，小于 8 KB Flash）。

按原始 0x0200 布局构建（应用入口在 0x0200，保留 0x0000 向量区、0x1800 配置页和 0x1A00 区域）：

```bash
cd firmware
make app0200
```

产物：`build/app0200.hex`、`build/app0200_8k.bin`。代码位于 0x0200–0x1738，常量表在 0x1740 与 0x1C00；超出原厂 0x1500 应用窗口，需要整片 Flash 编程。

### Keil C51

打开 `firmware/keil/FOMACracker.uvproj`（器件 C8051F300）。

- 已用 Keil C51 v9.61 验证：编译与链接均为 0 警告 / 0 错误。
- 当前环境安装的是 **Eval 版**，链接器限制 2 KB 代码；完整固件约 5 KB，需要正式授权后才能生成 HEX。
- 本机 Wine 前缀：`~/.local/share/wineprefixes/keil`（`C:\Keil_v5`）。

## 已知限制

- 未包含的 0x0000–0x01FF 初始化代码决定 TMOD/CKCON/SCON0/XBR0/P0MDOUT 等寄存器值；`firmware/src/board.c` 只提供最小可用设置。
- 0x1A00 外部例程缺失，`cmd43` 的 0x33 分支重建为空桩 `ext_entry()`。
- 0x1800 配置页的 49 字节默认值不在镜像中；重建固件运行时读到 0xFF（未配置）。
- 0x0200 版与原固件**不是逐字节一致**：数据表 14/14 一致，但代码为 SDCC 重建（相似度 7.2%），详见对比文档。
- 重建代码未经硬件运行验证。
