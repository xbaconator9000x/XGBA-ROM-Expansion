#ifndef XGBA_PC_PAGE_GUARD_H
#define XGBA_PC_PAGE_GUARD_H
#include <stdint.h>
#include <stddef.h>
#include <stdbool.h>
#include <string.h>
#include "xgba_resident_pc_handoff.h"
#define XGBA_PC_EW 0x40000u
#define XGBA_PC_IW 0x8000u
#define XGBA_PC_FLASH 0x20000u
#define XGBA_PC_STORAGE 33744u
#define XGBA_PC_FLASH_AT (XGBA_PC_EW+XGBA_PC_IW)
static uint16_t xpg16(const uint8_t*p){return (uint16_t)p[0]|((uint16_t)p[1]<<8);}
static uint32_t xpg32(const uint8_t*p){return (uint32_t)xpg16(p)|((uint32_t)xpg16(p+2)<<16);}
static uint16_t xpg_checksum(const uint8_t*p,size_t n){
 uint32_t sum=0;for(size_t i=0;i<n;i+=4)sum+=xpg32(p+i);return (uint16_t)(sum+(sum>>16));
}
/* Reviewed RR and Ghost physical save section lengths, not arbitrary profiles. */
static const unsigned xpg_rr[14]={3876,4080,4080,4080,3480,4080,4080,4080,4080,4080,4080,4080,4080,1104};
static const unsigned xpg_gg[14]={3876,3968,3968,3968,3816,3968,3968,3968,3968,3968,3968,3968,3968,2000};
static bool xpg_bank(const uint8_t*flash,const unsigned*length,unsigned *selected,uint32_t *gen){
 bool found=false;uint32_t best=0,observed=0;
 for(unsigned bank=0;bank<2;bank++){
  unsigned slots[14]={0},mask=0;uint32_t g=0;bool good=true;
  for(unsigned i=0;i<14;i++){
   unsigned at=bank*0xe000u+i*0x1000u;const uint8_t*p=flash+at;
   unsigned id=xpg16(p+0xff4);uint32_t stamp=xpg32(p+0xffc);
   if(xpg32(p+0xff8)!=0x08012025u||id>=14){good=false;continue;}
   if(stamp>observed)observed=stamp;
   if(!mask)g=stamp;
   if((mask&(1u<<id))||stamp!=g||xpg_checksum(p,length[id])!=xpg16(p+0xff6))good=false;
   slots[id]=at;mask|=1u<<id;
  }
  if(good&&mask==0x3fffu){
   if(found&&g==best)return false;
   if(!found||g>best){found=true;best=g;memcpy(selected,slots,sizeof slots);}
  }
 }
 if(!found||observed>best)return false;
 *gen=best;return true;
}
/* Both snapshots remain frozen at READY; token, callback, LCD and all non-PC
 * RAM/Flash must match. Independent complete PC byte witness on both sides.
 * Canonical Pokémon semantics are still verified by the trusted Python owner. */
static bool xgba_pc_page_guard(unsigned profile,const uint8_t*before,const uint8_t*after,size_t n,unsigned *pc_offset){
 if(!before||!after||!pc_offset||n!=XGBA_PC_SNAPSHOT_BYTES||(profile!=1&&profile!=2))return false;
 const unsigned *length=profile==1?xpg_rr:xpg_gg;
 uint32_t pc=xpg32(before+XGBA_PC_EW+0x5010);
 if(pc<0x02000000u||pc>0x02040000u-XGBA_PC_STORAGE||pc%4)return false;
 unsigned off=pc-0x02000000u;
 uint32_t saveblock=xpg32(before+XGBA_PC_EW+0x5008);
 if(saveblock<0x02000000u||saveblock>0x02040000u-(0x38u+600u)||saveblock%4)return false;
 unsigned sb_off=saveblock-0x02000000u;
 if(off<sb_off+0x38u+600u&&off+XGBA_PC_STORAGE>sb_off)return false;
 /* Reject overlap with the selector token and the live fixed party aliases. */
 if((off<=0x370bbu&&off+XGBA_PC_STORAGE>0x370b8u)||
    (off<0x244dcu&&off+XGBA_PC_STORAGE>0x24029u))return false;
 if(memcmp(before,after,off)||memcmp(before+off+XGBA_PC_STORAGE,after+off+XGBA_PC_STORAGE,XGBA_PC_EW-off-XGBA_PC_STORAGE)||
    memcmp(before+XGBA_PC_EW,after+XGBA_PC_EW,XGBA_PC_IW)||
    memcmp(before+XGBA_PC_FLASH_AT+XGBA_PC_FLASH,after+XGBA_PC_FLASH_AT+XGBA_PC_FLASH,n-XGBA_PC_FLASH_AT-XGBA_PC_FLASH))return false;
 const uint8_t *a=before+XGBA_PC_FLASH_AT,*b=after+XGBA_PC_FLASH_AT;
 unsigned sa[14],sb[14];uint32_t ga,gb;
 if(!xpg_bank(a,length,sa,&ga)||!xpg_bank(b,length,sb,&gb)||ga!=gb||memcmp(sa,sb,sizeof sa))return false;
 unsigned pos=0;
 for(unsigned id=5;id<14;id++){
  if(memcmp(before+off+pos,a+sa[id],length[id])||memcmp(after+off+pos,b+sa[id],length[id]))return false;
  pos+=length[id];
 }
 if(pos!=XGBA_PC_STORAGE)return false;
 for(unsigned i=0;i<XGBA_PC_FLASH;i++)if(a[i]!=b[i]){
  bool allowed=false;for(unsigned id=5;id<14;id++)if((i>=sa[id]&&i<sa[id]+length[id])||i==sa[id]+0xff6||i==sa[id]+0xff7){allowed=true;break;}
  if(!allowed)return false;
 }
 *pc_offset=off;return true;
}
#endif
