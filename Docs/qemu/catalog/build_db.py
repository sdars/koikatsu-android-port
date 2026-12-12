#!/usr/bin/env python3
"""Build the searchable QEMU/Android 10 ARM64 knowledge base.

This script uses only the Python standard library. It intentionally indexes
documents and curated facts, not guest credentials or runtime secrets.
"""

from __future__ import annotations

import datetime as dt
import hashlib
import sqlite3
from pathlib import Path


ROOT = Path(__file__).resolve().parents[1]
DB = ROOT / "catalog" / "kks_qemu_knowledge.sqlite"
SCHEMA = ROOT / "catalog" / "schema.sql"


def sha256(path: Path) -> str:
    h = hashlib.sha256()
    with path.open("rb") as fh:
        for chunk in iter(lambda: fh.read(1024 * 1024), b""):
            h.update(chunk)
    return h.hexdigest()


def title_for(path: Path) -> str:
    try:
        for line in path.read_text(errors="replace").splitlines():
            if line.startswith("# "):
                return line[2:].strip()
    except OSError:
        pass
    return path.name


ISSUES = [
    (
        "missing-dev-input",
        "/dev/input missing aborts system_server",
        "system_server aborts with 'Could not register INotify for /dev/input: No such file or directory'; activity service disappears.",
        "The Android 10 default ARM64 AVD does not create the tmpfs /dev/input directory before system_server registers its inotify watch.",
        "Create /dev/input in vendor init (inputfix.rc at post-fs-data), or apply the recorded super/vendor image patch. Do not rely on a shell-launched vinput process.",
        "fixed",
        "docs/super_vendor_inputfix.md",
    ),
    (
        "libunity-safe-init",
        "libunity TCG crash in hash-table initializer",
        "SIGSEGV at libunity.so 0xC547AC/0xC547B8 during dlopen; later partial state faults at 0xC54678 with address 0x18.",
        "QEMU 2.12 TCG mis-executes a 104-byte ARM64 initializer using dup/stp/str q0 for a 0x1988-byte table.",
        "Patch file offset 12928884 with patches/safe_init_padded.bin (104 bytes, SHA256 0a2f0cf8ff3f2c38439dc078f46c9845c9d0dc1fea786c04768ceda2d7db26f1).",
        "fixed",
        "docs/libunity_safe_init.md",
    ),
    (
        "guest-swiftshader-crash",
        "Guest SwiftShader RenderThread crash",
        "Fatal signal 11 in RenderThread at /vendor/lib64/egl/libGLESv2_swiftshader.so sw::Renderer::executeTask.",
        "Guest-side SwiftShader JIT is itself running under TCG, so it can be corrupted or take too long.",
        "Use host-side swiftshader_indirect with a live Xvfb and one guest vCPU. Treat guest SwiftShader crashes as a separate backend problem.",
        "mitigated",
        "docs/known_issues.md",
    ),
    (
        "logo-fade",
        "Logo fade observable never completes",
        "Log stops after 'fade begin'; no 'fade returned' or data.Load.",
        "ReMotion/Burst FrameTimeInterval observable does not complete in the IL2CPP/TCG build.",
        "v64 replaces it with an equivalent UniTask.NextFrame loop driven by unscaled/regular delta time.",
        "fixed",
        "docs/known_issues.md",
    ),
    (
        "log-flood",
        "Unity log stack traces flood logcat",
        "Every Debug.Log line includes a managed stack trace, making the guest log buffer unusable and slowing TCG.",
        "Unity default stack-trace mode for normal logs.",
        "Call Application.SetStackTraceLogType(LogType.Log, StackTraceLogType.None) before the first scene load.",
        "fixed",
        "docs/known_issues.md",
    ),
    (
        "mttcg-unstable",
        "-cores 4 breaks Android boot",
        "Android 9: vold disappears and zygote stays stopped; Android 10: framework restarts and the activity service disappears.",
        "Multi-vCPU TCG is not reliable for this old Android ARM64 guest and its vendor HAL static initializers.",
        "Use -cores 1. Host CPU above 100% is SwiftShader worker activity, not guest SMP.",
        "known",
        "docs/android29_swiftshader.md",
    ),
    (
        "prop-prefix",
        "-prop ro.* becomes vendor.ro.*",
        "getprop ro.hw_timeout_multiplier returns blank even though the emulator accepted -prop.",
        "qemu-props prefixes non-qemu property names with vendor.",
        "Put ro.hw_timeout_multiplier=100, ro.logd.size=2M and ro.setupwizard.mode=DISABLED in /data/local.prop (or bake into build.prop).",
        "fixed",
        "docs/android29_swiftshader.md",
    ),
    (
        "watchdog-cputracker",
        "system_server Watchdog during ActivityManager ANR",
        "Dropbox reports 'Blocked in handler on ActivityManager (ActivityManager)'; trace is inside ProcessCpuTracker.update -> collectStats -> UnixFileSystem.resolve.",
        "Walking /proc CPU stats under one-vCPU TCG takes hundreds of seconds; the watchdog fires after ANR handling starts.",
        "Set ro.hw_timeout_multiplier=100 in /data/local.prop and avoid extra heavy shell commands during boot.",
        "mitigated",
        "docs/android29_swiftshader.md",
    ),
    (
        "package-manager-ordering",
        "Activity launch before PackageManager scan completes",
        "service check activity is found but am start reports the activity does not exist or does nothing; resolve-activity returns 'No activity found'.",
        "ActivityManager service is registered before package scanning/component resolution is complete; sys.boot_completed can also be set before StartServices finishes.",
        "Wait for cmd package resolve-activity --brief to print UnityPlayerActivity, and on a cold boot wait for SystemServer StartServices completion. Do not use service check alone.",
        "mitigated",
        "docs/experiment_log_2026-12-12.md",
    ),
    (
        "v64-black-stall",
        "v64 stalls after Koikano shader load",
        "After 843 material mappings and 35 Koikano shaders, UnityMain sits at libunity.so + 0x110e3f4 and the screen stays black.",
        "The PC is in a float/complex math loop called from 0x110e300; the unwinder cannot recover callers because the function uses a dynamic stack pointer.",
        "Debug the array count or obtain a caller from gdbstub/monitor readback. v65b confirms the loop is executing; set a longer watchdog multiplier before sampling.",
        "open",
        "docs/android29_swiftshader.md",
    ),
    (
        "v65-manager-resource",
        "v65 KKS/Manager resource failed to deserialize",
        "Unity reports base.apk/assets/bin/Data/c7d033... corrupted, Position out of bounds, during GameSetup.Setup.InitializeBeforeSceneLoad.",
        "The v65 build produced a different serialized layout for the KKS/Manager resource and Unity rejected it. The APK zip itself was intact and its SHA256 matched the build host.",
        "Use the v64 c7d033 resource in the diagnostic v65a/v65b APK, then re-sign. v65b reaches Manager instantiation and sceneLoaded=Init. The final rebuild must generate a valid manager resource rather than relying on this cross-build replacement.",
        "mitigated",
        "docs/experiment_log_2026-12-12.md",
    ),
    (
        "screendump-black",
        "QEMU screendump returns black",
        "monitor screendump produces a black 1080x1920 PPM while the app renders in the Qt window.",
        "The swiftshader_indirect display path does not expose the composited guest framebuffer to QEMU screendump.",
        "Capture the Qt child window with DISPLAY=:102 import -window <id>. The guest is 1080x1920; the window is about 411x731.",
        "known",
        "docs/android29_swiftshader.md",
    ),
    (
        "cold-boot-latency",
        "Cold boot takes minutes under TCG",
        "Serial prompt appears around 77 s, sys.boot_completed around 200 s, but SystemServer StartServices can finish several minutes later; SystemUI/RCS ANRs appear if boot is stressed.",
        "One-vCPU TCG plus package scanning and dexopt creates long monitor contention and GC pauses.",
        "Wait quietly for StartServices and package resolution. Keep the precompiled oat directory to avoid re-dexopt; avoid ps -A, full logcat dumps and package dumps during boot.",
        "mitigated",
        "docs/experiment_log_2026-12-12.md",
    ),
    (
        "v65-zero-script-hash",
        "v65 scenes serialized with empty MonoBehaviours",
        "Every level file loads a 32-byte LogoScene/InitScene object, all MonoBehaviour type hashes are zero, Unity reports level2 (and c7d033) corrupted, and the build log has 5334 'is missing or no valid script' warnings.",
        "The build wrapper deleted Library/ScriptAssemblies/*.dll and Library/PlayerScriptAssemblies/*.dll but kept a warm asset database. Unity recompiled only the player assembly (GenerateScriptTypeHashes 0.000 ms), the editor assembly vanished, and the build pipeline serialized every scene with unresolved MonoScripts.",
        "Delete the whole Library/ScriptAssemblies and Library/PlayerScriptAssemblies directories (not just the DLLs) before the build. Staging level2 then becomes 5372 bytes, sha256 b7d0c19dcaf8610e861781dfb1aedd438d47be1bc6b0b14bec326789afbded9f, byte-identical to the known-good v64 scene, with zero missing-script warnings.",
        "fixed",
        "docs/experiment_log_2026-12-12.md",
    ),
    (
        "fmod-audio-block",
        "Black screen after Koikano shaders when guest has no audio device",
        "With -no-audio the app stops after 'Koikano Android shaders loaded=35'. top -H shows org.fmod.FMODAudioDevice at ~30% CPU in Java and the Unity engine thread blocked in libil2cpp pthread_cond_wait; AudioTrack logs status -38.",
        "The emulator boots without an audio device, FMOD's Java device thread cannot create an AudioTrack and never signals the engine. The libunity 0x110e348 routine is an FFT used by the audio path, not the root cause.",
        "Run QEMU with QEMU_AUDIO_DRV=none (device present, samples discarded) instead of -no-audio. The engine then leaves the condition wait and reaches the title screen. Do not patch 0x110e348 to ret.",
        "fixed",
        "docs/experiment_log_2026-12-12.md",
    ),
    (
        "bundle-shader-platform",
        "Bundle UI text renders magenta and shader blob platform error",
        "Opening the network handle-name dialog (network/entryhn.unity3d / EntryHN) logs 'Desired shader compiler platform 9 is not available in shader blob' and the dialog text draws as magenta boxes.",
        "The bundle contains shaders without an Android player variant, so the UI material falls back to the error shader.",
        "Either rebuild the affected abdata bundles with Android shader variants or extend the runtime shader substitution to the bundle UI path before the material is created.",
        "open",
        "docs/experiment_log_2026-12-12.md",
    ),
    (
        "abdata-map-missing",
        "Guest abdata has no map directory",
        "AssetBundleManager logs 'Unable to open archive file .../abdata/map/common/00.unity3d' and '.../map/materials/00.unity3d'.",
        "The 3.8 GB guest abdata copy omits map/ (4.4 GB in abdata_android_static) because the 7.7 GB userdata partition cannot hold the full set.",
        "Copy the required map bundles for the scenes under test, or enlarge userdata. custom/ is already the Android-converted set (18 MB, same timestamps as abdata_android_static/custom).",
        "open",
        "docs/experiment_log_2026-12-12.md",
    ),
    (
        "data-partition-size",
        "Guest cannot hold the Android abdata (8 GiB data partition)",
        "The character editor requests chara/co_top_00.unity3d (2.0 GB), co_bot_00 (869 MB), co_shoes_00 (486 MB) and mm_base; the guest only had 2.2 GB free and no co_* bundles at all.",
        "The AVD ships an 8 GiB data partition. config.ini disk.dataPartition.size only affects new images and the emulator boots a qcow2 overlay whose superblock shadows the backing file.",
        "Grow the backing file (qemu-img resize + e2fsck + resize2fs), resize the qcow2 overlay, then resize the filesystem through qemu-nbd. Verify blockdev --getsize64 /dev/block/vdc = 25769803776 and df /data ~23G. Procedure in docs/storage_resize.md.",
        "fixed",
        "docs/storage_resize.md",
    ),
]


