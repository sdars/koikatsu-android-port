#!/bin/bash
set -e
export DISPLAY=:102
export LD_LIBRARY_PATH=/opt/android-sdk/emulator/lib64/qt/lib:/opt/android-sdk/emulator/lib64:/opt/android-sdk/emulator/lib
export ANDROID_SDK_ROOT=/opt/android-sdk
export ANDROID_I_WANT_MY_TCG=yes

exec /opt/android-sdk/emulator/qemu/linux-x86_64/qemu-system-aarch64 \
  -avd kks_arm64_28 \
  -no-audio -no-boot-anim -no-snapshot \
  -accel off -gpu host -feature -Vulkan,-GLDMA,-GLDirectMem \
  -memory 4096 -cores 4 -selinux permissive \
  -shell-serial tcp:127.0.0.1:4473,server,nowait \
  -qemu -cpu cortex-a53 \
  -gdb tcp:127.0.0.1:1236 \
  -monitor tcp:127.0.0.1:1237,server,nowait \
  -device virtio_input_multi_touch_1
