# Koikatsu Sunshine ARM64 QEMU Port Notes

This directory keeps the QEMU/Android runtime knowledge for the ARM64 port so it can be
rebuilt later without rediscovering the environment.

## Environment

- Host: Linux x86_64, Android SDK emulator 37.3.10, QEMU 2.12.0.
- Guest: Android 10 (API 29), arm64-v8a, userdebug/test-keys.
- AVD: `kks_arm64`.
- Display: Xvfb `:102`, `1280x2000x24`.
- No adb is used. Console, monitor and gdb are TCP sockets.

## Working QEMU invocation

```bash
export DISPLAY=:102
export LD_LIBRARY_PATH=/opt/android-sdk/emulator/lib64/qt/lib:/opt/android-sdk/emulator/lib64:/opt/android-sdk/emulator/lib
export ANDROID_SDK_ROOT=/opt/android-sdk
export ANDROID_I_WANT_MY_TCG=yes

/opt/android-sdk/emulator/qemu/linux-x86_64/qemu-system-aarch64 \
  -avd kks_arm64 \
  -no-audio -no-boot-anim -no-snapshot \
  -accel off -gpu swiftshader_indirect -feature -Vulkan,-GLDMA,-GLDirectMem \
  -memory 4096 -cores 1 -selinux permissive \
  -shell-serial tcp:127.0.0.1:4472,server,nowait \
  -qemu -cpu cortex-a53 \
  -gdb tcp:127.0.0.1:1234 \
  -monitor tcp:127.0.0.1:1235,server,nowait \
  -device virtio_input_multi_touch_1
```

Ports:

- `4472`: guest serial console.
- `1235`: QEMU monitor.
- `1234`: QEMU gdbstub.

`-accel off` requires `ANDROID_I_WANT_MY_TCG=yes` in the emulator environment.
The equivalent reproducible script is `scripts/run_arm64_swsh.sh`.

## Why non-headless

The headless QEMU binary does not consume guest frames. Unity then blocks in
`eglSwapBuffers` and the screen stays black. The non-headless binary plus a live Xvfb
display is required for Unity to present frames.

## GPU notes

- `-gpu swiftshader_indirect` is the current mode. It keeps the guest and the
  X11 window alive and produces capturable frames through host worker threads.
- `-gpu host` can boot, but the host GL/llvmpipe path eventually wedges the guest
  GPU ioctl and the X server.
- `-gpu software` uses host ANGLE/SwiftShader and does not make guest SwiftShader safe.
- `-gpu swiftshader` / `-gpu swangle` were tested and produced black screens or boot hangs.
- Guest crashes in `/vendor/lib64/egl/libGLESv2_swiftshader.so` (`sw::Renderer::executeTask`)
  are a known risk under TCG. See `docs/known_issues.md`.

## Boot and launch flow

1. Start QEMU and wait for the `console:/ $` prompt (observed at about 77 s
   for a cold v65 boot on the test host).
2. Confirm `/dev/input` exists. It is created at `post-fs-data` by the vendor
   `inputfix.rc` patch described in `docs/super_vendor_inputfix.md`.
3. Confirm `service check activity` reports `found`, then wait for package
   component resolution. Do not use the service check as a launch gate:

```text
cmd package resolve-activity --brief com.illusion.koikatsusunshine
```

On a cold boot, also allow SystemServer `StartServices` to finish. `sys.boot_completed=1`
can arrive before the package/component scan is complete. Avoid broad `ps`,
`dumpsys package` and full `logcat -d -b all` while boot is still under way.

4. Start the app:

```text
am start -n com.illusion.koikatsusunshine/com.unity3d.player.UnityPlayerActivity
```

Do not restart zygote unless necessary. If zygote must be restarted, `/dev/input`
must already exist, otherwise system_server aborts with:

```text
Could not register INotify for /dev/input: No such file or directory
```

## Legacy vinput

`/data/local/tmp/vinput` creates `/dev/input/event0` but can die when its launching
shell exits. It is not needed after the vendor `inputfix.rc` fix. For UI automation,
prefer Android's `input tap` / `input swipe`, which do not need a physical input node.

## libunity TCG patch