EXPERIMENTS = [
    (
        "2026-12-12-v64-1core",
        "2026-12-12",
        "test-159.195.170.88",
        "emulator 37.3.10.0; QEMU 2.12; API 29 arm64; -accel off -cores 1 -memory 4096; -gpu swiftshader_indirect; Xvfb :102 1280x2000x24; local.prop multiplier=100",
        "Reached sceneLoaded=Init, KKSMat 843 mappings, Koikano shaders=35, then UnityMain at libunity+0x110e3f4 with black screen.",
        "v64 display/shader loading path is alive, but the post-shader math loop is unresolved. v65 was built to fix skin/face shaders and is being re-tested.",
        "docs/android29_swiftshader.md",
    ),
    (
        "2026-12-12-mttcg",
        "2026-12-12",
        "test-159.195.170.88",
        "-cores 4 with API 28 and API 29 ARM64 AVDs",
        "API 28 vold/zygote failure; API 29 framework restart; HAL static initializer crash in libstagefright_codec2_vndk.so.",
        "Do not use guest SMP for this image. Host multithreading remains available to SwiftShader.",
        "docs/android29_swiftshader.md",
    ),
    (
        "2026-12-12-v65-first-boot",
        "2026-12-12",
        "test-159.195.170.88",
        "v65 APK installed offline at the package base.apk; oat.v64bak; cold boot with -cores 1 and local.prop 100x",
        "Serial prompt ~77 s; boot_completed=1 ~200 s; system_server StartServices not complete until ~6 min; resolve-activity still returned No activity found; a full logcat dump and ps scan caused SystemUI/RCS ANRs. Offline mount confirmed packages.xml version=68 and a new oat/arm64 base.odex/base.vdex at 13:06.",
        "The APK and package metadata are valid. Launch must wait for full SystemServer/package readiness and boot must not be stressed with diagnostic commands. Second boot should reuse the generated oat and be tested quietly.",
        "docs/experiment_log_2026-12-12.md",
    ),
    (
        "2026-12-12-v65b-diagnostic",
        "2026-12-12",
        "test-159.195.170.88",
        "v65 + v64 c7d033 manager resource + safe libunity initializer, re-signed; package installed in place with pm install -r; 1 vCPU swiftshader_indirect",
        "Unity reached Character.Awake list loaded, Manager instantiated, sceneLoaded=Init, 843 material mappings and 35 Koikano shaders. It then remained in libunity+0x110e3f4; a monitor sample caught PC at relative 0x110e470. Watchdog killed it after about 9.5 minutes at 100x multiplier.",
        "Confirmed the remaining black-screen stall is the complex-multiply loop, not the old libunity initializer or a missing manager asset. Reboot with multiplier 1000 and inspect the loop count/array before deciding whether to patch or optimize.",
        "docs/experiment_log_2026-12-12.md",
    ),
    (
        "2026-12-12-v66-title",
        "2026-12-12",
        "test-159.195.170.88",
        "clean rebuild (Library/ScriptAssemblies+PlayerScriptAssemblies removed, scripts recompiled); safe_init patch at 12928884; signed v66 sha256 d2dee9da812cb7fcd2eee7088ebd5176bc6bdcfdeed951487cb2ff71c30f28af; QEMU_AUDIO_DRV=none; -skin 1280x720",
        "Init scene loads, 843 material mappings, 35 Koikano shaders, sceneLoaded=Title, active=Title frames 300..1500. Title menu renders in Chinese at roughly 3 fps at 720p.",
        "The scene corruption and the FMOD block are both resolved. Next blockers are bundle shader variants (magenta dialog text) and the missing map/ bundles.",
        "docs/experiment_log_2026-12-12.md",
    ),
    (
        "2026-12-12-v66-editor",
        "2026-12-12",
        "test-159.195.170.88",
        "v66 at 1280x720; input taps via guest shell (input swipe x y x y 300) because input tap is too short for the 3 fps event loop",
        "Title -> 角色编辑 -> 女性角色 starts Scene.LoadStart data.Load CustomScene; title keeps rendering frames while the CustomScene bundles load; screen fades to black during the load.",
        "Character editor entry works. CustomScene load is the next observation point; expect missing map bundles and bundle shader issues to surface there.",
        "docs/experiment_log_2026-12-12.md",
    ),
]


