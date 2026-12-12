    .text
    .global _start
_start:
    tst x0, #7
    b.eq 1f
    mov x0, #0
    ret
1:
    str x0, [x0, #16]
    str x0, [x0, #24]
    str wzr, [x0, #32]

    add x9, x0, #36
    mov x8, #25
2:
    str wzr, [x9]
    add x9, x9, #4
    subs x8, x8, #1
    b.ne 2b

    add x9, x0, #0x88
    mov x8, #25
3:
    mov x10, #32
4:
    str x0, [x9]
    add x9, x9, #8
    subs x10, x10, #1
    b.ne 4b
    subs x8, x8, #1
    b.ne 3b
    ret
