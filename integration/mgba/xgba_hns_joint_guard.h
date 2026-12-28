#ifndef XGBA_HNS_JOINT_GUARD_H
#define XGBA_HNS_JOINT_GUARD_H
#include "xgba_hns_bag_guard.h"
/* Independent prepared-short H&S destination guard. This proves byte,
 * alias, and regional custody, not authority to activate a third world.
 * Existing production tall-art and paired portal guards remain unchanged.
 * Caller must separately authenticate exact ROM/OAM, actual native route,
 * full source/other peers, sealed trainer and durable owner publication. */
static bool xhj_identity(const uint8_t*before,const uint8_t*after,size_t n,
                         const uint8_t*trainer){
 if(!trainer||!before||!after||n!=XGBA_PC_SNAPSHOT_BYTES)return false;
 const uint8_t*iw=before+XGBA_PC_EW;
 unsigned s2;
 if(!xhb_ptr(xpg32(iw+0x41d4),0xb0,&s2))return false;
 unsigned sa[14],sb[14];uint32_t ga,gb;
 const uint8_t*a=before+XGBA_PC_FLASH_AT,*b=after+XGBA_PC_FLASH_AT;
 return xpg_bank(a,xhb_len,sa,&ga)&&xpg_bank(b,xhb_len,sb,&gb)&&
        !memcmp(a+sa[0],trainer,14)&&!memcmp(b+sb[0],trainer,14)&&
        !memcmp(before+s2,trainer,14)&&!memcmp(after+s2,trainer,14);
}
static bool xgba_hns_joint_guard(const uint8_t*before,const uint8_t*after,size_t n){
 if(!before||!after||n!=XGBA_PC_SNAPSHOT_BYTES)return false;
 if(memcmp(before+XGBA_PC_EW,after+XGBA_PC_EW,XGBA_PC_IW)||
    memcmp(before+XGBA_PC_FLASH_AT+XGBA_PC_FLASH,after+XGBA_PC_FLASH_AT+XGBA_PC_FLASH,
           n-XGBA_PC_FLASH_AT-XGBA_PC_FLASH))return false;
 const uint8_t*iw=before+XGBA_PC_EW;
 if(xpg32(iw+0x5bd8)!=0x081974edu||xpg32(iw+0x5bdc)!=0x0819a0a1u||
    xpg16(before+0x1780)!=14||xpg16(before+0x1782)!=23)return false;
 for(unsigned i=0;i<10;i++)if(iw[0x5bd8+0x28+i])return false;
 unsigned sb1,sb2,pc;
 if(!xhb_ptr(xpg32(iw+0x41d8),0x3d00,&sb1)||!xhb_ptr(xpg32(iw+0x41d4),0xb0,&sb2)||
    !xhb_ptr(xpg32(iw+0x41dc),34144,&pc))return false;
 struct XjSpan blocks[]={{sb1,0x3d00},{sb2,0xb0},{pc,34144},{0x6dd0,48},{0x342a4,1},{0x34764,600}};
 if(!xj_disjoint(blocks,6))return false;
 const uint8_t*a=before+XGBA_PC_FLASH_AT,*b=after+XGBA_PC_FLASH_AT;
 unsigned sa[14],sb[14];uint32_t ga,gb;
 if(!xpg_bank(a,xhb_len,sa,&ga)||!xpg_bank(b,xhb_len,sb,&gb)||ga!=gb||memcmp(sa,sb,sizeof sa)||
    xpg32(a+sa[1])!=5||xpg32(b+sa[1])!=5||memcmp(a+sa[0],before+sb2,14)||
    memcmp(a+sa[0],b+sa[0],0x1000)||memcmp(before+sb2,after+sb2,0xb0)||
    xpg16(a+sa[1]+4)!=23||xpg16(a+sa[1]+6)!=14||xpg16(a+sa[1]+8)||
    xpg16(before+sb1+4)!=23||xpg16(before+sb1+6)!=13||xpg16(before+sb1+8))return false;
 unsigned po=sa[1]+0x238;
 if(a[po]>6||b[po]>6||!b[po]||before[0x342a4]!=a[po]||after[0x342a4]!=b[po]||
    memcmp(before+sb1+0x238,a+po,604)||memcmp(after+sb1+0x238,b+po,604)||
    memcmp(before+0x34764,a+po+4,600)||memcmp(after+0x34764,b+po+4,600))return false;
 /* Only party count byte and 600 party bytes; retain three padding bytes. */
 if(memcmp(a+po+1,b+po+1,3))return false;
 uint8_t allow[XGBA_PC_FLASH]={0};
 allow[po]=1;memset(allow+po+4,1,600);memset(allow+sa[1]+0xff6,1,2);
 unsigned pos=0;
 for(unsigned i=5;i<14;i++){
  unsigned len=xhb_len[i];
  if(memcmp(before+pc+pos,a+sa[i],len)||memcmp(after+pc+pos,b+sa[i],len))return false;
  /* Keep native active-box index, names/wallpapers and fusion metadata.
   * Permit only the 420 x 80 complete native card array. */
  unsigned lo=pos<4?4-pos:0,hi=pos>=33604?0:33604-pos;
  if(hi>len)hi=len;
  if(hi>lo){memset(allow+sa[i]+lo,1,hi-lo);memset(allow+sa[i]+0xff6,1,2);}
  pos+=len;
 }
 if(pos!=34144)return false;
 /* Independently refuse duplicates or nonempty inactive card headers. */
 uint8_t uids[426][8];unsigned count=0;
 for(unsigned i=0;i<6;i++){
  const uint8_t*c=b+po+4+100*i;
  if(i>=b[po]){if(c[19]&7)return false;continue;}
  if(!(c[19]&2)||!xpg32(c)&&!xpg32(c+4))return false;
  memcpy(uids[count++],c,8);
 }
 for(unsigned i=0;i<420;i++){
  const uint8_t*c=after+pc+4+80*i;
  bool empty=true;for(unsigned k=0;k<80;k++)if(c[k]){empty=false;break;}
  if(empty)continue;
  if(!(c[19]&2)||!xpg32(c)&&!xpg32(c+4))return false;
  memcpy(uids[count++],c,8);
 }
 for(unsigned i=0;i<count;i++)for(unsigned j=0;j<i;j++)if(!memcmp(uids[i],uids[j],8))return false;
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
   if(p==1||p==2){
    memset(allow+at,1,4);unsigned k=1+off/3968;memset(allow+sa[k]+0xff6,1,2);
   }
  }
  if(!xhb_projection(p,old,new,xhb_count[p]))return false;
 }
 struct XjSpan spans[]={{sb1+0x238,1},{sb1+0x23c,600},{0x342a4,1},{0x34764,600},
                       {pc+4,33600},{sb1+xhb_off[1],4*xhb_count[1]},{sb1+xhb_off[2],4*xhb_count[2]}};
 if(!xj_disjoint(spans,7))return false;
 for(unsigned i=0;i<XGBA_PC_EW;i++)if(before[i]!=after[i]){
  bool permitted=false;for(unsigned j=0;j<7;j++)permitted|=xj_within(i,spans[j]);
  if(!permitted)return false;
 }
 for(unsigned i=0;i<XGBA_PC_FLASH;i++)if(a[i]!=b[i]&&!allow[i])return false;
 return true;
}
#endif
