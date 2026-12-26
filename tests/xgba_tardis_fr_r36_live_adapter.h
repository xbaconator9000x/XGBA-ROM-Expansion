/* Diagnostic only: exact independently reviewed R32 ELF ABI. */
#include "xgba_tardis_fr_r32_abi.h"
static bool fr_r33_party_bag_plan(struct World *w,const uint8_t *old,const uint8_t *next,struct LivePlan *plan){
 char hash[65];hex(w->digest,hash);
 if(strcmp(hash,"5ec55ffa463eeab1455deaf41b96357adbe98a5d31489222184f37085e17aed3"))return false;
 struct mCore *c=w->core;
 if(c->busRead32(c,XGBA_R32_gMain)!=XGBA_R32_CB1_Overworld||
    c->busRead32(c,XGBA_R32_gMain+4)!=XGBA_R32_CB2_Overworld)return false;
 unsigned slot=c->busRead8(c,XGBA_R32_gPlayerAvatar+5);if(slot>=16)return false;
 unsigned obj=XGBA_R32_gObjectEvents+slot*36;
 if(c->busRead8(c,obj+8)!=255||c->busRead8(c,obj+9)!=0||c->busRead8(c,obj+10)!=3||
    c->busRead16(c,obj+16)!=27||c->busRead16(c,obj+18)!=21)return false;
 const uint8_t *a=native_section(old,1,0x08012025u),*b=native_section(next,1,0x08012025u),*a0=native_section(old,0,0x08012025u),*b0=native_section(next,0,0x08012025u),*a2=native_section(old,2,0x08012025u),*b2=native_section(next,2,0x08012025u);
 if(!a||!b||!a0||!b0||!a2||!b2||a-old!=b-next||a0-old!=b0-next||a2-old!=b2-next||rd32(a+0x34)>6||rd32(b+0x34)>6)return false;
 const unsigned flag=0xee0+0x847/8,rel=flag-3968;
 const unsigned starter=0xee0+0x828/8,startrel=starter-3968;
 size_t off=a-old,off0=a0-old,off2=a2-old;bool bag=false;
 bool identity=memcmp(a0,b0,0x1000)!=0,startflag=a2[startrel]!=b2[startrel];
 bool first=identity||startflag;
 /* Permit identity only for an unentered, same-avatar first arrival
  * whose reviewed bridge imports a real party and unlocks its menu.
  * No gender/graphics/template or already-owned party rewrite here. */
 if(first&&(w->entered||rd32(a+0x34)!=0||
            a0[8]>1||a0[8]!=b0[8]||!fr_live_name(a0)||!fr_live_name(b0)||(a2[startrel]&1)||
            (rd32(b+0x34)>0?((a2[startrel]^b2[startrel])!=1||!(b2[startrel]&1)):(a2[startrel]!=b2[startrel]))))return false;
 for(size_t i=0;i<FLASH;i++)if(old[i]!=next[i]){
  bool pocket=false;
  for(unsigned k=0;k<sizeof(fr_fields)/sizeof(*fr_fields);k++){
   const struct FrBagField *f=fr_fields+k;
   pocket|=i>=off+f->off&&i<off+f->off+4*f->slots;
  }
  bool flagbyte=i==off2+rel;bag|=pocket||flagbyte;
  bool who=identity&&((i>=off0&&i<off0+8)||(i>=off0+10&&i<off0+14)||(i>=off0+0xff6&&i<off0+0xff8));
  bool approved=who||(startflag&&i==off2+startrel)||pocket||flagbyte||(i>=off+0x34&&i<off+0x38+600)||(i>=off+0xff6&&i<off+0xff8)||(i>=off2+0xff6&&i<off2+0xff8);
  if(!approved)return false;
 }
 uint32_t sb1=c->busRead32(c,XGBA_R32_gSaveBlock1Ptr),sb2=c->busRead32(c,XGBA_R32_gSaveBlock2Ptr);
 if(sb1<0x02000000u||sb1>0x02040000u-0x3d01u||sb2<0x02000000u||sb2>0x02040000u-0xf23u)return false;
 for(unsigned i=0;i<4;i++)if(!append_change(c,plan,sb1+0x34+i,a[0x34+i],b[0x34+i]))return false;
 if(!append_change(c,plan,XGBA_R32_gPlayerPartyCount,a[0x34],b[0x34]))return false;
 for(unsigned i=0;i<600;i++)if(!append_change(c,plan,sb1+0x38+i,a[0x38+i],b[0x38+i])||!append_change(c,plan,XGBA_R32_gPlayerParty+i,a[0x38+i],b[0x38+i]))return false;
 {
  unsigned sk=rd16(a0+0xf20),lk=c->busRead16(c,sb2+0xf20);
  uint32_t sk32=rd32(a0+0xf20),lk32=c->busRead32(c,sb2+0xf20);
  if((rd32(a+0x290)^sk32)!=(c->busRead32(c,sb1+0x290)^lk32)||
     (rd16(a+0x294)^sk)!=(c->busRead16(c,sb1+0x294)^lk))return false;
  for(unsigned i=0x296;i<0x310;i++)if(c->busRead8(c,sb1+i)!=a[i])return false;
  for(unsigned i=0x430;i<0x464;i+=4)
   if(c->busRead16(c,sb1+i)!=rd16(a+i)||(c->busRead16(c,sb1+i+2)^lk)!=(rd16(a+i+2)^sk))return false;
  for(unsigned i=0;i<14;i++)if(i!=9&&!append_change(c,plan,sb2+i,a0[i],b0[i]))return false;
  if(first&&!append_change(c,plan,sb1+starter,a2[startrel],b2[startrel]))return false;
  if((bag&&!fr_bag_projection(a,b,sk,a2[rel],b2[rel]))||!append_change(c,plan,sb1+flag,a2[rel],b2[rel]))return false;
  for(unsigned k=0;k<sizeof(fr_fields)/sizeof(*fr_fields);k++){
   const struct FrBagField *f=fr_fields+k;
   for(unsigned i=0;i<f->slots;i++){
    unsigned o=f->off+4*i,ai=rd16(a+o),bi=rd16(b+o),aq=rd16(a+o+2)^sk^lk,bq=rd16(b+o+2)^sk^lk;
    if(!append_change(c,plan,sb1+o,(uint8_t)ai,(uint8_t)bi)||!append_change(c,plan,sb1+o+1,(uint8_t)(ai>>8),(uint8_t)(bi>>8))||
       !append_change(c,plan,sb1+o+2,(uint8_t)aq,(uint8_t)bq)||!append_change(c,plan,sb1+o+3,(uint8_t)(aq>>8),(uint8_t)(bq>>8)))return false;
   }
  }
 }
 return plan->n>0;
}
