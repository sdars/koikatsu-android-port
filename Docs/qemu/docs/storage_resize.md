# Growing the Android 10 ARM64 `/data` partition

The AVD starts with an 8 GiB data partition, which is not enough for the
Android-converted `abdata` set (43 GB total, 11 GB for `chara/` alone).  The
guest refused to load the character editor because `chara/co_top_00.unity3d`
(2.0 GB) and friends did not fit.

## What does not work

- Editing `disk.dataPartition.size` in `config.ini` only affects newly created
  images; the running guest still saw 8 GiB.
- `qemu-img resize userdata-qemu.img 24G` + `resize2fs` on the backing file is
  also invisible: the emulator boots a **qcow2 overlay**
  (`userdata-qemu.img.qcow2`) whose superblock copy shadows the backing file.

## Working procedure (test host, QEMU stopped)

```bash
IMG=/root/.android/avd/kks_arm64.avd/userdata-qemu.img
OVL=$IMG.qcow2

# 1. grow the backing file and its filesystem
qemu-img resize $IMG 24G
e2fsck -f -y $IMG
resize2fs $IMG 24G

# 2. grow the overlay's virtual size
qemu-img resize $OVL 24G

# 3. resize the filesystem *through the overlay* (this is the important step)
qemu-nbd -c /dev/nbd0 $OVL
e2fsck -f -y /dev/nbd0
resize2fs /dev/nbd0 24G
qemu-nbd -d /dev/nbd0
```

Also set `disk.dataPartition.size=24G` in the AVD `config.ini` so the emulator
keeps the size on later launches.

After boot:

```text
/dev/block/vdc  23G  4.6G  19G  20% /data
```

The guest block device itself must report 24 GiB
(`su 0 blockdev --getsize64 /dev/block/vdc` -> 25769803776).  If it still says
8589934592, the qcow2 overlay was not resized.

## Transferring bundles

`scripts/sendchunks.py` + `scripts/push_bundles_to_guest.sh` stream files into
the guest in 64 MiB chunks over `nc 10.0.2.2 <port>`; a single raw stream
truncates at ~98 % (observed 162845792 of 165247333 bytes), chunking is
reliable.  The 4.3 GB default-outfit set takes roughly 20 minutes at ~4 MB/s.
