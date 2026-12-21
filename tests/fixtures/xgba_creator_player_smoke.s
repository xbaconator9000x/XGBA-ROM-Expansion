/* Original minimal GBA program. Red means provider failure, green means
 * two compact grids at distinct offsets arrived, and blue means A pressed.
 * No game code, debug writes, game save, or third-party art. */
.syntax unified
.arm
.global _start
_start:
    b main
    .space 0xae
    .byte 0x96
    .space 0x0d
main:
    ldr r0, =0x04ff8000
    ldr r1, [r0]
    ldr r2, =0x58474241
    cmp r1, r2
    bne bad
    ldr r1, =first
    ldr r2, =0x02000000
    bl fetch
    cmp r3, #0x12
    bne bad
    ldr r1, =second
    bl fetch
    cmp r3, #0x34
    bne bad
    ldr r4, =0x03e0
    bl fill
    ldr r0, =0x04000130
wait_a:
    ldrh r1, [r0]
    tst r1, #1
    bne wait_a
    ldr r4, =0x7c00
    b done
bad:
    mov r4, #0x1f
done:
    bl fill
stop:
    b stop
fetch:
    ldr r5, =0x02000100
    mov r6, r5
copy_id:
    ldrb r7, [r1], #1
    strb r7, [r6], #1
    cmp r7, #0
    bne copy_id
    str r5, [r0, #8]
    str r2, [r0, #12]
    mov r3, #8
    str r3, [r0, #16]
    mov r3, #1
    str r3, [r0, #20]
    ldr r3, [r0, #24]
    cmp r3, #1
    bne bad
    ldr r3, [r0, #28]
    cmp r3, #8
    bne bad
    ldrb r3, [r2]
    bx lr
fill:
    ldr r1, =0x04000000
    ldr r2, =0x0403
    strh r2, [r1]
    ldr r1, =0x06000000
    ldr r2, =38400
loop:
    strh r4, [r1], #2
    subs r2, r2, #1
    bne loop
    bx lr
.ltorg
first: .asciz "rhh.m.002a.00"
second: .asciz "rhh.m.0001.00"
