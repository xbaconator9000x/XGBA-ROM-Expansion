/* Real pinned mCore using a tiny original ARM loop. Internal mount is invoked
 * only by this separate test translation unit; production public pin gate
 * still rejects the synthetic input. No protected cartridge bytes. */
#include "../integration/mgba/xgba_pc_core.c"
#undef NDEBUG
#include <assert.h>
#include <stdio.h>
int main(void){
 uint8_t *rom=calloc(1,ROM),*seed=malloc(FLASH),*out=malloc(FLASH),*rgb=malloc(W*H*3);
 assert(rom&&seed&&out&&rgb);
 /* b . (ARM) and save detector signature, no Nintendo logo/data */
 rom[0]=0xfe;rom[1]=0xff;rom[2]=0xff;rom[3]=0xea;
 rom[0xb2]=0x96;memcpy(rom+0x100,"FLASH1M_V103",12);
 memset(seed,0xff,FLASH);seed[1]=0x32;seed[FLASH-1]=0x81;
 assert(!xgba_pc_core_open(rom,ROM,seed,FLASH));
 struct XgbaPcCore*s=mount(rom,ROM,seed,FLASH);assert(s);
 assert(xgba_pc_core_flash(s,out,FLASH)&&!memcmp(out,seed,FLASH));
 assert(xgba_pc_core_frame(s,1)&&xgba_pc_core_frame(s,0));
 assert(xgba_pc_core_rgb(s,rgb,W*H*3));
 uint8_t old;assert(xgba_pc_core_read(s,0x02000000,&old,1));
 assert(!xgba_pc_core_compare_byte(s,0x02000000,old^1,7));
 assert(xgba_pc_core_compare_byte(s,0x02000000,old,7));
 assert(xgba_pc_core_read(s,0x02000000,&old,1)&&old==7);
 assert(!xgba_pc_core_compare_byte(s,0x03000000,0,1));
 assert(!xgba_pc_core_read(s,0x0203ffff,&old,2));
 assert(!xgba_pc_core_read(s,0x08000000,&old,1));
 seed[0x10000]=0x45;assert(xgba_pc_core_restore(s,seed,FLASH));
 assert(xgba_pc_core_flash(s,out,FLASH)&&!memcmp(out,seed,FLASH));
 xgba_pc_core_close(s);
 s=mount(rom,ROM,seed,FLASH);assert(s);
 assert(xgba_pc_core_flash(s,out,FLASH)&&!memcmp(out,seed,FLASH));
 xgba_pc_core_close(s);free(rom);free(seed);free(out);free(rgb);
 puts("PASS direct mCore: exact public pin rejection, actual native frames/LCD, bounded RAM CAS, full 128KiB synthetic Flash and cold remount");
}
