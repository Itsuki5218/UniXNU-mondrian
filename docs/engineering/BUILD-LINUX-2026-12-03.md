# 在 Linux 上编译 XNU 的完整障碍清单（2026-12-03）

> 这份文档记录在 **WSL/Ubuntu 24.04** 上从零编译 UniXNU PONG 内核时，
> 依次踩到的 50 个障碍、每个的根因和修法，以及最终卡住的位置。
> 目的是让下一个人（或在 Mac 上继续的人）不必重走一遍。
>
> 结论先行：**Linux 上编 XNU 是可行的**，工具链、SDK、host 工具、MIG 全部打通；
> 卡在 `iig`（DriverKit 头生成）的头文件搜索顺序，之后还有 1,594 个 `.c` 未编。
> 同样的工作在有完整 Xcode 的 Mac 上是 30–60 分钟的事。

## 0. 最终状态

| 阶段 | 状态 | 证据 |
| --- | --- | --- |
| 官方预编译工具链 | ✅ | `clang 24.0.0git` / `ld`(ld64) / `mig` / `iig` / `lzfse` |
| iOS SDK | ✅ | `iPhoneOS17.0.3.sdk`，69 个符号链接已重建 |
| xcrun 桩 | ✅ | `macosx→/`、`iphoneos→真 SDK` |
| PLATFORM | ✅ | 显式传 `PLATFORM=iPhoneOS` |
| host 工具（6 个） | ✅ | `config`/`kextsymboltool`/`setsegname`/`installfile`(替代)/`replacecontents`/`decomment` |
| availability.pl | ✅ | `XNU_AVAILABILITY_PL` |
| MIG | ✅ | `clang -E -P file.defs \| migcom`（`mach_port.h` 1978 行验证） |
| EXPORT_HDRS | 971 个 | 生成成功 |
| **iig（DriverKit）** | ❌ | `__darwin_dev_t` 未定义（头搜索顺序） |
| 1,594 个 `.c` | 未开始 | — |

## 1. 工具链

不要自己编工具链。用官方 prebuilt：

```text
https://github.com/Emilelu/UniXNU-mondrian/releases/download/toolchain-linux-20261119/unixnu-linux-20261119.tar.gz
```

解压到 `/opt`，得到 `/opt/unixnu-linux`：
- `CommandLineTools/usr/bin/clang`（clang 24，支持 `-mkernel` 与 `arm64e`）
- `CommandLineTools/usr/bin/ld`（就是 ld64，**没有** `ld64` 这个名字的文件）
- `CommandLineTools/usr/libexec/migcom`
- `XcodeDefault.xctoolchain/usr/bin/iig`
- `bin/lzfse`

## 2. 障碍清单

### 2.1 工具链与 SDK

| # | 症状 | 根因 | 修法 |
| --- | --- | --- | --- |
| 1 | `CommandLineTools/usr/bin/ld64` 不存在 | 工具链里叫 `ld` | 用 `ld` |
| 2 | `make: No rule to make target 'kernel'` | XNU 的默认目标就是 kernel | 不传目标名 |
| 3 | `Unsupported PLATFORM //Platform` | `PLATFORM` 由 `xcrun -show-sdk-platform-path` 推导，Linux 无 xcrun | 显式传 `PLATFORM=iPhoneOS` |
| 4 | `SDKSettings.json could not be parsed` | 精简 MacOSX.sdk 缺该文件 | 自己造一个（`Version` 字段即可） |
| 5 | `using sysroot for 'MacOSX' but targeting 'arm64-apple-ios'` | clang 强制检查 | 换真 iOS SDK |
| 6 | `'CoreFoundation/CoreFoundation.h' file not found` | 精简 SDK 无框架头 | 下载 `iPhoneOS17.0.3.sdk` |

### 2.2 SDK 的符号链接

zip 解压会**丢符号链接**：`pthread.h` 变成一个内容为 `pthread/pthread.h` 的 17 字节文本文件。

