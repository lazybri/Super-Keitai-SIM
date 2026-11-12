# STC8G1K08A 移植说明

## 1. 移植策略

业务逻辑（`protocol.c`、`tables.c`、`globals.c`、`main.c`）尽量保持与
C8051F300 版一致，只替换三类硬件相关代码：

| 模块 | C8051F300 | STC8G1K08A |
| --- | --- | --- |
| 引脚 | P0.0/P0.1/P0.2 | P3.2/P3.3/P5.4 |
| 定时/串口 | TH0/TL0、SBUF0/SCON0 | TH0/TL0、SBUF/SCON（UART1） |
| 配置存储 | PSCTL/FLKEY 自写 Flash | IAP 寄存器 + EEPROM 扇区 |

`serial.c` 通过 `hal_line_write/hal_line_read` 访问两个软件 UART 引脚；
`flashcfg.c` 用 IAP 读/写 0x1E00 扇区；`board.c` 负责时钟、端口模式、
定时器和 UART 初始化。

## 2. 引脚选择

STC8G1K08A-8PIN 只有 6 个 GPIO：P3.0–P3.3、P5.4、P5.5。

- **P3.0/P3.1**：保留给 UART1 和 STC-ISP 下载（下载时需要 P3.0/P3.1）。
- **P3.2/P3.3**：软件 UART 的卡侧/主机侧。
- **P5.4**：卡复位输出。P5.4 在 STC-ISP 中可配置为 nRST；本工程把它当普通 I/O，
  下载时不要勾选“P5.4 作为复位脚”。
- **P5.5**：状态 LED，低电平点亮。
- 上电时 P3.0/P3.1/P3.2 同时为低会触发 USB-ISP 检测，正常运行时
  `board_init` 会把 P3.2 配成准双向、P5.4 拉低，避免误入下载模式。

## 3. 时钟与定时

### Timer0（软件 UART 位定时）

STC8G 的 Timer0 模式 0 是 **16 位自动重装**：

```c
TMOD = 0x20;        /* T1 模式 2，T0 模式 0 */
AUXR &= ~0xC0;      /* 两个定时器都用 12T */
TR0 = 0; TF0 = 0;
```

`delay_t0(reload)` 写入 TH0/TL0（重装值），启动后等待 TF0，再停止。
原固件的重装值直接沿用：

| 用途 | 重装值 |
| --- | --- |
| 起始位/停止位 | 0xFE8F |
| 数据位 | 0xFE91 / 0xFE92 |
| `delay_cycles` 周期 | 0xFE8C |

24 MHz、12T 下，一个计数 0.5 µs；0xFE8F → 369 计数 ≈ 184.5 µs，
约 5.4 kbaud。若 IRC 改为其他频率，位时间按比例变化；需要固定波特率时，
可按 `bit_time = (65536 - reload) * 12 / Fosc` 反算重装值。

### Timer1（UART1 波特率）

```c
SCON = 0x40;        /* 模式 1，只发送 */
TH1 = TL1 = 0xF9;   /* 24 MHz / (12 * 32 * 7) ≈ 8.9 kbaud */
TR1 = 1;
```

`hw_tx` 用于日志镜像和 `fatal` 输出；主机侧主通道仍是软件 UART。

## 4. IAP / 配置记录

STC8G 的 IAP 寄存器：

| 寄存器 | 地址 | 用途 |
| --- | --- | --- |
| `IAP_DATA` | 0xC2 | 数据 |
| `IAP_ADDRH/L` | 0xC3/0xC4 | 地址 |
| `IAP_CMD` | 0xC5 | 1 读、2 写、3 擦除扇区 |
| `IAP_TRIG` | 0xC6 | 写 0x5A、0xA5 触发 |
| `IAP_CONTR` | 0xC7 | bit7 使能 |
| `IAP_TPS` | 0xF5 | 等待周期 = Fosc(MHz) |

访问前需要 `P_SW2 |= 0x80`（EAXFR）。擦除粒度 **512 字节**。

- 配置区：**0x1E00–0x1FFF**（8 KB Flash 的最后一个扇区）。
- 代码：当前约 0x0000–0x1ABC，未越过 0x1E00。
- STC-ISP 下载时把 EEPROM 大小设为 512 字节或 1 KB；若设为 0，
  0x1E00 仍是普通 Flash，IAP 仍可写，但不会作为 EEPROM 保留。
- `cfg_byte()` 用 IAP 读；`load_cfg()` 缓存到 `cfg[]`；
  `flash_write_cfg()` 先擦除扇区再逐字节写。

## 5. 内存布局

- `DATA`：标量、49 字节 `cfg[]`、位标志。
- `IDATA` 0x80–0xFF：栈（`SP=0xFF`）。
- `XDATA`（1 KB）：`ram63[0x30]`，即命令/帧缓冲区；宏 `cmd`/`rx` 映射到它。
- 代码表 `tables.c` 保持 `code` 空间，位置由链接器决定。

## 6. C++ 参考实现

`cpp/` 用 C++17 重写了同一套业务逻辑，接口是**字节级 HAL**：

- `sendHost/sendCard/recvHost/recvCard`：替代软件 UART 的位操作；
- `cfgRead/cfgWrite`：替代 IAP；
- `delayCycles`：忽略真实时序，仅保留调用顺序；
- `frameReceive()`：卡→主机帧解析；
- `step()`：一次主机命令的主循环迭代。

测试覆盖：ICCID、EF_AD、MSISDN、SST+GET RESPONSE、LOCI 7+4 字节流程、
CLA 0x43 配置字节读写、0x3B 帧转发、未知 INS 的 fatal。

C++ 工程只用于主机仿真/回归；Keil C51 不支持 C++，8051 目标请用 C 工程。

## 7. 未验证项

1. 真实 STC8G1K08A 板上的软件 UART 位定时与上位机/手机速率匹配。
2. STC-ISP 的 IRC 实际频率与 EEPROM 分区设置。
3. P5.4 复位脚配置（必须保持普通 I/O）。
4. 原 0x1A00 外部例程缺失；`cmd43` 的 0x33 分支为空桩。
5. 配置记录 49 字节的业务默认值未知，当前为 0xFF。
