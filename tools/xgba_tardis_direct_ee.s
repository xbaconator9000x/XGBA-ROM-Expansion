.syntax unified
.cpu arm7tdmi
.thumb
.section .text
.ifndef CURRENT
.equ CURRENT, 2
.endif
.ifndef RESULT_ADDR
.equ RESULT_ADDR, 0x0200156e
.endif
.ifndef TARGET_ADDR
.equ TARGET_ADDR, 0x02001586
.endif
.global direct_request
.thumb_func
direct_request:
    ldr r3, =RESULT_ADDR
    movs r0, #0
    strh r0, [r3]
    ldr r0, =TARGET_ADDR
    ldrh r0, [r0]
    cmp r0, #1
    blo done
    cmp r0, #7
    bhi done
    cmp r0, #CURRENT
    beq done
    ldr r1, =0x04ff8040
    ldr r2, [r1]
    ldr r3, =0x54415244
    cmp r2, r3
    bne done
    ldr r2, [r1, #4]
    cmp r2, #1
    bne done
    ldr r2, [r1, #8]
    movs r3, #1
    lsls r3, r0
    tst r2, r3
    beq done
    str r0, [r1, #12]
    movs r3, #1
    str r3, [r1, #16]
    ldr r0, [r1, #20]
    cmp r0, #1
    bne done
    ldr r1, =RESULT_ADDR
    strh r3, [r1]
done:
    bx lr
    .ltorg
