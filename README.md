# Super Keitai SIM

> 原仓库名 FOMACracker。

C8051F300 **Mr.SIM / SIM 卡贴**固件的逆向分析，以及其直系后代
**SKS（SuperKeitaiSim）** 在 **STC8G1K08A** 平台上的重写工程。

项目背景、分支结构、关键结论与工具链状态见 [CONTEXT.md](CONTEXT.md)。

## 仓库布局

| 位置 | 内容 |
| --- | --- |
| `stc8g/`（`main` 分支） | SKS 源码的 STC8G1K08A 移植，含 au / SoftBank / NTT 五个 profile |
| `timing-tests/` | C8051F300 / STC8G1K08A 时序 A/B 测试固件、HEX 与[采购清单](timing-tests/BOM.md) |
| `hardware/` | STC8G1K08A-DFN8 测试板（4 层）、C8051 单槽测试板、STC8G 生产 FPC、SIM-105 下载板、2FF mini-SIM 转接卡；含原生 EasyEDA Pro 工程、KiCad 源文件与 Gerber |
| `C8051` 分支 | 原始 C8051F300 2.23 镜像、反汇编、Keil 工程、业务逻辑与对比文档 |

## STC8G1K08A 工程（SKS）

SKS 是 Mr.SIM 的直系后代：移除 iPhone 4 相关内容，加入 au by KDDI 解锁，
并扩展出 SoftBank / NTT 多套 profile。

- 源码：`stc8g/sks/`（保留 SKS 的 common + profiles 结构，新增 `firmware_targets/`）
- 引脚：P3.2 手机 I/O、P3.3 手机复位、P5.5 卡 I/O、P5.4 手机 SIM 时钟
  （T0 外部计数）；卡复位与手机复位并联；P3.0/P3.1 留给 STC Monitor/ISP。
- ETU：Timer0 外部计数测手机时钟，Timer0 做 16 位自动重装 ETU 定时，
  Timer1 做延时；无手机时钟时回退 2500 ticks。
- 构建（SDCC，全部 profile）：

  ```bash
  cd stc8g/sks
  make
  ```

- Keil：`stc8g/keil/SKS_<profile>.uvproj`（器件用 8052 + STC8G 参数）。
- 详细说明：[stc8g/README.md](stc8g/README.md)、[stc8g/docs/porting.md](stc8g/docs/porting.md)、[时序测试](stc8g/docs/timing-test.md)。
- `stc8g/cpp/` 是旧版 Mr.SIM 重建的主机 C++ 参考实现，尚未同步 SKS；
  Keil C51 不支持 C++。

实测大小：AU 6095 字节（SDCC）/ 5838 字节（C51），SoftBank/NTT 约 7021 字节
（SDCC）/ 6720 字节（C51），均在 8 KB Flash 内。

## 原始 C8051F300 分析

切换到 `C8051` 分支查看：

```bash
git checkout C8051
```

内容：`2.23_analysis.bin`、递归反汇编、Keil/SDCC 工程、0x0200 布局对比、
业务逻辑文档（EF 对照、命令流程、配置记录）。

## 说明

- 2.23 镜像是较早日期的 Mr.SIM 应用段（0x0200–0x16FF）；SKS 是后续源码线，
  两者不是逐字节同一版本。
- 原 C8051 镜像缺 bootloader、0x1800 配置默认值与 0x1A00 例程。
- STC-ISP 6.97C 已装在 Wine 前缀，启动器：`~/tools/stc-isp/stc-isp.sh`。
- 两个项目均未在真实硬件上运行验证。
