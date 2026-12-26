/* Exact FR v1.0 native TypeCalc Foresight boundary adaptation.
 * New ability 78 is allocated privately, not aliased to an existing ability.
 * Only the paired Normal/Ghost and Fighting/Ghost immunity table suffix is
 * bypassed; all ordinary effectiveness entries and Foresight remain intact.
 */
.syntax unified
.cpu arm7tdmi
.thumb
.section .text
.global hook_action
.global hook_flags
.global hook_explicit
.thumb_func
hook_action:
    ldr r0,[r0]
    movs r1,#128
    lsls r1,r1,#22
    ands r0,r1
    bne 1f
    ldr r1,=0x02023d6b
    ldrb r1,[r1]
    cmp r1,#3
    bhi 1f
    movs r0,#88
    muls r0,r1
    ldr r1,=0x02023be4+32
    ldrb r0,[r0,r1]
    cmp r0,#78
    beq 2f
    movs r0,#0
    b 1f
2:  movs r0,#1
1:  ldr r1,=0x0801e9d1
    bx r1
.align 2
.thumb_func
hook_flags:
    movs r1,#128
    lsls r1,r1,#22
    ands r0,r1
    bne 3f
    ldr r1,=0x02023d6b
    ldrb r1,[r1]
    cmp r1,#3
    bhi 3f
    movs r0,#88
    muls r0,r1
    ldr r1,=0x02023be4+32
    ldrb r0,[r0,r1]
    cmp r0,#78
    beq 4f
    movs r0,#0
    b 3f
4:  movs r0,#1
3:  cmp r0,#0
    ldr r1,=0x0801ecc1
    bx r1
.align 2
.thumb_func
hook_explicit:
    ldr r0,[r0]
    movs r1,#128
    lsls r1,r1,#22
    ands r0,r1
    bne 5f
    ldr r1,[sp,#4]
    cmp r1,#3
    bhi 5f
    movs r0,#88
    muls r0,r1
    ldr r1,=0x02023be4+32
    ldrb r0,[r0,r1]
    cmp r0,#78
    beq 6f
    movs r0,#0
    b 5f
6:  movs r0,#1
5:  ldr r1,=0x0801ef4d
    bx r1
.ltorg
