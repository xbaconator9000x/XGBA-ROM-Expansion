.syntax unified
.thumb
.section .text
.global xgba_johto_load_trainer_back_pal
.thumb_func
xgba_johto_load_trainer_back_pal:
    cmp r0, #1
    bhi other
    ldr r3, native_decompress
    bx r3
other:
    push {r4,r5,r6,lr}
    movs r5, r1
    movs r4, r0
    ldr r3, native_decompress
    bl callr3
    movs r1, r5
    movs r0, r4
    ldr r3, native_customize
    bl callr3
    pop {r4,r5,r6,pc}
callr3:
    bx r3
.balign 4
native_decompress: .word 0x08034751
native_customize: .word 0x089ca141