QEMU 2.12 TCG mis-executed the hash-table initializer at `0xC54774` in
`libunity.so` (Build ID `4e6898afa9adbeb6b4286182513c7bffc409b5f5`). The original
function used `dup v0.2d`, `stp` and `str q0`; it crashed at `0xC547AC` / `0xC547B8`.
The safe replacement is in `patches/safe_init.s`; the 104-byte binary is
`patches/safe_init_padded.bin`.

Patch location:

- virtual address: `0xC54774`
- file offset: `12928884`
- length: `104` bytes
- SHA256 of patched bytes: `0a2f0cf8ff3f2c38439dc078f46c9845c9d0dc1fea786c04768ceda2d7db26f1`

See `docs/libunity_safe_init.md` for the assembly and verification commands.

## Current status

- libunity crash: fixed and verified through `Character.Awake` 17/17 and `KKSMat` shader load.
- system_server `/dev/input` abort: root cause found; vendor `inputfix.rc` patch prepared.
- Logo transition: v63 logs show `Scene.LoadStart begin Logo`, `fade begin`, then a hang in
  the ReMotion fade observable. v64 replaces that observable with a manual UniTask fade.
- Character editor fidelity (face, organs, orientation, Japanese remnants): not yet re-verified
  against the PC original; this is the next major workstream after Logo/Title is stable.

## 2026-12-12 update

- `-gpu swiftshader_indirect` + Xvfb is the only backend that gives a
  capturable window AND keeps the guest alive; `screendump` is black but
  `import -window <emulator-window>` works.
- `-cores 4` is unstable (zygote/vold/system_server fail); use `-cores 1`.
- `-prop ro.*` is rewritten to `vendor.ro.*`; put `ro.hw_timeout_multiplier=100`
  in `/data/local.prop` instead.
- `am start` must wait for `cmd package resolve-activity`, not just
  `service check activity`.
- v64 starts the Activity, loads `WorldData`, reaches `sceneLoaded=Init`,
  loads 843 material shader mappings and 35 Koikano shaders, then stalls in
  `libunity.so + 0x110e3f4` (UnityMain) with a black screen.
- v65 fixes the skin-body and skin-face shader paths (attributes, blush UV,
  layer order, paint masks) and is installed offline in the test AVD. Its
  first cold boot confirmed package versionCode 68 and generated a valid
  `oat/arm64`; the character-editor visual check is still the next gate.

See `docs/android29_swiftshader.md` for the full recipe and evidence.
See `docs/experiment_log_2026-12-12.md` for the boot timeline, the
PackageManager ordering failure and the diagnostic-load ANR lesson.

## Searchable knowledge base

`catalog/kks_qemu_knowledge.sqlite` is a documentation-only SQLite database
built from this directory. It contains full-text document search plus curated
tables for issues, experiments, commands, ports, configuration and artifacts:

```bash
python3 qemu_port/catalog/build_db.py
sqlite3 qemu_port/catalog/kks_qemu_knowledge.sqlite \
  "select id,title,status from issues order by id;"
```

The schema is in `catalog/schema.sql`. The database stores no credentials and
does not depend on a running guest.

## Files

- `scripts/run_arm64_swsh.sh`: authoritative stable launch script (1 vCPU,
  swiftshader_indirect, Xvfb :102).
- `scripts/run_arm64_gdb.sh`: earlier launcher retained for gdbstub work.
- `patches/safe_init.s`: safe ARM64 initializer source.
- `patches/safe_init_padded.bin`: exact 104-byte patch payload.
- `patches/inputfix.rc`: vendor init fragment that creates `/dev/input`.
- `images/vendor_inputfix_part.img`: 56 MB vendor ext4 partition with `inputfix.rc` already inserted;
  write it into the super/vendor extent at system.img offset `1074790400`.
- `docs/libunity_safe_init.md`: crash analysis and patch procedure.
- `docs/super_vendor_inputfix.md`: real super/vendor offsets and patch procedure.
- `docs/known_issues.md`: current failure modes and diagnostics.
- `docs/boot_flow.md`: cold boot, launch and cleanup checklist.
- `docs/android29_swiftshader.md`: working swiftshader/1-core launch, timeout
  multiplier, PackageManager ordering and the v64 stall point.
- `docs/experiment_log_2026-12-12.md`: dated v65 boot timeline and lessons.
- `catalog/`: SQLite schema, builder and generated QEMU knowledge database.
- `scripts/serial_bridge.py`: persistent serial logger with a TCP command port
  (`serial_port + 1000`).
