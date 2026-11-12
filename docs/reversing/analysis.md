# FOMACracker 固件逆向分析

## 0. 镜像来源

该镜像从 **PC 端固件更新软件**中拆出，是 **SIM 卡贴（卡贴单片机）** 的应用段更新包。
因此文件只包含 0x0200–0x16FF 的应用段；设备上的 bootloader/初始化（0x0000–0x01FF）、
配置页（0x1800）与 0x1A00 例程不在这个更新包中。PC 工具很可能按 0x1500 字节的
应用窗口下发本段。

## 1. 结论概览

`2.23_analysis.bin` 是 C8051F300（8051 内核，8 KB Flash）固件的**应用段**，不是完整 8 KB 镜像：

| 项目 | 值 |
| --- | --- |
| 文件大小 | 5376 字节（0x1500） |
| 对应 Flash 地址 | 0x0200 – 0x16FF |
| 应用启动代码 | 逻辑 0x16DE：`MOV SP,#0A2h` / `LJMP main` |
| 入口表（0x0200） | `LJMP 0x16DE`（复位入口）、`LJMP 0x1A00`（外部例程） |
| 代码结束 | 0x16E4，之后到 0x16FF 为 0xFF 填充 |
| 主要字符串 | `Welcome To Mr.SIM World`（0x0E90） |

镜像未包含的区域：

- **0x0000–0x01FF**：C8051F300 复位/中断向量表和硬件初始化代码（TMOD、CKCON、SCON0、XBR0、P0MDOUT 等在本段中完全没有写入，说明由这一段完成）。
- **0x1700–0x1FFF**：Flash 顶部。0x1800 起是 49 字节配置记录（本段通过 `MOVC` 读取），0x1A00 处有被 0x0203 入口调用的外部例程。

### 基址（0x0200）是如何确定的

1. 文件偏移 0x14DE 处是典型的 C51 启动代码：`75 81 A2`（`MOV SP,#0A2h`）+ `02 07 AA`（`LJMP 0x07AA`）。
2. 如果按文件偏移 0 映射逻辑地址，文件开头的复位向量 `02 16 DE` 指向 0x16DE，恰好等于 `0x14DE + 0x200`。
3. 大量 `LCALL` 目标（0x14ED、0x1657、0x16B9、0x16D6…）只有在“逻辑地址 = 文件偏移 + 0x200”时才落在有效函数上；按原偏移则落在 0xFF 填充区。
4. 因此：**逻辑地址 = 文件偏移 + 0x200**。

## 2. 存储与 RAM 布局

### Flash

| 地址 | 内容 |
| --- | --- |
| 0x0000–0x01FF | 未包含：向量表 / 初始化（可能还含 bootloader 逻辑） |
| 0x0200 | 应用入口表：`LJMP 0x16DE`、`LJMP 0x1A00` |
| 0x0206–0x16E4 | 应用代码 |
| 0x0DAD–0x0ED3 | 常量表（APDU 序列、字符串、EF 记录模板） |
| 0x1700–0x17FF | 未包含（推定未用或保留） |
| 0x1800–0x1830 | 49 字节配置记录（`cfg[]`，本段用 `MOVC` 读取） |
| 0x1A00 | 未包含：外部例程（由入口表第二条调用） |

### Direct/IDATA RAM（本段实际使用）

| 地址 | 用途 |
| --- | --- |
| 0x08/0x09 | Timer0 重装值（初值 0xFE/0x8C） |
| 0x0A | 常量 0xA3，未再使用 |
| 0x0B | 待发送状态码 |
| 0x0C/0x0D | 恒为 0x18/0x00 —— 配置记录代码指针（0x1800） |
| 0x0E | 位掩码计数 |
| 0x0F | 配置记录类型（`cfg[0x19]`） |
| 0x10/0x11 | 当前选择的 EF 标识（如 0x6F38、0x6F7E、0x6F53） |
| 0x12 | GET RESPONSE 重试计数 |
| 0x13 | UART 镜像日志的 XOR 计数初值 |
| 0x14 | 主循环索引 |
| 0x15–0x1A | 局部变量/参数 |
| 0x1B | 临时字节 |
| 0x20–0x22 | 位标志（见下） |
| 0x23–0x53 | 49 字节配置记录 `cfg[]` |
| 0x63–0x92 | 命令/帧缓冲 `ram63[]`：前 5 字节为 `cmd[]`（0x63–0x67），其后 `rx[]`（0x68 起） |

