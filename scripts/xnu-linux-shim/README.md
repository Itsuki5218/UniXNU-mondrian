# XNU-on-Linux 构建垫片

这份目录是"在 Linux 上编 XNU"需要的最小补丁集，配合
[BUILD-LINUX-2026-12-03.md](../../docs/engineering/BUILD-LINUX-2026-12-03.md) 使用。

| 路径 | 作用 |
| --- | --- |
| `pong_shim.h` | 所有 host 工具的预包含头（`getprogname`、`vm_offset_t`、mach 基础类型） |
| `copyfile.h` / `copyfile.c` | BSD `copyfile` / `fcopyfile` / `setmode` / `getmode` 的 Linux 实现 |
| `libc.h` | BSD `libc.h`（转发到 `err.h` 与 glibc） |
| `NXByteOrder.h` | 独立的 `enum NXByteOrder`（避免 arch.h / swap.h 重复定义） |
| `mach/*.h` | `mach_types` / `machine` / `mach_init` / `boolean` / `vm_prot` 最小定义 |
| `mach/machine/thread_status.h` | 空壳（只需存在） |
| `mach-o/swap.h` | `swap_*` 声明（自包含，不拉 Apple 的 `sys/`） |
| `mach-o/arch.h` | `NXArchInfo` 与 `CPU_ARCH_ABI64` |
| `mach-o/swap_impl.c` | `swap_*` 实现 + `NXGetLocalArchInfo`（链 `-luuid -lstdc++`） |
| `architecture/byte_order.h` | `NXSwapBigIntToHost` 系列 |
| `libkern/OSByteOrder.h` | `OSSwap*` 基于 `__builtin_bswap*` |
| `bin/pong-install` | 替代 `SETUP/installfile`（后者在我们的 shim 下会 `free(): invalid pointer`） |
| `bin/pong-mig` | 替代 Apple 的 `mig` wrapper：`clang -E -P file.defs \| migcom` |
| `bin/xcrun-linux` | `xcrun` 桩：`-sdk macosx` → `/`，`-sdk iphoneos` → 真 SDK 路径 |

## 已知不可用的东西

- `SETUP/installfile` 能编过但**运行时崩溃**，一律用 `bin/pong-install` 替代。
- `iig`（DriverKit 头生成）尚未打通，卡在头搜索顺序，见 BUILD-LINUX 文档第 2.6 节。