| # | 症状 | 修法 |
| --- | --- | --- |
| 7 | `pthread.h:1:1: error: unknown type name 'pthread'` | 扫描所有 <120 字节、内容像相对路径的文件，重建为符号链接（69 个） |

### 2.3 host 工具（跑在 Linux 上，但按 macOS 头编译）

| # | 症状 | 根因 | 修法 |
| --- | --- | --- | --- |
| 8 | `stdio.h file not found`（SETUP 工具） | 继承了 iOS SDK 的 `-isysroot` | 设 `HOST_SDKROOT=/` |
| 9 | `using sysroot for MacOSX` | clang 24 默认 target 是 `arm64e-apple-macos26` | host 工具用 `/usr/bin/clang-18` |
| 10 | `copyfile.h not found` | BSD 头 | 写 header-only shim |
| 11 | `fcopyfile` / `setmode` / `getmode` 未声明 | BSD libc | 同上，`static inline` 实现 |
| 12 | `getprogname` 未声明 | BSD | `#define getprogname() program_invocation_short_name` |
| 13 | `libc.h not found` | BSD | 写 shim（含 `err.h` 转发与 `program_invocation_short_name`） |
| 14 | `mach/mach_init.h` / `mach_types.h` / `boolean.h` / `vm_prot.h` | mach 基础类型 | 手写最小定义 |
| 15 | `mach-o/swap.h` → `architecture/byte_order.h` → `libkern/OSByteOrder.h` | 字节序链 | 用 `__builtin_bswap32` 写自包含版本 |
| 16 | `mach-o/arch.h` 缺 `NXArchInfo`、`NXByteOrder` 重复定义 | 结构体 | 写完整定义 + 独立的 `NXByteOrder.h` |
| 17 | `mach/machine/thread_status.h` | 空壳即可 | 手写 |
| 18 | `swap_*` 链接未定义 | 只有声明 | 写 `swap_impl.c`（big→host 转换）+ `NXGetLocalArchInfo` |
| 19 | `__cxa_demangle` 未定义 | kextsymboltool 用 C++ 反混淆 | 链接 `-lstdc++` |
| 20 | `uuid_generate` 未定义 | — | 链接 `-luuid` |
| 21 | `installfile` 运行时 `free(): invalid pointer`（**能编不能用**） | shim 语义与 Apple 版不一致 | **用系统 `/usr/bin/install` + wrapper 吃掉 `-S`** |
| 22 | `parser.h not found`（config） | bison 产物 | `bison -d -o parser.c parser.y` + `flex -o lexer.yy.c lexer.l` |

### 2.4 MIG

| # | 症状 | 根因 | 修法 |
| --- | --- | --- | --- |
| 23 | `DAPPLE: No such file or directory` | `MIG` 变量为空，`-DAPPLE` 被当命令 | 显式传 `MIG=<path>` |
| 24 | `cc: error: unrecognized command-line option '-arch'` | Apple wrapper 用 `cc -arch` | 自写 wrapper，跳过 `-arch` |
| 25 | `migcom: bad argument: 'x.defs'` | migcom 不接文件参数 | **管道**：`clang -E -P file.defs \| migcom flags` |
| 26 | `no SubSystem declaration` | 用自造的极简 `.defs` 测试 | 用真实 `osfmk/mach/clock.defs` 验证 |
| 27 | `-I` 后的路径掉进 migcom 参数 | wrapper 参数切分 bug | 两参数形式 `-I path` 也要处理 |

### 2.5 路径与生成

| # | 症状 | 修法 |
| --- | --- | --- |
| 28 | `Unable to locate iphoneos//usr/local/libexec/availability.pl` | 设 `XNU_AVAILABILITY_PL=/iphoneos/usr/local/libexec/availability.pl`（脚本第 37 行本来就留了这个入口） |
| 29 | `_symbol_aliasing.h` 生成失败 | 同上（它把 `SDKROOT` 字符串当路径拼） |