### 位标志（0x20.x / 0x21.x / 0x22.x）

代码中的标志没有符号名，下表是按用法推断的命名（源码中同名）：

| 位地址 | 名称 | 观察到的用途 |
| --- | --- | --- |
| 0x21.7 | `f21_7` | 配置字节 0x1815 非 0 时把接收字节镜像到硬件 UART |
| 0x20.7 | `f20_7` | 使用硬件 UART 发送（由接收帧的 bit5 置位） |
| 0x20.2 | `f20_2` | 配置已加载（由帧 bit6 置位） |
| 0x21.2 | `f21_2` | 接收帧 bit4 |
| 0x21.6 | `f21_6` | 接收帧 bit7 |
| 0x21.1 | `f21_1` | 接收帧带校验字节 |
| 0x20.5 | `f20_5` | 选中 EF 6F53 |
| 0x20.6 | `f20_6` | 选中 EF 6F38 |
| 0x21.3 | `f21_3` | 选中 EF 6F7E |
| 0x21.4 | `f21_4` | 配置记录有效 |
| 0x21.5 | `f21_5` | 更新会话 |
| 0x20.4 | `f20_4` | 主循环挂起 |
| 0x22.3 | `f22_3` | 数据/校验不匹配 |
| 0x22.2 | `f22_2` | 立即返回 90 00 |
| 0x22.4 | `f22_4` | 延迟 90 00 响应 |
| 0x22.0 | `f22_0` | 配置区数据非 0xFF |
| 0x22.5 | `f22_5` | 软件 UART 的奇偶校验位 |
| 0x21.0 | `f21_0` | 自定义命令模式 |
| 0x20.0/0x20.1/0x20.3 | — | 临时/分支标志 |

## 3. 函数表

| 地址 | 名称（重建） | 说明 |
| --- | --- | --- |
| 0x0206 | `read_binary` | INS 0xB0 READ BINARY；按配置/选中 EF 返回不同 APDU 序列 |
| 0x0589 | `update_config` | 接收数据、按 `cfg[0x0F]` 类型更新配置并写 Flash |
| 0x07AA | `main` 初始化 | 端口初值、标志清零、读 0x1815、调用 `frame_receive` |
| 0x07ED | 主循环 | 收 3 字节头，再收 2 字节，分派 |
| 0x0800–0x08C3 | 主循环续 | 0xFF 命令、状态初始化、`switch(cmd[1])` |
| 0x08C6 | 分派表（数据） | C51 `?C?CCASE` 表：case 值 → 处理入口 |
| 0x090F–0x0951 | 分派桩 | `LCALL handler; LJMP 0x07ED` |
| 0x095A | `update_binary` | INS 0xD6 UPDATE BINARY；写配置页 |
| 0x0B06 | `frame_receive` | 收 0x3B 同步帧（含长度/标志/校验），转发给主机 |
| 0x0C7D | `select_ef` | INS 0xA4 SELECT；识别 6F38/6F7E/6F53 |
| 0x0ED4 | `get_response` | INS 0xC0 GET RESPONSE |
| 0x0FE7 | `cmd43` | CLA 0x43 的第二套命令（switch 表在 0x0FFA） |
| 0x108F | `card_cmd_probe` | 向卡发 5 字节命令并读回状态 |
| 0x111E | `ef_template` | 从 0x0E28 的 9 条 10 字节记录中选择模板 |
| 0x11A5 | `ef_read` | EF 读命令，视配置走透传或本地响应 |
| 0x1229 | `ef_read2` | EF 读命令；可返回欢迎串 + APDU |
| 0x12A8 | `flash_write_cfg` | 擦除 0x1800 页并写入 49 字节配置 |
| 0x1326 | `serial_rx` | 软件 UART 接收（可同时驱动输出位） |
| 0x13A2 | `card_transfer` | 卡命令透传/转换 |
| 0x141E | `read_record` | INS 0xB2 READ RECORD（EF 6F40） |
| 0x1489 | `send_record` | 配置记录块读/写（`cmd[2]`=1 发、2 收） |
| 0x14ED | `serial_tx` | 软件 UART 发送，9 位（含奇偶校验）；可切硬件 UART |
| 0x154F | C51 库 | 通过通用指针读一个字节（idata/xdata/code 分派） |
| 0x1568 | C51 库 `?C?CCASE` | switch 分派 |
| 0x158E | `status_check` | INS 0xF2 特殊状态处理 |
| 0x15C6 | `ef_byte` | 配置区单字节读/写 |
| 0x15FC | `send_response` | 发送状态字节/参数（0x90/0x91 特判） |
| 0x1632 | `verify_cmd` | INS 0x20 VERIFY |
| 0x1657 | `delay_cycles` | 以 g08/g09 重装 Timer0，循环 n 次 |
| 0x167B | `load_cfg` | 从 0x1800 复制 49 字节到 `cfg[]` |
| 0x169B | `fatal` | 硬件 UART 发 AA 55 xx 55 AA 后死循环 |
| 0x16B9 | `send_pair` | 连发两字节（线上顺序：第二参数先发） |
| 0x16C8 | `delay_t0` | Timer0 单次延时 |
| 0x16D6 | `hw_tx` | 硬件 UART 阻塞发送 |
| 0x16DE | C51 启动 | `MOV SP,#0A2h; LJMP main` |

