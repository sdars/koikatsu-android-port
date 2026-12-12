#!/bin/bash
# Stable Android 10 ARM64 launch for the Koikatsu Sunshine port.
# One guest vCPU is intentional: multi-vCPU TCG breaks zygote/vold and HAL
# static initialization on this image.
set -e

export DISPLAY=:102
export LD_LIBRARY_PATH=/opt/android-sdk/emulator/lib64/qt/lib:/opt/android-sdk/emulator/lib64:/opt/android-sdk/emulator/lib
export ANDROID_SDK_ROOT=/opt/android-sdk
export ANDROID_I_WANT_MY_TCG=yes

exec /opt/android-sdk/emulator/qemu/linux-x86_64/qemu-system-aarch64 \
  -avd kks_arm64 \
  -no-audio -no-boot-anim -no-snapshot \
  -accel off -gpu swiftshader_indirect -feature -Vulkan,-GLDMA,-GLDirectMem \
  -memory 4096 -cores 1 -selinux permissive \
  -shell-serial tcp:127.0.0.1:4472,server,nowait \
  -qemu -cpu cortex-a53 \
  -gdb tcp:127.0.0.1:1234 \
  -monitor tcp:127.0.0.1:1235,server,nowait \
  -device virtio_input_multi_touch_1