COMMANDS = [
    ("start", "boot", "DISPLAY=:102 /root/run_arm64_swsh.sh", "Start the emulator under Xvfb. Keep one guest vCPU."),
    ("serial", "serial", "python3 /root/serial_bridge.py 4472 /root/ser29.log", "Serial log plus command port 5472."),
    ("serial-command", "serial", "printf '\\ncommand\\n' | timeout 10 nc 127.0.0.1 5472", "Send one command to the guest console."),
    ("screenshot", "display", "DISPLAY=:102 xwininfo -root -tree | grep kks_arm64", "Find the Qt child window id."),
    ("screenshot-capture", "display", "DISPLAY=:102 import -window 0x400007 /root/shot.png", "Capture the live Qt window; screendump is black."),
    ("stop", "lifecycle", "printf 'quit\\n' | nc 127.0.0.1 1235", "Clean QEMU monitor shutdown."),
    ("mount-userdata", "offline", "qemu-nbd -c /dev/nbd0 --format=qcow2 /root/.android/avd/kks_arm64.avd/userdata-qemu.img.qcow2 && mount /dev/nbd0 /mnt/avduser", "Only while QEMU is stopped."),
    ("umount-userdata", "offline", "umount /mnt/avduser && qemu-nbd -d /dev/nbd0", "Detach the userdata image."),
    ("wait-package", "launch", "cmd package resolve-activity --brief com.illusion.koikatsusunshine", "Wait for UnityPlayerActivity, not just service check activity."),
    ("launch", "launch", "am start -n com.illusion.koikatsusunshine/com.unity3d.player.UnityPlayerActivity", "Start the Unity activity after SystemServer is ready."),
]


