# Cold boot and launch checklist

1. Start Xvfb if it is not running:

```bash
screen -dmS xvfb102 Xvfb :102 -screen 0 1280x2000x24 -ac
```

2. Start QEMU:

```bash
screen -dmS arm64 bash -lc '/root/run_arm64_gdb.sh > /root/arm64_run.log 2>&1'
```

3. Wait for the serial console prompt:

```bash
printf '\n' | timeout 5 nc 127.0.0.1 4472 | tail -5
```

4. Verify the input directory and activity service:

```text
ls -ld /dev/input
service check activity
```

5. Start the app:

```text
am start -n com.illusion.koikatsusunshine/com.unity3d.player.UnityPlayerActivity
```

6. Verify the process and logs:

```text
pidof com.illusion.koikatsusunshine
logcat -d -t 400 > /data/local/tmp/run.txt
grep KKSDBG /data/local/tmp/run.txt | tail -60
```

7. Screenshot:

```bash
DISPLAY=:102 xwininfo -root -tree
DISPLAY=:102 import -window <child-window-id> /root/shot.png
```

## Cleanup

- Quit QEMU with the screen session or `kill <qemu-pid>`; do not use a broad
  `pkill -f qemu-system`.
- Disconnect any `qemu-nbd` devices and unmount `/mnt/avduser`.
- Remove stale `*.lock` files in the AVD directory only after QEMU is stopped.
- Stop temporary screens (`v62http`, raw nc listeners, etc.) when finished.
