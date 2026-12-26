/* Actual same-mounted FireRed projection/rollback witness using a native
 * initial save and a diagnostic bag projection, not a TARDIS trip. */
#define main coordinator_main
#include "../integration/mgba/xgba_tardis_coordinator.c"
#undef main
int main(int argc,char **argv){
 if(argc!=4)return 2;
 mLogSetDefaultLogger(&logger);
 struct World w={0};w.rom=input(argv[1],16u<<20);w.flash=input(argv[2],FLASH);w.flash_size=FLASH;
 XgbaProviderSha256(w.rom,16u<<20,w.digest);char hx[65];hex(w.digest,hx);
 need(!strcmp(hx,"3d0c79f1627022e18765766f6cb5ea067f6b5bf7dca115552189ad65a5c3a8ac"),"wrong FireRed donor");
 uint8_t *next=input(argv[3],FLASH);mount(&w,1);
 hidden_frames(&w,0,200);hidden_frames(&w,8,1);hidden_frames(&w,0,300);
 hidden_frames(&w,8,1);hidden_frames(&w,0,100);hidden_frames(&w,8,1);hidden_frames(&w,0,100);
 hidden_frames(&w,1,1);hidden_frames(&w,0,160);
 struct mCore *c=w.core;void *live=NULL;
 need(c->savedataClone(c,&live)==FLASH&&live&&!memcmp(live,w.flash,FLASH),"cold Flash mismatch");
 struct LivePlan plan={0};
 need(fr_party_bag_plan(&w,w.flash,next,&plan)&&plan.n>0,"native FR Bag plan rejected");
 uint32_t sb1=c->busRead32(c,0x03005008u),sb2=c->busRead32(c,0x0300500cu);
 unsigned key=c->busRead16(c,sb2+0xf20),flag=0xee0+0x847/8;
 printf("native FR live Bag projection planned %zu bytes\n",plan.n);
 need(c->savedataRestore(c,next,FLASH,true)&&apply_plan(c,&plan,true),"apply failed");
 need(c->busRead16(c,sb2+0xf20)==key&&(c->busRead8(c,sb1+flag)&0x80),"native key or flag shifted");
 void *after=NULL;need(c->savedataClone(c,&after)==FLASH&&after&&!memcmp(after,next,FLASH),"projected Flash mismatch");free(after);
 need(c->savedataRestore(c,live,FLASH,true)&&apply_plan(c,&plan,false),"rollback failed");
 need(c->savedataClone(c,&after)==FLASH&&after&&!memcmp(after,live,FLASH),"rollback Flash mismatch");free(after);
 uint8_t old=c->busRead8(c,sb1+0x54e);c->busWrite8(c,sb1+0x54e,old^1);struct LivePlan refused={0};
 need(!fr_party_bag_plan(&w,w.flash,next,&refused),"stale live Berry pocket byte accepted");c->busWrite8(c,sb1+0x54e,old);
 need(c->savedataClone(c,&after)==FLASH&&after&&!memcmp(after,live,FLASH),"refused plan mutated Flash");free(after);
 free(live);free(next);
 puts("PASS native FR exact apply/rollback, live key retained, native flag and stale RAM rejection");
 return 0;
}