PORTS = [
    (4472, "tcp", "guest serial console", "QEMU -shell-serial; use the bridge to log it."),
    (5472, "tcp", "serial bridge command port", "serial_bridge.py exposes this automatically."),
    (1234, "tcp", "QEMU gdbstub", "Useful for register/memory inspection; old target description is incomplete."),
    (1235, "tcp", "QEMU monitor", "screendump, info registers, quit."),
]


CONFIG = [
    ("emulator_version", "37.3.10.0", "/opt/android-sdk/emulator -version"),
    ("qemu_version", "2.12.0", "emulator bundled qemu-system-aarch64"),
    ("guest", "Android 10 / API 29 / arm64-v8a / userdebug", "system image default/arm64-v8a"),
    ("accel", "off", "TCG required on x86_64 host"),
    ("cores", "1", "only stable configuration"),
    ("memory_mb", "4096", "AVD/userdata configured at 4 GB"),
    ("gpu", "swiftshader_indirect", "host-side SwiftShader with Xvfb"),
    ("display", ":102 1280x2000x24", "Xvfb screen"),
    ("guest_resolution", "1080x1920", "window is scaled to ~411x731"),
    ("timeout_multiplier", "1000", "/data/local.prop for the diagnostic loop run; 100 for normal boots"),
    ("logd_size", "2M", "/data/local.prop"),
    ("apk", "KoikatsuSunshine_arm64_zh_static_v65.apk", "versionCode 68"),
    ("apk_sha256", "361db8c5ed9f1dcf3187d1d6807494f4520a76eb78de5b04d186b0e57aec613b", "v65 build"),
]


