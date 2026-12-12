# 2026-12-12 v65 cold-boot experiment log

This file records wall-clock observations from the test host
`159.195.170.88`. The host has 16 CPUs and 64 GB RAM; the Android guest is
deliberately limited to one vCPU because multi-vCPU TCG is not stable for this
image.

## Why this log exists

QEMU TCG makes Android boot and PackageManager initialization much slower than
on a phone. Several earlier attempts looked like application failures when the
real problem was that `sys.boot_completed=1` had arrived before SystemServer had
finished starting services and scanning packages. Keeping the timeline avoids
repeating that mistake.

## v65 offline replacement

- v65 APK: `KoikatsuSunshine_arm64_zh_static_v65.apk`
- versionCode: 68
- size: 165081577 bytes
- SHA256: `361db8c5ed9f1dcf3187d1d6807494f4520a76eb78de5b04d186b0e57aec613b`
- installed path:
  `/data/app/com.illusion.koikatsusunshine-nm-XMTKSgrKagX5MZhuDbw==/base.apk`
- old `oat` directory renamed to `oat.v64bak` to force a new dexopt
- libunity in the v65 APK contains the 104-byte safe initializer patch

The host-side qcow2 was stopped before the replacement. After mounting it, the
package directory contained the 165 MB `base.apk`, the `lib/arm64` tree and
`oat.v64bak`; there was no current `oat` directory at that point.

## First v65 boot: 2026-12-12 12:52 UTC

Command:

```bash
/root/run_arm64_swsh.sh
```

Observed timeline:

| guest time / elapsed | observation |
|---|---|
| 12:52, about 77 s | serial prompt `console:/ $` |
| about 200 s | `sys.boot_completed=1`; `init.svc.bootanim=stopped` |
| 12:58:14 | `SystemServer: StartServices took to complete: 39820ms` |
| 12:58:14 | `phaseActivityManagerReady` and `StartServices` completed |

`service check package` and `service check activity` were already `found`
much earlier. `cmd package resolve-activity --brief
com.illusion.koikatsusunshine` still printed `No activity found`, and `pm
path` eventually returned the expected base.apk path. This confirms that
service registration is not the same as component resolution.

An `am start -n ...UnityPlayerActivity` issued during this window printed
`Starting: Intent { cmp=... }` but no Unity process appeared. The command had
been accepted by ActivityManager before the package/component state was ready.

## Diagnostic load made the first boot worse

The following were run during the first boot:

```text
ps -A
dumpsys package com.illusion.koikatsusunshine
logcat -d -b all > /data/local/tmp/all.txt
```

These are expensive under one-vCPU TCG. `/data/anr` then contained SystemUI
and RCS Service ANRs around 13:05. `dumpsys package` repeatedly hit its 10 s
dump timeout. The full logcat dump did not finish in a reasonable time and had
to be abandoned.

Conclusion: do not run broad `ps`, `dumpsys`, or `logcat -d -b all` while the
guest is still booting. Wait for SystemServer StartServices, then use focused
queries only.

## Offline state after the first boot

QEMU was stopped via the monitor, the qcow2 was mounted with `qemu-nbd`, and
the following were verified:

```text
/data/system/packages.xml:
  <package name="com.illusion.koikatsusunshine" ... version="68" ...>
  primaryCpuAbi="arm64-v8a"

/data/system/packages.list:
  com.illusion.koikatsusunshine 10116 0 /data/user/0/com.illusion.koikatsusunshine ... 68

/data/app/.../oat/arm64:
  base.odex  7108 bytes
  base.vdex  113704 bytes
```

The package and signature state are valid. The dexopt products were created by
the guest at 13:06, so the second boot can reuse them instead of repeating the
expensive initial scan.

## Second boot

The image was cleanly unmounted, QEMU was restarted, and a fresh serial log was
opened. The intended procedure is:

1. Wait for the serial prompt.
2. Wait until `getprop sys.boot_completed` is `1` **and** the focused
   `cmd package resolve-activity` check returns the Unity activity.
3. Start the app only once.
4. Capture the Qt window, not `screendump`.
5. Keep diagnostics focused; do not dump all log buffers.

The second-boot result and any v65 shader/editor screenshots are appended to
this file after the run.

## v65 runtime findings (same day, later boots)

The first installed v65 build reached PackageManager and started Unity, but
failed before the first scene:

```text
The file '.../base.apk/assets/bin/Data/c7d033...' is corrupted!
[Position out of bounds!]
UnityEngine.Resources:Load(String)
GameSetup.Setup:InitializeBeforeSceneLoad()
```

That resource file contains the `KKS/Manager` prefab. It was built from the
same project but the v65 copy had a different serialized layout than v64. The
installed APK itself had the correct SHA256, so this was not a partial copy.

Two repair candidates were tested:

1. **v65a**: replace only `assets/bin/Data/c7d033...` with the v64 copy and
   re-sign. Result: the resource loaded, but the APK still contained the
   unpatched `libunity.so` and crashed at `0xC547AC` (the old TCG initializer).
2. **v65b**: v65a plus the 104-byte `safe_init_padded.bin` patch at file offset
   `12928884`, re-signed with the same keystore. Result: Unity reached the full
   Init sequence:

```text
[KKSDBG] Character.Awake list loaded
[KKSDBG] Manager instantiated
[KKSDBG] sceneLoaded=Init mode=2 char=True
[KKSMat] character material shader map loaded: 843
[KKSMat] Koikano Android shaders loaded=35
```

After the 35-shader line there is still no next scene. The process stayed in
the `libunity.so + 0x110e3f4` complex-multiply loop. A QEMU monitor sample
caught a PC at `0x110e470` relative to the same library, confirming the loop is
executing rather than waiting on a mutex. The app was killed by the Android
watchdog after roughly 9.5 minutes with the 100x timeout.

The next boot sets `ro.hw_timeout_multiplier=1000` in `/data/local.prop` so the
loop can be sampled without the watchdog killing the process. The working
package is `/root/v65b.apk` on the test host and
`/root/v65b_signed.apk` on the build host, SHA256:

```text
9d659680b9793aedd865f7e0cbc4726d85ad31d7591427519a44a4526f190574
```

This is a runtime diagnostic build, not the final APK. It combines the v65
shader work with the v64 manager resource and the libunity safe initializer.

## Stable launch command

The authoritative run script is `scripts/run_arm64_swsh.sh`. It uses:

```text
-accel off -cores 1 -memory 4096
-gpu swiftshader_indirect
-feature -Vulkan,-GLDMA,-GLDirectMem
-selinux permissive
```

Do not pass `-prop ro.*`; use `/data/local.prop` instead.

## v65 APK was a corrupted build (root cause of `level2` / `c7d033`)

The v65 APK could not load `assets/bin/Data/level2`:

```text
The file '.../assets/bin/Data/level2' is corrupted!
[Position out of bounds!]
```

Scanning every `level*` file with UnityPy showed that **all** MonoBehaviour type
records in the v65 scenes had a zero `old_type_hash` (for example `LogoScene`,
`InitScene`, `ConvertCharaFile`).  The build log confirms the cause:

```text
Script attached to 'InitScene' in scene '.../Init.unity' is missing or no valid script is attached.
... 5334 identical warnings ...
```

v62/v63/v64 builds have **zero** such warnings and non-zero type hashes.

Root cause: the build started from a warm `Library/` whose
`Library/ScriptAssemblies` and `Library/PlayerScriptAssemblies` had been deleted
by the build wrapper.  Unity recompiled only the player assembly
(`Library/PlayerScriptAssemblies/Assembly-CSharp.dll`) but never regenerated the
editor assembly that the asset database uses to resolve MonoScript types, so
`GenerateScriptTypeHashes` reported `0.000ms` and every scene was serialized
with empty (32-byte) MonoBehaviour records and zero hashes.  The resulting
`level2` was 5364 bytes instead of 5372, the `KKS/Manager` prefab
(`c7d033...`) was 17472 bytes instead of 18152, and Unity rejected both at
runtime.

Fix: delete the whole `Library/ScriptAssemblies` **and**
`Library/PlayerScriptAssemblies` directories (not only the DLLs), then let the
build recompile every assembly before `BuildPipeline.BuildPlayer`.  The staging
area then produces scene files byte-identical to the known-good v64 build:

```text
level2  sha256 b7d0c19dcaf8610e861781dfb1aedd438d47be1bc6b0b14bec326789afbded9f 5372 bytes
```

and the build log contains zero `is missing or no valid script` warnings.

## The `libunity+0x110e348` loop is an FFT, not a hang to patch away

Disassembly of `libunity.so` at `0x110e348` shows a radix butterfly loop with
complex multiplies (`fmul`/`fnmul`/`fsub`) over a stack buffer sized from
`w0` (256 or 2048 floats) -- an FFT used by the audio DSP path.  Replacing the
function entry with `ret` (v65c) makes the caller use garbage output and the
process dies later with `SIGTRAP` in `Loading.Preload`.  Do not patch this
function; fix the audio backend instead.

Related: `-audio alsa` on the test host cannot initialise (no PulseAudio), the
guest logs `AudioTrack ... status: -38` every ~30 ms and FMOD retries in a hot
loop.  `-no-audio` is the working configuration.

## v66: clean rebuild reaches the title screen

Building from a fully recompiled `Library/` (see above) produced a consistent
APK.  After the `safe_init` patch and signing:

```text
/root/lianhuo/tmp/v66_signed.apk
sha256 d2dee9da812cb7fcd2eee7088ebd5176bc6bdcfdeed951487cb2ff71c30f28af
```

Runtime results on the test host:

```text
[KKSDBG] sceneLoaded=Title mode=Single char=True
[KKSDBG] active=Title frames=300/600/900/1200/1500
```

The title screen renders with the Chinese menu (开始新游戏 / 载入数据 /
角色编辑 / 额外内容 / 选项设置 / 结束游戏).  Frame rate is roughly 1-2 fps at
1080p under TCG + SwiftShader.

## FMOD blocks Unity until the guest has an audio device

