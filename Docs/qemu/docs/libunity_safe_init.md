# libunity QEMU TCG crash and safe initializer

## Symptom

The app crashed during `dlopen("libunity.so")` at:

```text
pc 0000000000c547ac libunity.so
fault addr 0xffffff...
```

Linking later showed the same function was partially initialized and the next
crash was at `0xC54678`, fault address `0x18`, because `[x0+0x18]` had never been
written.

## Original function

Build ID: `4e6898afa9adbeb6b4286182513c7bffc409b5f5`

Virtual address `0xC54774`..`0xC547DC` (104 bytes):

```asm
    tst x0, #7
    b.eq 1f
    ...printf("unaligned")...
    ret
1:
    mov x8, xzr
    dup v0.2d, x0
    add x9, x0, #0x88
    stp x0, x0, [x0, #16]
    str wzr, [x0, #32]
    mov x10, xzr
    add x11, x0, x8, lsl #2
    str wzr, [x11, #36]
    str q0, [x9, x10]
    add x10, x10, #16
    cmp x10, #0x100
    b.ne ...
    add x8, x8, #1
    cmp x8, #0x19
    add x9, x9, #0x100
    b.ne ...
    ret
```

This initializes a 0x1988-byte hash table:

- `[x0+16] = x0`, `[x0+24] = x0`, `[x0+32] = 0`
- 25 words at `[x0+36]` are zeroed
- 25 buckets at `[x0+0x88]`, each 0x100 bytes, are filled with `x0`

## Safe replacement

`patches/safe_init.s` uses only scalar stores and no `dup`, `stp` or vector stores.
It preserves the unaligned-pointer behavior (return NULL) and the exact structure
layout.

Assemble and verify:

```bash
aarch64-linux-gnu-as -o safe_init.o safe_init.s
aarch64-linux-gnu-objcopy -O binary -j .text safe_init.o safe_init.bin
python3 - <<'PY'
data = open('safe_init.bin','rb').read()
assert len(data) == 92
open('safe_init_padded.bin','wb').write(data + b'\x1f\x20\x03\xd5'*4)
PY
aarch64-linux-gnu-objdump -D -b binary -m aarch64 \
  --adjust-vma=0xc54774 safe_init_padded.bin
sha256sum safe_init_padded.bin
```

Expected SHA256:

```text
0a2f0cf8ff3f2c38439dc078f46c9845c9d0dc1fea786c04768ceda2d7db26f1
```

Apply to the installed library (QEMU stopped):

```bash
dd if=safe_init_padded.bin of=/path/to/libunity.so \
  bs=1 seek=12928884 conv=notrunc
```

Verify:

```bash
aarch64-linux-gnu-objdump -D \
  --start-address=0xc54760 --stop-address=0xc547e0 \
  /path/to/libunity.so
```

The first bytes at `0xC54774` must be `1f 08 40 f2` (`tst x0,#7`) and the
function must end with `c0 03 5f d6` (`ret`) followed by NOPs.