ARTIFACTS = [
    ("patches/safe_init_padded.bin", "libunity safe initializer patch", "0a2f0cf8ff3f2c38439dc078f46c9845c9d0dc1fea786c04768ceda2d7db26f1", 104, "Apply at file offset 12928884."),
    ("patches/inputfix.rc", "vendor init /dev/input fix", None, None, "Insert into vendor ext4 at /etc/init/inputfix.rc."),
    ("images/vendor_inputfix_part.img", "patched vendor ext4 partition", None, None, "56 MB extracted vendor partition for super/vendor writeback."),
    ("scripts/serial_bridge.py", "serial console bridge", None, None, "TCP 4472 -> log + command port 5472."),
    ("analysis/c2_vndk.so", "crashed codec2 vendor HAL", None, None, "Evidence for MTTCG/HAL static initializer failure."),
    ("docs/experiment_log_2026-12-12.md", "dated runtime experiment log", None, None, "v65 cold-boot timing and package readiness evidence."),
]


def main() -> None:
    DB.parent.mkdir(parents=True, exist_ok=True)
    tmp = DB.with_suffix(".sqlite.tmp")
    if tmp.exists():
        tmp.unlink()
    db = sqlite3.connect(tmp)
    db.executescript(SCHEMA.read_text())

    now = dt.datetime.now(dt.timezone.utc).replace(microsecond=0).isoformat()
    db.executemany("INSERT OR REPLACE INTO meta(key,value) VALUES(?,?)", [
        ("schema_version", "1"),
        ("project", "Koikatsu Sunshine ARM64 QEMU port"),
        ("generated_utc", now),
        ("scope", "QEMU/Android runtime knowledge; no credentials"),
        ("no_adb", "true"),
    ])

    for path in sorted(ROOT.rglob("*")):
        if not path.is_file() or path.suffix.lower() in {
            ".img", ".bin", ".so", ".apk", ".sqlite", ".sqlite-wal", ".sqlite-shm"
        }:
            continue
        if path.suffix.lower() not in {".md", ".txt", ".py", ".sh", ".s", ".sql", ".json"}:
            continue
        body = path.read_text(errors="replace")
        rel = path.relative_to(ROOT).as_posix()
        db.execute(
            "INSERT OR REPLACE INTO documents(path,title,sha256,bytes,body) VALUES(?,?,?,?,?)",
            (rel, title_for(path), sha256(path), path.stat().st_size, body),
        )

    db.executemany(
        "INSERT OR REPLACE INTO issues(id,title,symptom,root_cause,fix,status,evidence_path) VALUES(?,?,?,?,?,?,?)",
        ISSUES,
    )
    db.executemany(
        "INSERT OR REPLACE INTO experiments(id,date_utc,host,configuration,observed,conclusion,evidence_path) VALUES(?,?,?,?,?,?,?)",
        EXPERIMENTS,
    )
    db.executemany(
        "INSERT OR REPLACE INTO commands(id,category,command,notes) VALUES(?,?,?,?)",
        COMMANDS,
    )
    db.executemany(
        "INSERT OR REPLACE INTO ports(port,protocol,purpose,notes) VALUES(?,?,?,?)",
        PORTS,
    )
    db.executemany(
        "INSERT OR REPLACE INTO config(key,value,source) VALUES(?,?,?)",
        CONFIG,
    )
    for path, role, digest, size, notes in ARTIFACTS:
        full = ROOT / path
        if full.exists():
            digest = digest or sha256(full)
            size = size if size is not None else full.stat().st_size
        db.execute(
            "INSERT OR REPLACE INTO artifacts(path,role,sha256,bytes,notes) VALUES(?,?,?,?,?)",
            (path, role, digest, size, notes),
        )
    db.commit()
    db.execute("INSERT INTO documents_fts(documents_fts) VALUES('rebuild')")
    db.commit()
    db.close()
    tmp.replace(DB)
    print(f"wrote {DB} ({DB.stat().st_size} bytes)")


if __name__ == "__main__":
    main()
