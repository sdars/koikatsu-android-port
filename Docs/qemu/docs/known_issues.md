# Known QEMU/guest issues

## 1. system_server abort: `/dev/input` missing

Error:

```text
Abort message: 'Could not register INotify for /dev/input: No such file or directory'
```

Effect: system_server dies, `activity` service disappears, `am start` fails with
`Can't find service: activity`.

Fix: vendor `inputfix.rc` in the real super/vendor partition, creating `/dev/input`
at `post-fs-data`. See `super_vendor_inputfix.md`.

## 2. libunity TCG crash at `0xC54774`

Error: SIGSEGV at `0xC547AC` / `0xC547B8`, then `0xC54678` fault `0x18` after a
partial skip.

Fix: replace the 104-byte initializer with the scalar safe initializer. See
`libunity_safe_init.md`.

## 3. Guest SwiftShader RenderThread crash

Observed in the crash buffer:

```text
Fatal signal 11 ... in tid ... (RenderThread), pid ... (ndroid.settings)
#01 pc ... /vendor/lib64/egl/libGLESv2_swiftshader.so
    (sw::Renderer::executeTask(int)+328)
```

This is guest-side SwiftShader JIT code running under QEMU TCG. It can take down
SystemUI/Settings and contribute to system instability. Host-side GPU modes
(`-gpu host`, `-gpu software`, `-gpu swangle`) change which renderer is used but do
not always remove the guest fallback. Track this separately from Unity crashes.

## 4. Logo fade never completes

v63 logs:

```text
[KKSDBG] Scene.LoadStart begin Logo fadeIn=True
[KKSDBG] Scene.LoadStart fade begin
Unable to find _burst_generated
```

No `fade returned`, `fade end`, or `data.Load` follows. `FadeCanvas.StartAysnc`
awaits `ObservableEasing.Linear(...).FrameTimeInterval(...).ToUniTask(...)`.
The ReMotion/Burst observable does not complete under this IL2CPP/TCG build.

v64 replaces that awaiter with an equivalent linear `UniTask.NextFrame` loop using
`Time.unscaledDeltaTime` (or `Time.deltaTime` when `ignoreTimeScale` is false).

## 5. Log flood

Unity logs include full stack traces for every `Debug.Log` by default. v64 calls
`Application.SetStackTraceLogType(LogType.Log, StackTraceLogType.None)` before the
first scene load to keep logcat usable.

## 6. `-cores 4` breaks zygote/vold

Android 9 with `-cores 4`: `vold` disappears, `zygote` stays `stopped`, and the
vendor HAL static initializers crash in `libstagefright_codec2_vndk.so` at
`stp q0,q1,[x0]` right after `operator new`.  Android 10 with 4 cores also
restarts the framework.  Use `-cores 1`; host CPU above 100% is SwiftShader's
worker threads, not guest SMP.

## 7. `-prop ro.*` becomes `vendor.ro.*`

The emulator logs:

```text
unexpected '-prop' value ('ro.hw_timeout_multiplier=10'), only 'qemu.*' properties are supported
```

and qemu-props actually sets `vendor.ro.hw_timeout_multiplier`.  Put timeout
props in `/data/local.prop`:

```text
ro.hw_timeout_multiplier=100
ro.setupwizard.mode=DISABLED
```

## 8. system_server Watchdog via ProcessCpuTracker

Dropbox subject:

```text
Blocked in handler on ActivityManager (ActivityManager)
```

The handler is inside `ProcessCpuTracker.update -> collectStats ->
UnixFileSystem.resolve`; under TCG this can take hundreds of seconds after an
app launch timeout.  The 100x multiplier prevents the cascade.

## 9. `am start` before PackageManager finishes

`service check activity` can be `found` while the package is not yet resolved.
Wait for:

```text
cmd package resolve-activity --brief com.illusion.koikatsusunshine
```

to print the UnityPlayerActivity before starting.

## 10. v64 stall after Koikano shader load

Logs stop at:

```text
[KKSMat] Koikano Android shaders loaded=35
```

UnityMain (sysTid 1105) is at `libunity.so + 0x110e3f4`, inside the float math
routine at `0x110e348` called from `0x110e300`; the screen stays black.  The
function iterates `count = [x25+4]` pointers from `[x19+8]` and performs complex
multiplication per element.  This is the next debugging target.
