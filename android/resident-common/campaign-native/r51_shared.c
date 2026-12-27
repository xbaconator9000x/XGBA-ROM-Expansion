#include "r51_shared.h"
#include <stdlib.h>
#include <string.h>
extern void XgbaProviderSha256(const uint8_t*,size_t,uint8_t[32]);
/* These are the exact prior R51 native save receipts, not generic ROM support. */
#define H_START "e33d4183d4f20025ace6536b301972d538c8c34be90794315ff7ab0a557f8e3a"
#define F_START "4cdb8445ca1fed5639f5d7ad65795c5fff1867b5d69d35747f4e7a5b5e9fe116"
#define F_PROJECT "021a2b121b474d013c01f8d68a43381fa8d1275a93362df7bc0f20b3b1e51cc1"
#define F_SAVED "88749bdcf68b5b6751b999e23acfa8eb337b2566436fe4a9a0aecb7d7ccc73d3"
#define H_RETURN "def3705ba51d3b166d251a0d3863cf5e74eee270091f2b2c680638750e5e8cfd"
static const unsigned h_layout[14]={3892,3968,3968,3968,3856,3968,3968,3968,3968,3968,3968,3968,3968,2400};
static const unsigned f_layout[14]={3876,3968,3968,3968,3816,3968,3968,3968,3968,3968,3968,3968,3968,2000};
static unsigned r16(const uint8_t*p){return p[0]|(unsigned)p[1]<<8;}
static uint32_t r32(const uint8_t*p){return r16(p)|(uint32_t)r16(p+2)<<16;}
static void w16(uint8_t*p,unsigned v){p[0]=(uint8_t)v;p[1]=(uint8_t)(v>>8);}
static void w32(uint8_t*p,uint32_t v){w16(p,v);w16(p+2,v>>16);}
static unsigned crc(const uint8_t*p,unsigned n){uint32_t total=0;for(unsigned i=0;i<n;i+=4)total+=r32(p+i);return (total+(total>>16))&65535;}
static bool pinned(const uint8_t*b,size_t n,const char*hex){
 uint8_t d[32];static const char digits[]="0123456789abcdef";XgbaProviderSha256(b,n,d);
 for(unsigned i=0;i<32;i++)if(hex[i*2]!=digits[d[i]>>4]||hex[i*2+1]!=digits[d[i]&15])return false;
 return true;
}
struct Bank{unsigned section[14];uint32_t generation;};
static bool bank(const uint8_t*b,const unsigned*layout,struct Bank*out){
 unsigned good=0;uint32_t observed=0;struct Bank result={0};
 for(unsigned start=0;start<0x1c000;start+=0xe000){
  struct Bank cur={0};unsigned mask=0;bool ok=true,first=true;
  for(unsigned at=start;at<start+0xe000;at+=4096){
   const uint8_t*p=b+at;unsigned sid=r16(p+0xff4);uint32_t g=r32(p+0xffc);
   if(r32(p+0xff8)!=0x08012025u||sid>=14){ok=false;continue;}
   if(g>observed)observed=g;
   if(mask&(1u<<sid)||r16(p+0xff6)!=crc(p,layout[sid]))ok=false;
   if(first){cur.generation=g;first=false;}else if(g!=cur.generation)ok=false;
   cur.section[sid]=at;mask|=1u<<sid;
  }
  if(ok&&mask==0x3fff){if(good&&cur.generation==result.generation)return false;if(!good||cur.generation>result.generation)result=cur;good++;}
 }
 if(!good||observed>result.generation)return false;
 *out=result;return true;
}
static void reseal(uint8_t*b,const struct Bank*s,const unsigned*layout,unsigned i){uint8_t*p=b+s->section[i];w16(p+0xff6,crc(p,layout[i]));}
static unsigned monsum(const uint8_t*blocks){unsigned n=0;for(unsigned i=0;i<48;i+=2)n+=r16(blocks+i);return n&65535;}
/* Factoradic order of original GAEM list, same as reviewed Python codec. */
static void order(uint32_t pid,unsigned dst[4]){
 unsigned available[4]={0,1,2,3},n=pid%24;const unsigned f[4]={6,2,1,1};
 for(unsigned i=0;i<4;i++){unsigned pos=n/f[i];n%=f[i];dst[i]=available[pos];for(unsigned j=pos;j+1<4-i;j++)available[j]=available[j+1];}
}
static bool unpack(const uint8_t*r,uint8_t q[48]){
 unsigned p[4];order(r32(r),p);uint32_t key=r32(r)^r32(r+4);
 for(unsigned i=0;i<4;i++)for(unsigned j=0;j<12;j+=4)w32(q+12*p[i]+j,r32(r+32+12*i+j)^key);
 return r[19]==2&&r[18]==2&&monsum(q)==r16(r+28);
}
static void pack(uint8_t*r,const uint8_t q[48]){
 unsigned p[4];order(r32(r),p);uint32_t key=r32(r)^r32(r+4);w16(r+28,monsum(q));
 for(unsigned i=0;i<4;i++)for(unsigned j=0;j<12;j+=4)w32(r+32+12*i+j,r32(q+12*p[i]+j)^key);
}
static bool project(const uint8_t*hmon,uint8_t*fmon){
 uint8_t q[48];if(!unpack(hmon,q)|| (r16(q)&2047)!=155||r16(q+2)||q[37]!=63||r16(q+10)&0xc000u||r32(q+40)>>30||r16(hmon+86)>r16(hmon+88)||r16(hmon+30)!=(r16(hmon+88)-r16(hmon+86)))return false;
 memcpy(fmon,hmon,100);w16(fmon+30,0);w16(q,155);w16(q+2,0);w32(q+4,r32(q+4)&0x1fffff);w16(q+10,0);
 q[37]=197;w16(q+38,(r16(q+38)&0x87ff)|(4u<<11));w32(q+40,r32(q+40)&0x3fffffff);w32(q+44,r32(q+44)&0x87ffffff);pack(fmon,q);return true;
}
static bool trainer_equal(const uint8_t*a,const uint8_t*b){return !memcmp(a,b,9)&&!memcmp(a+10,b+10,4);}
static bool empty_party(const uint8_t*b,unsigned at,unsigned start){for(unsigned i=start;i<6;i++)if(b[at+100*i+19]&7)return false;return true;}
static bool fr_potions(const uint8_t*b,const struct Bank*s,unsigned qty){
 unsigned key=r16(b+s->section[0]+0xf20);const uint8_t*p=b+s->section[1]+0x310;
 for(unsigned i=0;i<42;i++)if(r16(p+4*i)!=(qty&&i==0?13u:0u)||(r16(p+4*i+2)^key)!=(i==0?qty:0u))return false;
 return true;
}
static bool h_potion(const uint8_t*b,const struct Bank*s,unsigned qty){const uint8_t*p=b+s->section[1]+0xe28;unsigned k=r16(b+s->section[0]+0xac);return r16(p)==(qty?28u:0u)&&(r16(p+2)^k)==qty;}
static void ledger_make(uint8_t*l,unsigned owner,unsigned potion,unsigned gen,const uint8_t*mon,const uint8_t*h,const uint8_t*f){
 memset(l,0,R51_LEDGER);memcpy(l,"XGR1",4);l[4]=1;l[5]=(uint8_t)owner;l[6]=(uint8_t)potion;w32(l+8,gen);memcpy(l+12,mon,100);
 XgbaProviderSha256(h,R51_FLASH,l+112);XgbaProviderSha256(f,R51_FLASH,l+144);XgbaProviderSha256(l,176,l+176);
}
static bool ledger_match(const uint8_t*l,unsigned owner,unsigned potion,unsigned gen,const uint8_t*m,const uint8_t*h,const uint8_t*f){uint8_t expected[R51_LEDGER];ledger_make(expected,owner,potion,gen,m,h,f);return !memcmp(l,expected,R51_LEDGER);}
static bool stage(unsigned step,const uint8_t*h,const uint8_t*f,const uint8_t*a,const uint8_t*l,uint8_t*out){
 struct Bank hb,fb,ab;uint8_t*p=out,*q=out+R51_FLASH,*nl=out+2*R51_FLASH;uint8_t projected[100];
 if(!pinned(h,R51_FLASH,H_START)||!bank(h,h_layout,&hb)||hb.generation!=6||!bank(f,f_layout,&fb))return false;
 unsigned hs=hb.section[1],hz=hb.section[0],fs=fb.section[1],fz=fb.section[0];const uint8_t*mon=h+hs+0x23c;
 if(r32(h+hs)!=5||h[hs+0x238]!=1||!empty_party(h,hs+0x23c,1)||!h_potion(h,&hb,1)||r16(mon+86)!=14||r16(mon+88)!=20||!project(mon,projected))return false;
 memcpy(p,h,R51_FLASH);memcpy(q,f,R51_FLASH);
 if(step<=1){
  if(!pinned(f,R51_FLASH,F_START)||fb.generation!=1||f[fs+0x34]||!empty_party(f,fs+0x38,0)||!fr_potions(f,&fb,0))return false;
  if(step==0){ledger_make(nl,7,1,1,mon,h,f);return true;}
  if(!ledger_match(l,7,1,1,mon,h,f))return false;
  memcpy(q+fz,h+hz,9);memcpy(q+fz+10,h+hz+10,4);q[fs+0x34]=1;memset(q+fs+0x38,0,600);memcpy(q+fs+0x38,projected,100);
  unsigned flag=0xee0+0x828/8;unsigned sid=1+flag/3968;q[fb.section[sid]+flag%3968]|=1u<<(0x828%8);
  w16(q+fs+0x310,13);w16(q+fs+0x312,1^r16(q+fz+0xf20));reseal(q,&fb,f_layout,0);reseal(q,&fb,f_layout,1);reseal(q,&fb,f_layout,sid);
  if(!pinned(q,R51_FLASH,F_PROJECT)||!trainer_equal(q+fz,h+hz)||!fr_potions(q,&fb,1))return false;
  ledger_make(nl,1,1,2,mon,p,q);return true;
 }
 if(step!=2||!pinned(f,R51_FLASH,F_PROJECT)||!ledger_match(l,1,1,2,mon,h,f)||!pinned(a,R51_FLASH,F_SAVED)||!bank(a,f_layout,&ab)||ab.generation!=2||!fr_potions(a,&ab,0))return false;
 const uint8_t*actual=a+ab.section[1]+0x38;
 if(a[ab.section[1]+0x34]!=1||!empty_party(a,ab.section[1]+0x38,1)||!trainer_equal(a+ab.section[0],h+hz)||memcmp(actual,projected,86)||memcmp(actual+88,projected+88,12)||r16(actual+86)!=20)return false;
 uint8_t*recovered=p+hs+0x23c;w16(recovered+30,0);memcpy(recovered+80,actual+80,20);memset(recovered+100,0,500);w16(p+hs+0xe28,0);w16(p+hs+0xe2a,r16(p+hz+0xac));reseal(p,&hb,h_layout,1);
 memcpy(q,a,R51_FLASH);
 if(!h_potion(p,&hb,0)||!pinned(p,R51_FLASH,H_RETURN))return false;
 ledger_make(nl,7,0,3,recovered,p,q);return true;
}
bool xgba_r51_shared(unsigned step,const uint8_t*h,size_t hn,const uint8_t*f,size_t fn,const uint8_t*a,size_t an,const uint8_t*l,size_t ln,uint8_t*out,size_t on){
 if(step>2||!h||!f||!out||hn!=R51_FLASH||fn!=R51_FLASH||on!=R51_RESULT||(step?(!l||ln!=R51_LEDGER):ln!=0)||(step==2?(!a||an!=R51_FLASH):an!=0))return false;
 uint8_t*staged=malloc(R51_RESULT);if(!staged)return false;bool ok=stage(step,h,f,a,l,staged);if(ok)memcpy(out,staged,R51_RESULT);free(staged);return ok;
}
