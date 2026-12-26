/* Synthetic mock bus tests only. No real ROM, save, copyrighted assets, or native gameplay. */
#define main coordinator_main
#include "../integration/mgba/xgba_tardis_coordinator.c"
#undef main
#include "xgba_tardis_ee_r40_live_adapter.h"
static uint8_t ew[0x40000],iw[0x8000],oldf[FLASH],nextf[FLASH],candidate[FLASH];
static unsigned writes=0;
static uint8_t *ptr(uint32_t a){if(a>=0x02000000u&&a<0x02040000u)return ew+a-0x02000000u;if(a>=0x03000000u&&a<0x03008000u)return iw+a-0x03000000u;fail("synthetic bus range");return NULL;}
static uint32_t r8(struct mCore*c,uint32_t a){(void)c;return *ptr(a);}
static uint32_t r16(struct mCore*c,uint32_t a){return r8(c,a)|(r8(c,a+1)<<8);}
static uint32_t r32(struct mCore*c,uint32_t a){return r16(c,a)|(r16(c,a+2)<<16);}
static void w8(struct mCore*c,uint32_t a,uint8_t v){(void)c;*ptr(a)=v;++writes;}
static void put2(uint8_t*p,unsigned n){p[0]=n;p[1]=n>>8;}
static void put4(uint8_t*p,uint32_t n){put2(p,n);put2(p+2,n>>16);}
static void seal_bank(uint8_t *raw,const unsigned *lengths,unsigned bank){
 for(unsigned i=0;i<14;i++){
  uint8_t *p=raw+bank*0xe000u+i*4096u;
  unsigned id=rd16(p+0xff4);
  need(id<14,"synthetic section ID");
  put2(p+0xff6,r40_checksum(p,lengths[id]));
 }
}
static void hashhex(uint8_t*d,const char*h){for(unsigned i=0;i<32;i++){unsigned n=0;need(sscanf(h+2*i,"%2x",&n)==1,"invalid literal");d[i]=n;}}
static void reject(struct World*w,const uint8_t*next,const char*why){struct LivePlan p={0};unsigned before=writes;need(!ee_r40_plan(w,oldf,next,&p),why);need(writes==before,"rejected plan mutated mock RAM");}
static void init_mock(struct mCore *c,struct World *w,const char *hash){
 memset(ew,0,sizeof ew);memset(iw,0,sizeof iw);memset(oldf,0,sizeof oldf);memset(nextf,0,sizeof nextf);writes=0;
 memset(c,0,sizeof *c);c->busRead8=r8;c->busRead16=r16;c->busRead32=r32;c->busWrite8=w8;
 memset(w,0,sizeof *w);w->core=c;hashhex(w->digest,hash);
 for(unsigned id=0;id<14;id++){uint8_t*b=oldf+id*4096;put2(b+0xff4,id);put4(b+0xff8,0x08012025u);put4(b+0xffc,1);}
}
static void hoenn(void){
 struct mCore c;struct World w;init_mock(&c,&w,R40_EE_ROM);
 const uint32_t sb1=0x02004000u,sb2=0x02009000u,pc=0x02010000u;const unsigned sk=0x1234,lk=0x5678;
 uint8_t*s0=oldf,*s1=oldf+4096;s0[0]=0xbb;s0[1]=255;put2(s0+0xac,sk);put2(s1,2);put2(s1+2,17);s1[4]=0;s1[5]=9;
 put4(ptr(0x030066d0u),0x08191119u);put4(ptr(0x030066d4u),0x08193c89u);put4(ptr(0x030051d4u),sb1);put4(ptr(0x030051d0u),sb2);put4(ptr(0x030051d8u),pc);
 const uint32_t obj=0x020015f4u;*ptr(obj+8)=255;*ptr(obj+9)=9;*ptr(obj+10)=0;put2(ptr(obj+16),9);put2(ptr(obj+18),24);
 memcpy(ptr(sb2),s0,14);put2(ptr(sb2+0xac),lk);
 static const unsigned pockets[][2]={{0x560,30},{0x650,16},{0x690,64},{0x790,46}};
 for(unsigned k=0;k<4;k++)for(unsigned i=0;i<pockets[k][1];i++){unsigned off=pockets[k][0]+4*i;put2(s1+off+2,sk);put2(ptr(sb1+off+2),lk);}
 seal_bank(oldf,R40_EE_LENGTHS,0);memcpy(nextf,oldf,FLASH);nextf[0]=0xbc;nextf[10]=0x43;nextf[4096+0x234]=1;nextf[4096+0x238]=0x44;nextf[8192+0x137c-3968]=1;
 put2(nextf+4096+0x560,28);put2(nextf+4096+0x562,1^sk);nextf[5*4096+4]=0x22;seal_bank(nextf,R40_EE_LENGTHS,0);
 /* Deliberately synthetic records: canonical semantic/checksum gate is separate. */
 struct LivePlan p={0};need(ee_r40_plan(&w,oldf,nextf,&p)&&p.n>0&&!writes,"expected bounded mock plan");
 need(apply_plan(&c,&p,true),"apply mock plan");
 need(r8(&c,sb2)==0xbc&&r8(&c,sb2+10)==0x43&&r8(&c,sb1+0x234)==1&&r8(&c,0x02031b54u)==1&&r8(&c,0x02031b64u)==0x44&&r8(&c,pc+4)==0x22&&r16(&c,sb1+0x560)==28&&(r16(&c,sb1+0x562)^lk)==1,"mock readback");need(apply_plan(&c,&p,false),"rollback mock plan");
 memcpy(candidate,nextf,FLASH);candidate[FLASH-1]^=1;reject(&w,candidate,"unreviewed tail accepted");
 memcpy(candidate,nextf,FLASH);candidate[5*4096]^=1;seal_bank(candidate,R40_EE_LENGTHS,0);reject(&w,candidate,"PC header write accepted");
 memcpy(candidate,nextf,FLASH);candidate[9]^=1;seal_bank(candidate,R40_EE_LENGTHS,0);reject(&w,candidate,"identity padding changed");
 memcpy(candidate,nextf,FLASH);candidate[2*4096+0x137c-3968]^=2;seal_bank(candidate,R40_EE_LENGTHS,0);reject(&w,candidate,"story flag changed");
 memcpy(candidate,nextf,FLASH);put2(candidate+4096+0x5d8,3);seal_bank(candidate,R40_EE_LENGTHS,0);reject(&w,candidate,"local key pocket changed");
 w.digest[0]^=1;reject(&w,nextf,"wrong candidate accepted");w.digest[0]^=1;
 *ptr(pc+4)=1;reject(&w,nextf,"stale PC accepted");*ptr(pc+4)=0;
 put2(ptr(sb1+0x562),0);reject(&w,nextf,"stale encrypted bag accepted");put2(ptr(sb1+0x562),lk);
 *ptr(0x02031b64u)=1;reject(&w,nextf,"stale party mirror accepted");*ptr(0x02031b64u)=0;
 *ptr(obj+16)=8;reject(&w,nextf,"wrong live position accepted");*ptr(obj+16)=9;
 memcpy(candidate,nextf,FLASH);candidate[4096+0xff6]^=1;reject(&w,candidate,"bad projected checksum accepted");
 oldf[0xff6]^=1;reject(&w,nextf,"bad prior checksum accepted");oldf[0xff6]^=1;
 memcpy(candidate,nextf,FLASH);memcpy(candidate+0xe000u,candidate,0xe000u);reject(&w,candidate,"same-generation twin banks accepted");
 memcpy(candidate,nextf,FLASH);memcpy(candidate+0xe000u,candidate,4096);put4(candidate+0xe000u+0xffc,2);reject(&w,candidate,"newer incomplete generation accepted");
 memcpy(candidate,nextf,FLASH);memcpy(candidate+0xe000u,candidate,0xe000u);
 for(unsigned i=0;i<14;i++)put4(candidate+0xe000u+i*4096u+0xffc,2);
 size_t bank[14];unsigned bankgen=0;need(r40_select_bank(candidate,R40_EE_LENGTHS,bank,&bankgen)&&bankgen==2&&bank[0]==0xe000u,"valid newer bank selection");
 reject(&w,candidate,"projection changed active bank/generation");
 w.entered=true;reject(&w,nextf,"revisit identity rewrite accepted");
 puts("PASS ROM-free synthetic Hoenn live plan, apply/rollback, identity/bag/party/PC/geometry/foreign mutation refusals");
}
static void reject_home(struct World*w,const uint8_t*next,const char*why){struct LivePlan p={0};unsigned before=writes;need(!r40_home_plan(w,oldf,next,&p),why);need(writes==before,"rejected home plan mutated mock RAM");}
static uint8_t *logical(uint8_t *flash,unsigned z){return flash+(1+z/3968)*4096+z%3968;}
static void johto(void){
 struct mCore c;struct World w;init_mock(&c,&w,HNS_WALK_ROM);
 const uint32_t sb1=0x02004000u,sb2=0x02009000u;const unsigned sk=0x1234,lk=0x5678;
 oldf[0]=0xbb;oldf[1]=255;put2(oldf+0xac,sk);put4(ptr(0x030041d8u),sb1);put4(ptr(0x030041d4u),sb2);memcpy(ptr(sb2),oldf,14);put2(ptr(sb2+0xac),lk);
 static const unsigned fields[][2]={{0x564,236},{0xa04,39},{0xaa0,160},{0xd20,66},{0xe28,92}};
 for(unsigned k=0;k<5;k++)for(unsigned i=0;i<fields[k][1];i++){unsigned z=fields[k][0]+4*i;put2(logical(oldf,z+2),sk);put2(ptr(sb1+z+2),lk);}
 *logical(oldf,0x238)=1;*ptr(sb1+0x238)=1;*ptr(0x020342a4u)=1;
 seal_bank(oldf,R40_HNS_LENGTHS,0);memcpy(nextf,oldf,FLASH);*logical(nextf,0x23c)=0x35;
 for(unsigned k=0;k<5;k++){unsigned z=fields[k][0]+4*(fields[k][1]-1);put2(logical(nextf,z),k+1);put2(logical(nextf,z+2),(k+2)^sk);}
 seal_bank(nextf,R40_HNS_LENGTHS,0);struct LivePlan p={0};need(r40_home_plan(&w,oldf,nextf,&p)&&p.n>0&&!writes,"home mock plan refused");
 need(apply_plan(&c,&p,true),"home apply refused");
 need(r8(&c,sb1+0x23c)==0x35&&r8(&c,0x02034764u)==0x35,"home party mirror");
 for(unsigned k=0;k<5;k++){unsigned z=fields[k][0]+4*(fields[k][1]-1);need(r16(&c,sb1+z)==k+1&&(r16(&c,sb1+z+2)^lk)==k+2,"home bag readback");}
 need(apply_plan(&c,&p,false),"home rollback refused");
 memcpy(candidate,nextf,FLASH);candidate[5*4096+4]^=1;seal_bank(candidate,R40_HNS_LENGTHS,0);reject_home(&w,candidate,"home PC changes must not pass");
 memcpy(candidate,nextf,FLASH);candidate[0]^=1;seal_bank(candidate,R40_HNS_LENGTHS,0);reject_home(&w,candidate,"home identity changes must not pass");
 memcpy(candidate,nextf,FLASH);candidate[FLASH-1]^=1;reject_home(&w,candidate,"home tail mutation accepted");
 *ptr(0x02034764u)=1;reject_home(&w,nextf,"home party stale accepted");*ptr(0x02034764u)=0;
 put2(ptr(sb1+0xe28+91*4+2),0);reject_home(&w,nextf,"home stale medicine key accepted");put2(ptr(sb1+0xe28+91*4+2),lk);
 memcpy(candidate,nextf,FLASH);candidate[2*4096+0xff6]^=1;reject_home(&w,candidate,"home section checksum accepted");
 puts("PASS unique checksummed bank selection and native-planner stale/checksum refusals");
 puts("PASS ROM-free synthetic Johto live party plus five bags (including section split), rollback and PC/identity/stale mutation refusals");
}
int main(void){hoenn();johto();return 0;}
