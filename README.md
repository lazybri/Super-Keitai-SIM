# FOMACracker

C8051F300 **SIM 卡贴**固件（Mr.SIM 系列，取自 PC 端固件更新软件）的逆向分析，
以及 **STC8G1K08A** 平台的完整移植工程。

项目背景、分支结构、关键结论与工具链状态见 [CONTEXT.md](CONTEXT.md)。

## 仓库布局

| 位置 | 内容 |
| --- | --- |
| `stc8g/`（`main` 分支） | STC8G1K08A 适配工程：Keil C51、SDCC、C++17 参考实现与测试 |
| `C8051` 分支 | 原始 C8051F300 固件、反汇编、Keil 工程、业务逻辑与对比文档 |

## STC8G1K08A 工程（`stc8g/`）

- 引脚：P3.2 卡 I/O、P3.3 主机线、P5.4 卡复位、P5.5 LED、P3.0/P3.1 UART1。
- 配置记录：Flash/EEPROM **0x1E00**（最后 512 字节扇区）。
- 构建：
  ```bash
  cd stc8g && make                 # SDCC，产出 build/stc8g.ihx
  # 或打开 stc8g/keil/STC8G1K08A.uvproj
  ```
- C++17 参考实现与测试：
  ```bash
  cd stc8g/cpp
  cmake -S . -B build && cmake --build build && ./build/firmware_tests
  ```
- 详细说明：[stc8g/README.md](stc8g/README.md)、[stc8g/docs/porting.md](stc8g/docs/porting.md)。

## 原始 C8051F300 分析

切换到 `C8051` 分支查看：

```bash
git checkout C8051
```

内容：`2.23_analysis.bin`、递归反汇编、Keil/SDCC 工程、0x0200 布局对比、
业务逻辑文档（EF 对照、命令流程、配置记录）。

## 说明

- 原固件只覆盖应用段 0x0200–0x16FF；bootloader、0x1800 配置默认值与
  0x1A00 例程不在镜像中。
- STC-ISP 6.97C 已安装在 Wine 前缀，启动器：
  `~/tools/stc-isp/stc-isp.sh`；STC8G 头文件已放入
  `C:\Keil_v5\C51\INC\STC\STC8G.H`。
- 两个项目均未在真实硬件上运行验证。