## 4. 命令分派

主循环接收 `cmd[0..4]`（0x63–0x67）后按 `cmd[1]` 分派：

| INS | 处理函数 |
| --- | --- |
| 0x04, 0x24, 0x26, 0x28, 0x2C, 0x32, 0x44, 0x88, 0xA2, 0xDC | `card_transfer` (0x13A2) |
| 0x10, 0x14, 0xC2 | `ef_read` (0x11A5) |
| 0x12 | `ef_read2` (0x1229) |
| 0x20 | `verify_cmd` (0x1632) |
| 0x70, 0x84 | `card_cmd_probe` (0x108F) |
| 0xA4 | `select_ef` (0x0C7D) |
| 0xB0 | `read_binary` (0x0206) |
| 0xB2 | `read_record` (0x141E) |
| 0xC0 | `get_response` (0x0ED4) |
| 0xD6 | `update_binary` (0x095A) |
| 0xF2 | `status_check` (0x158E) |
| 其它 | `fatal(0xF1)` |

当 `cmd[0] == 0x43` 时改走第二套命令（`cmd43`，表在 0x0FFA）：

| `cmd[1]` | 动作 |
| --- | --- |
| 0x11 | 写配置页，返回 90 00 |
| 0x22 | 返回 90 00 |
| 0x33 | 调用外部 0x1A00（镜像中不存在，重建为 `ext_entry()` 空桩） |
| 0x51 | `ef_template` |
| 0x52/0x53/0x56/0x57/0x59/0x5A/0x5B | `ef_byte(2/0x14/0x1F/1/0x15/0x1A/0x1B)` |
| 0x54/0x55/0x58 | `send_record(3,8) / (0x1D,2) / (0x16,3)` |

## 5. 常量表

| 地址 | 长度 | 内容/用途 |
| --- | --- | --- |
| 0x0DAD | 13 | `B0 02 90 00`、`B0 FF 90 00`、`B0 98 18 01 00`（其中 0x0DB1 处复用 4 字节） |
| 0x0DB5 | 13 | READ BINARY 回包序列 |
| 0x0DC2 | 14 | READ RECORD 回包序列 |
| 0x0DD0 | 18 | GET RESPONSE 序列（`C0 00 00 00 0D`…） |
| 0x0DE2 | 16 | READ BINARY（CLA=A0）回包 |
| 0x0DF2 | 6 | `B0 08 0E 1C 2C 21` |
| 0x0DF8 | 7 | `B0 00 00 01 02 90 00` |
| 0x0DFF | 18 | GET RESPONSE 序列（`C0 … 6F 7E…`） |
| 0x0E11 | 18 | GET RESPONSE 序列（`C0 … 6F 53…`） |
| 0x0E23 | 17 | `A0 B0 00 00 04 00 00 01 00 9F FF 00 01 00 01 02 00` |
| 0x0E28 | 90 | 9 条 10 字节记录（`ef_template` 使用，首字节为索引） |
| 0x0E82 | 40 | `12 D0 23 81…` + `Welcome To Mr.SIM World` |
| 0x0EAA | 28 | `12 D0 17 81…` 回包 |
| 0x0EC6 | 14 | `12 D0 09 81…` 回包 |