With `-no-audio` the guest has no audio output, `AudioTrack` fails with
`status: -38`, and `org.fmod.FMODAudioDevice` spins in Java at ~30 % CPU while
the Unity engine thread (libil2cpp `pthread_cond_wait`) waits forever.  The
symptom is a black screen after `[KKSMat] Koikano Android shaders loaded=35`.

Do **not** patch the FFT function.  Instead give the guest an audio device that
does not depend on host sound hardware:

```bash
export QEMU_AUDIO_DRV=none   # QEMU discards samples, the device still exists
# and drop -no-audio from the emulator command line
```

With this the FMOD device thread finishes initialising, the engine leaves the
condition wait and the game continues to the title screen.  (The FMOD thread
still shows ~30 % CPU in `top -H`, but it no longer blocks the engine.)

## First UI bugs visible on the title flow

- Tapping 开始新游戏 opens the network handle-name dialog
  (`network/entryhn.unity3d / EntryHN`).
- The dialog text renders as magenta boxes - the bundle UI font material has
  no usable shader for the Android player.
- `AssetBundleManager` logs `Desired shader compiler platform 9 is not
  available in shader blob` while loading that bundle.
- The guest abdata (3.8 GB) has no `map/` directory; `map/common/00.unity3d`
  and `map/materials/00.unity3d` fail to open.

## Emulator window vs. guest orientation

The AVD skin is portrait (window 411x731) while the guest display is landscape
(`mCurrentOrientation=1`, 1920x1080).  Window captures are therefore rotated;
rotate them with `convert shot.png -rotate -90 shot_upright.png`.  Use
`-skin 1280x720` for a landscape window and cheaper rendering.

## Navigation into the character editor

With `-skin 1280x720` the guest display is 1280x720 (orientation=0) and the
window is 488x275.  Guest coordinates are window coordinates x2.623.

```text
title        角色编辑      (640, 527)
submenu      女性角色      (640, 488)
```

Use `input swipe X Y X Y 300` rather than `input tap`: at ~3 fps a 50 ms tap can
fall between frames and is dropped.

Observed sequence:

```text
[KKSDBG] Scene.LoadStart fade end
[KKSDBG] Scene.LoadStart data.Load CustomScene
[KKSDBG] active=Title frames=900/1200   (title keeps rendering while loading)
```

The screen then fades to black while the CustomScene bundles load.  After 15+
minutes the engine thread is still inside libunity (0x5d9d74 called from
0x4f2448/0x4f3264/0x5bca8c/0x6ac884, caller in libil2cpp), RSS keeps growing
(506 MB -> 546 MB) and the title frame counter stops, so the load is running but
extremely slow under one-vCPU TCG.  Units of the editor (custom/*.unity3d,
map/materials) are the next thing to profile; the missing map/ bundles and the
bundle shader variants are expected to surface here.

The load did not complete because the guest abdata had no `co_*` character
bundles at all (only `ao_*` accessories and `mt_*` materials).  logcat showed:

```text
Unable to open archive file: .../abdata/chara/co_shoes_00.unity3d
Unable to open archive file: .../abdata/chara/co_top_00.unity3d
Unable to open archive file: .../abdata/chara/mm_base.unity3d
```

## Full default outfit injected directly into the userdata image

Copying 4.3 GB through the serial/slirp path was far too slow (one 64 MiB chunk
stalled for minutes), so the bundles were written straight into the qcow2
overlay with the guest stopped:

```bash
qemu-nbd -c /dev/nbd0 /root/.android/avd/kks_arm64.avd/userdata-qemu.img.qcow2
mount /dev/nbd0 /mnt/udata
cp /root/bundles/*.unity3d \
  /mnt/udata/media/0/Android/data/com.illusion.koikatsusunshine/files/abdata/chara/
chown 1023:30116 /mnt/udata/media/0/.../chara/*.unity3d   # media_rw:sdcard_rw
chmod 0755 /mnt/udata/media/0/.../chara/*.unity3d
sync; umount /mnt/udata; qemu-nbd -d /dev/nbd0
```

Injected set: `co_top_00` (2.0 GB), `co_bot_00` (869 MB), `co_shoes_00`
(486 MB), `co_bra_00` (429 MB), `co_shorts_00` (255 MB), `co_socks_00`
(218 MB), `co_gloves_00` (186 MB), `co_panst_00` (145 MB), `mm_base` (14 MB).
The guest sees them as `u0_a116 sdcard_rw`, mode 0771.

After the injection the editor load keeps growing (RSS 618 MB -> 704 MB ->
724 MB) instead of failing on the first missing bundle, but it is still far
from finished after 20 minutes at ~3 fps.  The remaining abdata (the rest of
`chara/`, `map/materials` 3.5 GB) is not on the guest yet; the editor will ask
for more bundles as the user browses parts.

### Text renders as magenta

The network handle-name dialog (`开始新游戏`) shows magenta boxes instead of
text.  The bundle material `JKG-M_3_Warning_Outline_Y` is a UI material whose
shader has no Android variant; Unity logs `Desired shader compiler platform 9
is not available in shader blob` and uses the error shader.  The port's
KKSMat repair pass runs at startup and does not cover materials instantiated
later from abdata, which is why the dialog is still magenta.
