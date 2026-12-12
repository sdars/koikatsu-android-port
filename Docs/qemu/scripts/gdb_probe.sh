#!/bin/bash
# Probe the running QEMU guest through the gdbstub.
# Prints thread list and the backtrace of any thread whose PC is inside libunity.
exec timeout 120 gdb-multiarch -q -batch \
  -ex 'set pagination off' \
  -ex 'set confirm off' \
  -ex 'target remote 127.0.0.1:1234' \
  -ex 'info threads' \
  -ex 'thread apply all bt 8' \
  -ex 'detach' 2>&1