这些序列都包含 ISO-7816 的 CLA/INS 与状态字 `90 00`，可以确认设备在 SIM 卡与主机之间做 APDU 转发/应答。

结合卡贴业务，FID 分支与标准 SIM 文件对应：2FE2=ICCID、6F07=IMSI、6F31=HPPLMN、
6F38=SST、6F40=MSISDN、6F48=CBMID、6F7B=FPLMN、6F7E=LOCI（7+4=11 字节）、
6FAD=EF_AD（4 字节）。详见 `docs/business-logic.md` 的 5.1 节。

## 6. 硬件接口（从代码推断）

- **P0.1**：面向主机/手机的软件 UART（`serial_tx(2, …)`、`serial_rx(…, 2)`），LSB 先发，带第 9 位奇偶校验。
- **P0.0**：面向 SIM 卡的软件 UART（掩码 1）。
- **P0.2**：卡复位控制（`main` 清零，`frame_receive` 置位）。
- **Timer0**：16 位模式，重装值由 `g08/g09` 给出（初值 0xFE8C），用于软件 UART 位定时；`delay_cycles` 也用它。
- **硬件 UART**：仅用于日志镜像（`f21_7`）和 `fatal`；发送前需由未包含的初始化代码配置 SCON0/XBR0/P0MDOUT。

## 7. 重建工程的边界

镜像来自 PC 升级工具的应用段，bootloader、配置页默认值和 0x1A00 例程可能由同一
升级包的其它段维护；如果能在 PC 软件目录中找到这些段，可直接补齐。

重建的 C 代码（`firmware/src/`）忠实还原了 0x0200–0x16E4 的逻辑，但有三个无法从本文件恢复的部分：

1. **硬件初始化**（0x0000–0x01FF）：`board.c` 只给出最小可用设置（Timer0 16 位、UART 模式 0）；原值需要完整镜像或设备实测。
2. **0x1A00 外部例程**：`cmd43` 的 0x33 分支调用它，重建为 `ext_entry()` 空函数。
3. **0x1800 的 49 字节配置默认值**：`load_cfg()` 通过 `cfg_byte()` 读取代码空间 0x1800；重建工程不包含该页，运行时读到 0xFF（等于未配置）。如果设备上的配置页仍然有效，直接烧录应用不会破坏它。

另外，原工程的 C51 启动代码把栈设到 0xA2；重建工程保持相同设置（`keil/STARTUP.A51`）。

## 8. 构建

### Keil C51（原始工具链）

工程：`firmware/keil/FOMACracker.uvproj`（器件 C8051F300，Keil C51，小模式）。

- 已验证：所有源文件编译 0 警告 0 错误；BL51 链接 0 警告 0 错误。
- **注意**：本机安装的是 Keil C51 **Eval** 版，链接器限制 2 KB 代码；完整镜像约 4.9–5.2 KB，需要用正式授权激活后才能在 µVision 中生成 HEX。

### SDCC（开源替代，可直接完整构建）

```bash
cd firmware
make            # 生成 build/firmware.ihx（约 5.9 KB，8 KB Flash 内）
```

SDCC 头文件在 `firmware/sdcc/C8051F300_sdcc.h`；Keil 头文件在 `firmware/inc/C8051F300.H`。

## 9. 复现分析

```bash
python3 tools/mcs51_disasm.py 2.23_analysis.bin > listing.asm
```

脚本会把文件按 0x0200 基址重定位到 8 KB 空间，做递归反汇编，自动跟随 LCALL/LJMP/条件跳转与 case 表处理入口，并用厂商头文件中的 SFR/位名标注。
