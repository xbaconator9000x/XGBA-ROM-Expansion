#ifndef XGBA_HNS_BAG_GUARD_H
#define XGBA_HNS_BAG_GUARD_H
#include "xgba_pc_joint_guard.h"
/* Independent full-snapshot H&S prepared native bag projection guard.
 * Caller authenticates exact cartridge, frozen field and canonical owner.
 * Only the reviewed balls and Potion may alter semantics. No native key,
 * TM, flags, trainer, Pokémon, PC or unrelated RAM/Flash modifications.
 */
static const unsigned xhb_len[14]={3892,3968,3968,3968,3856,3968,3968,3968,3968,3968,3968,3968,3968,2400};
static const unsigned xhb_off[6]={0x564,0xe28,0xa04,0xaa0,0xd20,0x914};
static const unsigned xhb_count[6]={236,92,39,160,66,60};
static bool xhb_shared(unsigned pocket,unsigned id){return (pocket==1&&id==28)||(pocket==2&&id>=1&&id<=4);}
static bool xhb_projection(unsigned pocket,const struct XjBagRow*old,const struct XjBagRow*new,unsigned n){
 if(n>236||!xj_pocket_valid(old,n)||!xj_pocket_valid(new,n))return false;
 struct XjBagRow want[236];unsigned qty[29]={0};
 for(unsigned i=0;i<n;i++){
  unsigned id=new[i].id;if(xhb_shared(pocket,id)){if(new[i].qty>99)return false;qty[id]=new[i].qty;}
  if(pocket==5&&((old[i].id&&old[i].qty!=1)||(new[i].id&&new[i].qty!=1)))return false;
 }
 for(unsigned i=0;i<n;i++){
  want[i]=old[i];unsigned id=old[i].id;if(!xhb_shared(pocket,id))continue;
  if(old[i].qty>99)return false;
  want[i]=qty[id]?(struct XjBagRow){id,qty[id]}:(struct XjBagRow){0,0};qty[id]=0;
 }
 for(unsigned id=1;id<29;id++)if(qty[id]){
  unsigned i=0;while(i<n&&want[i].id)i++;if(i==n)return false;
  want[i]=(struct XjBagRow){id,qty[id]};
 }
 unsigned k=0;for(unsigned i=0;i<n;i++)if(want[i].id)want[k++]=want[i];
 while(k<n)want[k++]=(struct XjBagRow){0,0};
 for(unsigned i=0;i<n;i++)if(!xj_row_equal(want[i],new[i]))return false;
 return true;
}
static bool xhb_ptr(unsigned addr,unsigned size,unsigned*out){
 return !(addr&3)&&xj_span(addr,size,out);
}
static unsigned xhb_flash_at(const unsigned*slots,unsigned offset){
 return slots[1+offset/3968]+offset%3968;
}
static bool xgba_hns_bag_guard(const uint8_t*before,const uint8_t*after,size_t n){
 if(!before||!after||n!=XGBA_PC_SNAPSHOT_BYTES)return false;
 if(memcmp(before+XGBA_PC_EW,after+XGBA_PC_EW,XGBA_PC_IW)||
    memcmp(before+XGBA_PC_FLASH_AT+XGBA_PC_FLASH,after+XGBA_PC_FLASH_AT+XGBA_PC_FLASH,
           n-XGBA_PC_FLASH_AT-XGBA_PC_FLASH))return false;
 const uint8_t*iw=before+XGBA_PC_EW;
 if(xpg32(iw+0x5bd8)!=0x081974edu||xpg32(iw+0x5bdc)!=0x0819a0a1u)return false;
 for(unsigned i=0;i<10;i++)if(iw[0x5bd8+0x28+i])return false;
 unsigned sb1,sb2,pc;
 if(!xhb_ptr(xpg32(iw+0x41d8),0x3d00,&sb1)||!xhb_ptr(xpg32(iw+0x41d4),0xb0,&sb2)||
    !xhb_ptr(xpg32(iw+0x41dc),34144,&pc))return false;
 struct XjSpan blocks[]={{sb1,0x3d00},{sb2,0xb0},{pc,34144},{0x6dd0,48}};
 if(!xj_disjoint(blocks,4))return false;
 const uint8_t*a=before+XGBA_PC_FLASH_AT,*b=after+XGBA_PC_FLASH_AT;
 unsigned sa[14],sb[14];uint32_t ga,gb;
 if(!xpg_bank(a,xhb_len,sa,&ga)||!xpg_bank(b,xhb_len,sb,&gb)||ga!=gb||memcmp(sa,sb,sizeof sa)||
    xpg32(a+sa[1])!=5||memcmp(a+sa[0],before+sb2,14)||memcmp(a+sa[1],before+sb1,10)||
    memcmp(a+sa[0],b+sa[0],0x1000))return false;
 unsigned sk=xpg16(a+sa[0]+0xac),lk=xpg16(before+sb2+0xac);
 for(unsigned p=0;p<6;p++){
  const uint8_t*desc=before+0x6dd0+8*p;
  if(xpg32(desc)!=0x02000000u+sb1+xhb_off[p]||desc[4]!=xhb_count[p]||desc[5]!=p*4||xpg16(desc+6))return false;
  struct XjBagRow old[236],new[236];
  for(unsigned i=0;i<xhb_count[p];i++){
   unsigned off=xhb_off[p]+4*i,at=xhb_flash_at(sa,off),live=sb1+off;
   old[i]=(struct XjBagRow){xpg16(a+at),xpg16(a+at+2)^sk};
   new[i]=(struct XjBagRow){xpg16(b+at),xpg16(b+at+2)^sk};
   if(xpg16(before+live)!=old[i].id||(xpg16(before+live+2)^lk)!=old[i].qty||
      xpg16(after+live)!=new[i].id||(xpg16(after+live+2)^lk)!=new[i].qty)return false;
  }
  if(!xhb_projection(p,old,new,xhb_count[p]))return false;
 }
 for(unsigned i=0;i<XGBA_PC_EW;i++)if(before[i]!=after[i]){
  bool allowed=false;for(unsigned p=1;p<=2;p++)if(i>=sb1+xhb_off[p]&&i<sb1+xhb_off[p]+4*xhb_count[p])allowed=true;
  if(!allowed)return false;
 }
 for(unsigned i=0;i<XGBA_PC_FLASH;i++)if(a[i]!=b[i]){
  bool allowed=false;
  for(unsigned p=1;p<=2;p++)for(unsigned j=0;j<4*xhb_count[p];j++)if(i==xhb_flash_at(sa,xhb_off[p]+j)){allowed=true;break;}
  for(unsigned k=1;k<=2;k++)if(i==sa[k]+0xff6||i==sa[k]+0xff7)allowed=true;
  if(!allowed)return false;
 }
 return true;
}
#endif