### 2.6 iig（**当前卡点**）

| # | 症状 | 状态 |
| --- | --- | --- |
| 30 | `IIG` 变量未定义 → `--def` 被当命令（`def: command not found`） | 显式传 `IIG=<path>` |
| 31 | `clang_createTranslationUnitFromSourceFile error` | 需要 `-- <clang args>` |
| 32 | `-target is only permitted with an unknown arch` | iig 的 libclang 不接受 `-target` |
| 33 | `DriverKit/IOMemoryDescriptor.iig not found` | 需 `-I<iokit>` |
| 34 | `bits/libc-header-start.h not found` | 需 `-isysroot <iOS SDK>` |
| 35 | `DriverKit/OSMetaClass.h not found` | 头在 `libkern/libkern/c++/`，建桥接目录 |
| 36 | `expected ';' at end of declaration list` | 缺 `-DKERNEL`/`-DDRIVERKIT` |
| 37 | `__darwin_dev_t` / `__darwin_mode_t` 等未定义 | `-I$W/bsd` 覆盖了 SDK 的 `<sys/types.h>`；**当前卡在这里** |

## 3. 可复现的构建命令

```bash
# 环境准备（见第 1、2 节）：/opt/unixnu-linux、/opt/iPhoneOS17.0.3.sdk
# shim：hostshim/（本仓库 scripts/xnu-linux-shim/）
# 辅助工具：pong-install、pong-mig、xcrun 桩（本仓库 scripts/xnu-linux-shim/bin/）

R=/path/to/UniXNU-mondrian
W=$R/.cache/xnu-work        # 已打补丁的 XNU 源码树
S=$R/scripts/xnu-linux-shim
FR=$R/.cache/fakeroot

export PATH=$S/bin:$PATH
export XNU_AVAILABILITY_PL=/iphoneos/usr/local/libexec/availability.pl

make -C "$W" \
  SDKROOT=iphoneos ARCH_CONFIGS=ARM64 MACHINE_CONFIGS=PONG KERNEL_CONFIGS=DEVELOPMENT \
  PLATFORM=iPhoneOS PLATFORMPATH=/opt/iPhoneOS17.0.3.sdk/Platforms/iPhoneOS.platform \
  CC=/opt/unixnu-linux/CommandLineTools/usr/bin/clang \
  LD=/opt/unixnu-linux/CommandLineTools/usr/bin/ld \
  HOST_CC="/usr/bin/clang-18 -I$S -include $S/pong_shim.h" \
  HOST_SDKROOT=/ HOST_SDKROOT_RESOLVED=/ \
  KERNEL_SDKROOT="$FR" \
  INSTALL=$S/bin/pong-install \
  MIG=$S/bin/pong-mig \
  IIG=/opt/unixnu-linux/XcodeDefault.xctoolchain/usr/bin/iig \
  LDFLAGS="-isysroot / $S/mach-o/swap_impl.o -luuid -lstdc++" \
  OBJROOT="$R/build/xnu/obj" SYMROOT="$R/build/xnu/sym" DSTROOT="$FR" \
  -j"$(nproc)"
```

## 4. 下一个人应该先做什么

1. **先试跳过 DriverKit**：`iokit/DriverKit` 只是头文件生成，内核本体可能不需要。
   如果能从 `EXPORT_MI_*` 列表里排除它，就能直接进 1,594 个 `.c` 的编译。
2. 跳不掉再修 iig 的头顺序：把 SDK 的 `usr/include` 放在 `-I$W/bsd` **之前**。
3. 编出 kernel 之后，打 `boot.img` 与内嵌 dylib 的工具在
   `scripts/make-k60-gpt-data-stream.py`、`scripts/install-k60-data-replace.py` 一带，
   ACM 拦截器见 [ACM-STUCK-2026-12-03.md](ACM-STUCK-2026-12-03.md)。
