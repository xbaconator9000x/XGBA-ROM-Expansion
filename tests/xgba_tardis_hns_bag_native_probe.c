/* Developer-only actual native H&S RAM/Flash projection witness.
 * Inputs: authorized exact original ROM, diagnostic-seeded old and
 * projected new Flash. This is not a TARDIS trip or natural item use. */
#define main coordinator_main
#include "../integration/mgba/xgba_tardis_coordinator.c"
#undef main
int main(int argc,char **argv){
 if(argc!=4)return 2;
 mLogSetDefaultLogger(&logger);
 struct World w={0};w.rom=input(argv[1],32u<<20);w.flash=input(argv[2],FLASH);w.flash_size=FLASH;
 XgbaProviderSha256(w.rom,32u<<20,w.digest);char hx[65];hex(w.digest,hx);
 need(!strcmp(hx,"cdfb9e1f83f72c05cb47af40fdf5635567b1973bcb759e070ad0971f67a49191"),"wrong donor");
 uint8_t *next=input(argv[3],FLASH);mount(&w,7);
 hidden_frames(&w,0,1180);hidden_frames(&w,8,1);hidden_frames(&w,0,60);
 hidden_frames(&w,1,1);hidden_frames(&w,0,120);hidden_frames(&w,1,1);hidden_frames(&w,0,180);
 struct mCore *c=w.core;void *live=NULL;
 need(c->savedataClone(c,&live)==FLASH&&live&&!memcmp(live,w.flash,FLASH),"cold Flash mismatch");
 struct LivePlan plan={0};
 need(hns_party_plan(&w,w.flash,next,&plan)&&plan.n>0,"native live plan rejected");
 printf("native H&S SB2 pointer %08x, planned %zu changes\n",c->busRead32(c,0x030041d4u),plan.n);
 need(c->savedataRestore(c,next,FLASH,true)&&apply_plan(c,&plan,true),"apply failed");
 void *after=NULL;need(c->savedataClone(c,&after)==FLASH&&after&&!memcmp(after,next,FLASH),"projected Flash mismatch");free(after);
 need(c->savedataRestore(c,live,FLASH,true)&&apply_plan(c,&plan,false),"rollback failed");
 need(c->savedataClone(c,&after)==FLASH&&after&&!memcmp(after,live,FLASH),"rollback Flash mismatch");free(after);
 /* Reject a stale live pocket byte before any Flash mutation. */
 uint32_t sb1=c->busRead32(c,0x030041d8u);uint8_t old=c->busRead8(c,sb1+0x564+2);
 c->busWrite8(c,sb1+0x564+2,old^1);struct LivePlan refused={0};
 need(!hns_party_plan(&w,w.flash,next,&refused),"stale live byte accepted");c->busWrite8(c,sb1+0x564+2,old);
 free(live);free(next);puts("PASS native H&S scoped live plan exact projection/rollback and stale RAM rejection");
 return 0;
}
