/* R147 exact H&S native message dispatch. Retain the original <848
 * branch and original Z/Max fallback; admit only verified Startle935.
 * Input registers and outputs match the displaced native code.
 * All exits preserve LR; this is a branch-only veneer, not a call. */
.syntax unified
.cpu arm7tdmi
.thumb
.section .text
.balign 4
.global used_move_gate
.thumb_func
used_move_gate:
    ldrh r0,[r2]
    movs r4,r0
    movs r3,#212
    lsls r3,r3,#2
    cmp r0,r3
    blo .Lused_name
    ldr r3,=935
    cmp r0,r3
    beq .Lused_name
    ldr r3,=0x0808d969
    bx r3
.Lused_name:
    ldr r3,=0x0808d98f
    bx r3
.balign 4
.global current_move_gate
.thumb_func
current_move_gate:
    ldrh r0,[r3]
    movs r1,r0
    movs r3,#212
    lsls r3,r3,#2
    cmp r0,r3
    blo .Lcurrent_name
    ldr r3,=935
    cmp r0,r3
    beq .Lcurrent_name
    ldr r3,=0x0808d019
    bx r3
.Lcurrent_name:
    ldr r3,=0x0808d041
    bx r3
.balign 4
.global last_move_gate
.thumb_func
last_move_gate:
    ldrh r3,[r2,#2]
    lsls r1,r1,#2
    cmp r3,r1
    blo .Llast_name
    ldr r0,=935
    cmp r3,r0
    beq .Llast_name
    ldr r0,=0x0808cb09
    bx r0
.Llast_name:
    ldr r0,=0x0808cb33
    bx r0
.balign 4
.ltorg
