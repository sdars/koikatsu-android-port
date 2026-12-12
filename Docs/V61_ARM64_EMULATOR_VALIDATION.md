# v61 ARM64 实机化校验记录

日期：2026-12-11

## 结论

不是“不能跑 ARM 虚拟机”。已经在编译机 `64.20.61.133` 上实际启动
ARM64 Android 10 模拟器，安装并启动 `KoikatsuSunshine_arm64_zh_static_v60.apk`，
确认 Unity ARM64 进程、Activity 和 IL2CPP 运行时都真实进入执行阶段。

当前未完成的是“可用的画面校验”，不是 ARM64 执行：系统的 gfxstream/SwiftShader
输出报 `glTexSubImage2D ... error 0x502` 和 `Failed to find ColorBuffer`，
窗口为黑屏，`screencap` 在等待帧时阻塞。该问题需要在 GPU/显示后端解决，
不能再用 x86_64 或桌面 Unity 代替。

## 已实际确认的证据

启动结果：

```text
Status: ok
LaunchState: COLD
Activity: com.illusion.koikatsusunshine/com.unity3d.player.UnityPlayerActivity
TotalTime: 10445
WaitTime: 10594
```

Activity 栈：

```text
mResumedActivity: ActivityRecord{a8aea59 u0 com.illusion.koikatsusunshine/com.unity3d.player.UnityPlayerActivity t3}
```

Unity 运行时：

```text
Unity: SystemInfo CPU = ARM64, Cores = 1, Memory = 3948mb
Unity: Built from '2019.4/staging' branch, Version '2019.4.9f1'
Unity: Scripting Backend 'il2cpp', CPU 'arm64-v8a'
```

进程仍然存活：

```text
u0_a116 2921 1548 7162896 323280 0 0 S com.illusion.koikatsusunshine
```

## 启动期 system_server 崩溃的根因与修复

Android 10 ARM64 系统镜像的 `/dev/input` 目录在启动时不存在，
`system_server` 的 `EventHub` 直接 `SIGABRT`：

```text
F EventHub: Could not register INotify for /dev/input: No such file or directory
F libc: Fatal signal 6 (SIGABRT)
Abort message: 'Could not register INotify for /dev/input: No such file or directory'
```

已在 `system.img` 的 super 分区内定位逻辑 `vendor` 分区，向
`/vendor/etc/init/hw/init.ranchu.rc` 注入：

```text
on early-init
    mkdir /dev/input 0770 system input
on init
    mkdir /dev/input 0770 system input
on post-fs-data
    mkdir /dev/input 0770 system input
```

修复后 `system_server` 不再因 `EventHub` 崩溃，系统可在约 134 秒完成启动。

## 仍未完成的画面校验

- `-gpu auto`：`Failed to find ColorBuffer` / `invalid color buffer` 持续刷屏。
- `-gpu swiftshader_indirect`：`glTexSubImage2D ... error 0x502`，窗口黑屏。
- 两种模式下 `am start -W` 都能返回 `Status: ok`，说明 Activity/Unity 已启动，
  但 SurfaceFlinger/Unity 的帧没有可读回。

因此“角色编辑界面对比”这一步还没有真实截图结论；下一步必须更换可出帧的
GPU/显示后端，或使用真实 arm64 设备回读同一 APK 的帧。

## 2026-12-11 追加结论：模拟器侧已尝试的后端

为避免把“APK 问题”和“模拟器问题”混在一起，又做了以下对照：

- `-gpu guest`：仍走 `Android Emulator OpenGL ES Translator`，日志继续出现
  `glTexSubImage2D ... error 0x502`。
- `-gpu angle_indirect`：能枚举 OpenGL ES 3.1，但 zygote 反复收到信号 9，系统起不来。
- `-gpu host`：Vulkan 实例创建失败（`VK_ERROR_INCOMPATIBLE_DRIVER`），host GLES 也不可用。
- `-gpu swiftshader_indirect`：仍是 `ColorBuffer` / `0x502`。
- emulator 30.4.5：zygote 同样反复重启，且只到 GLES 2.0。
- 新建 6GB/8GB 的空 AVD、`-cores 1`、`-cpu cortex-a53`、关闭 `GLDirectMem` 和
  `GLAsyncSwap`：zygote 仍在启动阶段被杀。

结论：当前 x86_64 编译服务器上的 Android 10 ARM64 镜像在 QEMU TCG 下本身不能
稳定完成 zygote/system_server/图形栈初始化，不能靠改 APK 解决。要完成真实画面
验收，必须使用 ARM64 主机/云 ARM64 实例或真实 arm64 设备；继续在该 TCG 组合上
调 APK 会把模拟器故障误判成移植缺陷。

## Android 30 ARM64 镜像对照

又安装并实测了 `system-images;android-30;default;arm64-v8a`，使用新 AVD、8GB data、
`hw.screen=touch`（避免 ARM ranchu 没有 PCI 总线时的
`virtio_input_multi_touch_pci` 失败）以及 `-gpu angle_indirect`。

结果：Android 30 的 first-stage init 在约 5 秒时 `InitFatalReboot: signal 6`，
随后 `reboot: Restarting system with command 'bootloader'`，系统在进入 zygote
之前就中止。说明换镜像本身不能绕开当前 emulator/TCG/virtual-hardware 组合的启动故障。
