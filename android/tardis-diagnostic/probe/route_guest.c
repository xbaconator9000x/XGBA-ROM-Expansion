/* Original ARM7 route fixture. No game code, assets, save or map data. */
#include <stdint.h>
#ifndef ROUTE
#error ROUTE missing
#endif
#define MMIO ((volatile uint32_t *)0x04ff8000u)
#define TARDIS ((volatile uint32_t *)0x04ff8040u)
#define PROBE ((volatile uint32_t *)0x0203f900u)
#define AREA ((volatile uint8_t *)0x0203f000u)
#define ID ((volatile uint8_t *)0x0203f800u)
#define VRAM ((volatile uint16_t *)0x06000000u)
#define DISPCNT (*(volatile uint16_t *)0x04000000u)
#define VCOUNT (*(volatile uint16_t *)0x04000006u)
#define KEYS (*(volatile uint16_t *)0x04000130u)
#define COLOR(r,g,b) ((uint16_t)((r)|((g)<<5)|((b)<<10)))
static void rect(unsigned x,unsigned y,unsigned w,unsigned h,uint16_t c) {
 for(unsigned yy=y;yy<y+h;yy++)for(unsigned xx=x;xx<x+w;xx++)VRAM[yy*240u+xx]=c;
}
static void draw(void) {
 rect(0,0,240,160,COLOR(3,5,10));
 /* Original geometric diagnostic, not a Pokémon map. */
 rect(8,8,224,28,ROUTE==2?COLOR(3,15,8):COLOR(4,8,20));
 rect(10,48,220,24,PROBE[1]?COLOR(3,23,5):COLOR(22,2,2));
 rect(10,80,220,24,PROBE[3]?COLOR(20,15,2):COLOR(5,5,7));
 rect(10,112,220,24,PROBE[5]?COLOR(3,24,8):COLOR(5,5,7));
 for(unsigned i=0;i<PROBE[6]&&i<10;i++)rect(12+i*14,145,10,8,COLOR(31,25,6));
}
static int fetch(void){
 const char *id = ROUTE==2?"route.a":"route.b";
 for(unsigned i=0;i<8;i++)ID[i]=id[i];
 if(MMIO[0]!=0x58474241u||MMIO[1]!=1u)return 0;
 MMIO[2]=(uint32_t)ID;MMIO[3]=(uint32_t)AREA;MMIO[4]=64;MMIO[5]=1u;
 if(MMIO[6]!=1||MMIO[7]!=64)return 0;
 for(unsigned i=0;i<64;i++)if(AREA[i]!=(uint8_t)((ROUTE==2?0x31:0xa0)+i))return 0;
 return 1;
}
static uint32_t request(uint32_t route){
 if(TARDIS[0]!=0x54415244u||TARDIS[1]!=1u)return 0;
 TARDIS[3]=route;TARDIS[4]=1u;return TARDIS[5];
}
void _start(void) __attribute__((naked,section(".text.start")));
void _start(void){__asm__ volatile("ldr sp, =0x03007F00\n bl guest_main\n 1: b 1b\n");}
void guest_main(void){
 DISPCNT=0x0403;PROBE[0]=0x58475444u;PROBE[1]=fetch();PROBE[2]=PROBE[3]=PROBE[4]=PROBE[5]=PROBE[6]=0;PROBE[7]=ROUTE;draw();
 uint16_t prev=0x3ff;
 for(;;){
  while(VCOUNT<160){}while(VCOUNT>=160){}
  uint16_t cur=KEYS,hit=prev&(uint16_t)~cur;prev=cur;
  if(hit&2u){PROBE[2]++;PROBE[3]=request(3)==0;draw();}
  else if(hit&1u){PROBE[4]++;PROBE[5]=request(ROUTE)==1;draw();}
  else if(hit&0x100u){PROBE[6]++;draw();}
 }
}
