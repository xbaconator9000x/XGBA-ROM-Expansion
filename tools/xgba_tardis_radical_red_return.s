.syntax unified
.cpu arm7tdmi
.thumb
.section .text
.global xgba_radical_red_return
.thumb_func
xgba_radical_red_return:
    ldr r0, =0x020370d0
    movs r2, #0
    strh r2, [r0]
    ldr r1, =0x04ff8040
    ldr r2, [r1]
    ldr r3, =0x54415244
    cmp r2, r3
    bne done
    ldr r2, [r1, #4]
    cmp r2, #1
    bne done
    ldr r2, [r1, #8]
    movs r3, #128
    tst r2, r3
    beq done
    movs r2, #7
    str r2, [r1, #12]
    movs r3, #1
    str r3, [r1, #16]
    ldr r2, [r1, #20]
    cmp r2, #1
    bne done
    strh r3, [r0]
done:
    bx lr
    .ltorg
