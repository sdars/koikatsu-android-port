# Android 10 ARM64 on QEMU TCG: working display and boot notes

Date: 2026-12-12

This document records the configuration that finally produced a **visible,
capturable** Android 10 ARM64 guest on an x86_64 host and let the Koikatsu
Sunshine ARM64 APK reach the `Init` scene.

## Short version

```text
emulator 37.3.10.0, qemu-system-aarch64 (QEMU 2.12 based)
-accel off -cores 1 -memory 4096
-gpu swiftshader_indirect
Xvfb :102 1280x2000x24

guest /data/local.prop:
  ro.logd.size=2M
  ro.hw_timeout_multiplier=100
  ro.setupwizard.mode=DISABLED
```

`-gpu host` can boot and run the app, but the host GL/llvmpipe path eventually
wedges the guest's GPU ioctl and the X server. `-gpu swiftshader_indirect`
renders on host threads and keeps the guest console and X11 screenshots usable.

## Why `-prop ro.*` does not work

The emulator accepts `-prop name=value`, but `qemu-props` rewrites non-`qemu.*`
names by prefixing `vendor.`:

```text
received: ro.hw_timeout_multiplier=10
successfully set property 'vendor.ro.hw_timeout_multiplier' to '10'
```

So `getprop ro.hw_timeout_multiplier` is **not** set by `-prop`.  It must be
placed in `/data/local.prop` (userdebug builds read it early) or baked into
`/system/build.prop`.

With the multiplier at 100, the ActivityManager/Watchdog timeouts become
minutes instead of seconds, which is required under TCG.

## Multi-core TCG is not stable for this guest

4 vCPUs (`-cores 4`) reproducibly fails before or during zygote:

- Android 9: `vold` disappears, `zygote` stays `stopped`, system_server never
  starts; HAL static initializers crash in `libstagefright_codec2_vndk.so`
  (`stp q0,q1,[x0]` after `_Znwm`).
- Android 10: framework restarts and `activity` service disappears within a
  minute or two.

1 vCPU is stable enough to boot to `sys.boot_completed=1` and run the APK.
The host may still show >100% CPU because SwiftShader uses host worker threads;
that is not guest SMP.

## system_server watchdog and ANR cascade

Dropbox evidence (`/data/system/dropbox`):

```text
system_server_watchdog@...txt
  Subject: Blocked in handler on ActivityManager (ActivityManager)
```

The ANR trace (`/data/anr/trace_*`) shows the `ActivityManager` handler thread
inside:

```text
ProcessCpuTracker.update
  -> collectStats
  -> File.<init>
  -> UnixFileSystem.resolve
```

Under 1-vCPU TCG this CPU-stat walk takes hundreds of seconds.  An app launch
timeout triggers `appNotResponding`, which calls the same tracker from the
handler; the handler is blocked long enough for Watchdog to kill system_server.
The 100x `/data/local.prop` multiplier keeps the timeouts out of the way.

## Correct app launch ordering

Do **not** launch at `service check activity` alone.  At that moment
PackageManager may still be scanning and `am start` returns:

```text
Error type 3
Error: Activity class {com.illusion.koikatsusunshine/com.unity3d.player.UnityPlayerActivity} does not exist.
```

Wait for the resolver instead:

```text
while ! cmd package resolve-activity --brief com.illusion.koikatsusunshine \
        | grep -q UnityPlayer; do sleep 2; done
am start -n com.illusion.koikatsusunshine/com.unity3d.player.UnityPlayerActivity
```

## Screenshots

QEMU `screendump` returns a black 1080x1920 PPM with this display backend.
Capture the Qt window instead:

```bash
DISPLAY=:102 xwininfo -root -tree | grep 'kks_arm64'
DISPLAY=:102 import -window 0x400007 /root/shot.png
```

The window is 411x731 (the emulator scales the 1080x1920 guest).

## Live guest state

The AVD uses the **qcow2** userdata (`userdata-qemu.img.qcow2`), not the raw
`userdata-qemu.img` (which is nearly empty).  Mount the qcow2 with `qemu-nbd`
after stopping QEMU; it contains `/local/tmp/v64.apk`, the installed package and
the `abdata` tree.

## Current app status (v64)

```text
[KKSDBG] MessagePack AOT formatters registered: 39
[KKSDBG] WorldData.InitializeCall end id=0
[KKSDBG] sceneLoaded=Init mode=2 char=True
[KKSMat] character material shader map loaded: 843
[KKSMat] Koikano Android shaders loaded=35
```

After the shader log the UnityMain thread is at `libunity.so + 0x110e3f4`, in a
float/complex math inner loop called from `0x110e300`.  `debuggerd -b` shows no
caller frames for this thread (dynamic-SP function, unwinder cannot continue).
All other Unity threads are waiting.  The screen stays black.

Next step: identify the caller/array count for `0x110e300` (gdbstub + guest
memory), or run the same userdata on the faster 7950X3D build host to see
whether the loop is finite.

