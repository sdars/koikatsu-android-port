#!/bin/bash
# Send commands to the guest through the serial bridge and print the new log output.
# Usage: guest_cmd.sh 'cmd1' 'cmd2' ...   (LOG=..., WAIT=... env override)
S=${LOG:-/root/ser29.log}
N=$(wc -c < "$S")
printf '%s\n' "$@" | timeout 6 nc 127.0.0.1 5472
sleep "${WAIT:-10}"
tail -c +$((N+1)) "$S"
