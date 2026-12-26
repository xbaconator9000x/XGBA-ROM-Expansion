/* ROM-free proof of the actual coordinator's extended exact Odyssey planner. */
#define main coordinator_main
#include "../integration/mgba/xgba_tardis_coordinator.c"
#undef main
static uint8_t ew[0x40000],iw[0x8000],before[FLASH],after[FLASH],bad[FLASH];
static unsigned writes;
static uint8_t *ptr(uint32_t a){if(a>=0x02000000u&&a<0x02040000u)return ew+a-0x02000000u;if(a>=0x03000000u&&a<0x03008000u)return iw+a-0x03000000u;fail("mock address");return NULL;}
static uint32_t br8(struct mCore*c,uint32_t a){(void)c;return *ptr(a);}
static uint32_t br32(struct mCore*c,uint32_t a){return br8(c,a)|br8(c,a+1)<<8|br8(c,a+2)<<16|br8(c,a+3)<<24;}
static void bw8(struct mCore*c,uint32_t a,uint8_t n){(void)c;*ptr(a)=n;++writes;}
static void put2(uint8_t*p,unsigned n){p[0]=n;p[1]=n>>8;}
static void put4(uint8_t*p,unsigned n){put2(p,n);put2(p+2,n>>16);}
static void seal(uint8_t*f,unsigned bank){for(unsigned i=0;i<14;i++){uint8_t*q=f+bank*0xe000u+i*4096u;put2(q+0xff6,od_live_checksum(q,od_live_lengths[rd16(q+0xff4)]));}}
static void reject(struct World*w,const uint8_t*next,const char*why){struct LivePlan p={0};unsigned n=writes;need(!od_party_plan(w,before,next,&p)&&n==writes,why);}
static uint8_t *box(uint8_t*f,unsigned n){return f+(5+n/4080)*4096+n%4080;}
int main(void){
 struct mCore c={.busRead8=br8,.busRead32=br32,.busWrite8=bw8};struct World w={.core=&c};
 for(unsigned i=0;i<32;i++){unsigned v=0;need(sscanf(OD_NATURAL_WALK_ROM+2*i,"%2x",&v)==1,"pin");w.digest[i]=v;}
 unsigned sb1=0x02004000,sb2=0x02009000,pc=0x02010000;
 put4(ptr(0x03005008),sb1);put4(ptr(0x0300500c),sb2);put4(ptr(0x03005010),pc);
 for(unsigned i=0;i<14;i++){uint8_t*p=before+i*4096;put2(p+0xff4,i);put4(p+0xff8,0x08012025u);put4(p+0xffc,6);}
 before[0]=0xbb;before[1]=255;uint8_t*b1=before+4096;put2(b1,14);put2(b1+2,15);b1[4]=3;b1[5]=7;put4(b1+0x34,2);
 put2(b1+0x38+32,353);put2(b1+0x38+100+32,354);b1[0x38]=8;b1[0x38+100]=9;
 memcpy(ptr(sb2),before,14);memcpy(ptr(sb1+0x34),b1+0x34,604);*ptr(0x02024029)=2;memcpy(ptr(0x02024284),b1+0x38,600);
 seal(before,0);memcpy(after,before,FLASH);after[0]=0xbc;after[10]=0x64;after[4096+0x34]=3;after[4096+0x38+200]=99;
 *box(after,4)=0x31;*box(after,4079)=0x32;*box(after,4080)=0x33;*box(after,33603)=0x34;seal(after,0);
 struct LivePlan p={0};need(od_party_plan(&w,before,after,&p)&&p.n&&!writes,"exact first arrival plan");
 need(apply_plan(&c,&p,true)&&*ptr(sb2)==0xbc&&*ptr(sb1+0x34)==3&&*ptr(0x02024029)==3&&*ptr(0x02024284+200)==99&&*ptr(pc+4)==0x31&&*ptr(pc+4079)==0x32&&*ptr(pc+4080)==0x33&&*ptr(pc+33603)==0x34,"full PC+party readback");
 need(apply_plan(&c,&p,false),"rollback");
 memcpy(bad,after,FLASH);*box(bad,0)=1;seal(bad,0);reject(&w,bad,"storage header changed");
 memcpy(bad,after,FLASH);*box(bad,33604)=1;seal(bad,0);reject(&w,bad,"storage metadata changed");
 memcpy(bad,after,FLASH);bad[4096+0x700]=1;seal(bad,0);reject(&w,bad,"local bag changed");
 memcpy(bad,after,FLASH);bad[FLASH-1]=1;reject(&w,bad,"unrelated Flash changed");
 memcpy(bad,after,FLASH);bad[4096+0xff6]^=1;reject(&w,bad,"bad checksum");
 memcpy(bad,after,FLASH);memcpy(bad+0xe000,bad,0xe000);reject(&w,bad,"equal generation twins");
 memcpy(bad,after,FLASH);memcpy(bad+0xe000,bad,4096);put4(bad+0xe000+0xffc,7);reject(&w,bad,"newer incomplete bank");
 memcpy(bad,after,FLASH);bad[8]=1;seal(bad,0);reject(&w,bad,"avatar rewrite");
 *ptr(pc+4079)=1;reject(&w,after,"stale PC");*ptr(pc+4079)=0;
 *ptr(0x02024284)=0;reject(&w,after,"stale native party");*ptr(0x02024284)=8;
 w.digest[0]^=1;reject(&w,after,"wrong ROM pin");w.digest[0]^=1;
 w.entered=true;reject(&w,after,"revisit identity rewrite");
 memcpy(bad,after,FLASH);memcpy(bad,before,14);seal(bad,0);struct LivePlan revisit={0};need(od_party_plan(&w,before,bad,&revisit)&&revisit.n,"revisit native PC/party delta");
 puts("PASS Odyssey actual coordinator planner: full PC and boundary/last card, native party mirrors, rollback, exact revision, stale RAM, checksum/generation, metadata, regional bag and revisit identity guards");return 0;
}
