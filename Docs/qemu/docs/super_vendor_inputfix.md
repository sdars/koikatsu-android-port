# Creating `/dev/input` before system_server

## Root cause

After a zygote restart, system_server aborted with:

```text
Abort message: 'Could not register INotify for /dev/input: No such file or directory'
```

`/dev/input` is a tmpfs directory. The AVD's input device did not create it, and
`vinput` can die when its launching shell exits. system_server then dies and the
`activity` service disappears (`am start` reports `Can't find service: activity`).

## Where `/vendor` actually lives

`/vendor` is not `vendor.img` and is not selected by `-vendor`. It is a dynamic
partition inside the `super` partition of `system.img`.

Guest query:

```text
lpdump /dev/block/by-name/super
```

Observed layout:

```text
Metadata version: 10.0
Partition table:
  Name: system
    Extents: 0 .. 2091623 linear super 2048
  Name: vendor
    Extents: 0 .. 109559 linear super 2095104
Block device table:
  Partition name: super
  First sector: 2048
  Size: 3229614080 bytes
```

`system.img` GPT:

```text
Number  Start sector  End sector  Name
   1          2048        4095  vbmeta
   2          4096     6311935  super
```

Therefore the vendor ext4 partition starts at:

```text
(4096 + 2095104) * 512 = 1074790400 bytes
```

and is `109560` sectors (`56094720` bytes) long.

## Patch contents

`patches/inputfix.rc`:

```text
on post-fs-data
    mkdir /dev/input 0755 root root
```

## Patch procedure used

The vendor ext4 image was extracted from the original `vendor.img` partition:

```bash
dd if=vendor.img of=/tmp/vendor_part.img bs=512 skip=2048 count=110592
```

The rc file was inserted with `debugfs` (the image has the `shared_blocks`
feature, so a read-write mount is not possible):

```bash
debugfs -w -R 'write /tmp/inputfix.rc /etc/init/inputfix.rc' /tmp/vendor_part.img
```

Then the first `109560` sectors were written into the real super/vendor extent:

```bash
dd if=/tmp/vendor_part.img of=/root/system_inputfix.img \
  bs=512 seek=2099200 count=109560 conv=notrunc
```

`seek=2099200` is `4096 + 2095104`.

The emulator opens the base system image directly when snapshot/writable-system
is not used, so the patched image must replace
`/opt/android-sdk/system-images/android-29/default/arm64-v8a/system.img` (keep a
backup) or be supplied through the correct system-overlay mechanism.

## Verification

After boot:

```text
ls -ld /dev/input
cat /vendor/etc/init/inputfix.rc
service check activity
```

Expected:

```text
drwxr-xr-x 2 root root 40 ... /dev/input
on post-fs-data
    mkdir /dev/input 0755 root root
Service activity: found
```
