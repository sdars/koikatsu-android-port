#!/bin/bash
# Sample the guest PC through the QEMU monitor and print a histogram.
N=${N:-40}
for i in $(seq 1 "$N"); do
  printf 'stop\ninfo registers\ncont\n' | timeout 3 nc 127.0.0.1 1235 | awk '/^PC=/{print $1}' | head -1
  sleep 0.05
done | sort | uniq -c | sort -rn | head -20
