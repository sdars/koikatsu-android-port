#!/bin/bash
# Apply the libunity safe-initializer patch to a freshly built APK and sign it.
# Usage: make_v66_patch.sh <input.apk> <output.apk>
set -euo pipefail

IN=${1:?input apk}
OUT=${2:?output apk}
WORK=$(mktemp -d /root/v66patch.XXXXXX)

mkdir -p "$WORK/lib/arm64-v8a"
unzip -p "$IN" lib/arm64-v8a/libunity.so > "$WORK/lib/arm64-v8a/libunity.so"

/root/Knight/.venv/bin/python - "$WORK/lib/arm64-v8a/libunity.so" <<'PY'
import sys

path = sys.argv[1]
data = bytearray(open(path, "rb").read())
patch = open("/root/lianhuo/qemu_port/patches/safe_init_padded.bin", "rb").read()
assert len(patch) == 104, len(patch)
build_id = bytes.fromhex("4e6898afa9adbeb6b4286182513c7bffc409b5f5")
assert build_id in data, "unexpected libunity build id"
offset = 12928884
if data[offset:offset + len(patch)] == patch:
    print("already patched")
else:
    data[offset:offset + len(patch)] = patch
    open(path, "wb").write(data)
    print("patched at", offset)
PY

cp "$IN" "$OUT"
cd "$WORK"
zip -q -X "$OUT" lib/arm64-v8a/libunity.so
zipalign -f 4 "$OUT" "$OUT.aligned"
/opt/android-sdk/build-tools/34.0.0/apksigner sign \
  --ks /root/lianhuo/kks_apk/kks.keystore \
  --ks-pass pass:android --key-pass pass:android --ks-key-alias kks \
  --out "$OUT.signed" "$OUT.aligned"
mv "$OUT.signed" "$OUT"
/opt/android-sdk/build-tools/34.0.0/apksigner verify "$OUT"
sha256sum "$OUT"
rm -rf "$WORK" "$OUT.aligned"
