/* Exact donor, same-mounted first-arrival projection and rollback.
 * Diagnostic fixture only: no route, warp, replacement map or new gameplay. */
#define main coordinator_main
#include "../integration/mgba/xgba_tardis_coordinator.c"
#undef main
static void capture(struct World *w,const char *dir,const char *name){
 char path[512];need(snprintf(path,sizeof(path),"%s/%s.ppm",dir,name)<(int)sizeof(path),"capture path");
 FILE *f=fopen(path,"wbx");need(f!=NULL,"private capture");
 fprintf(f,"P6\n%d %d\n255\n",W,H);
 for(unsigned i=0;i<W*H;i++){unsigned char c[3];rgb(w->lcd[i],c);need(fwrite(c,1,3,f)==3,"private pixels");}
 need(!fclose(f),"private capture close");
}
int main(int argc,char **argv){
 if(argc!=5)return 2;
 mLogSetDefaultLogger(&logger);
 struct World w={0};w.rom=input(argv[1],16u<<20);w.flash=input(argv[2],FLASH);w.flash_size=FLASH;
 XgbaProviderSha256(w.rom,16u<<20,w.digest);char hx[65];hex(w.digest,hx);
 need(!strcmp(hx,"3d0c79f1627022e18765766f6cb5ea067f6b5bf7dca115552189ad65a5c3a8ac"),"wrong FireRed donor");
 uint8_t *next=input(argv[3],FLASH);mount(&w,1);
 hidden_frames(&w,0,200);hidden_frames(&w,8,1);hidden_frames(&w,0,300);
 hidden_frames(&w,8,1);hidden_frames(&w,0,100);hidden_frames(&w,8,1);hidden_frames(&w,0,100);
 hidden_frames(&w,1,1);hidden_frames(&w,0,160);
 hidden_frames(&w,1,1);hidden_frames(&w,0,360);
 hidden_frames(&w,1,1);hidden_frames(&w,0,400);
 struct mCore *c=w.core;void *live=NULL,*after=NULL;
 capture(&w,argv[4],"before");printf("before callback %08x/%08x\n",c->busRead32(c,UB_CB1),c->busRead32(c,UB_CB2));
 need(c->busRead32(c,UB_CB1)==UB_FIELD_CB1&&c->busRead32(c,UB_CB2)==UB_FIELD_CB2,"native field not ready");
 need(c->savedataClone(c,&live)==FLASH&&live&&!memcmp(live,w.flash,FLASH),"cold Flash mismatch");
 const uint8_t *a0=native_section(w.flash,0,0x08012025u),*b0=native_section(next,0,0x08012025u);
 const uint8_t *a=native_section(w.flash,1,0x08012025u),*b=native_section(next,1,0x08012025u);
 need(a0&&b0&&a&&b&&memcmp(a0,b0,8)&&memcmp(a0+10,b0+10,4)&&!rd32(a+0x34)&&rd32(b+0x34)==1,"wrong first-arrival witness");
 uint32_t sb1=c->busRead32(c,0x03005008u),sb2=c->busRead32(c,0x0300500cu);unsigned flag=0xee0+0x828/8,key=c->busRead16(c,sb2+0xf20);
 struct LivePlan plan={0},refused={0};
 w.entered=true;need(!fr_party_bag_plan(&w,w.flash,next,&refused),"already entered accepted");w.entered=false;
 uint8_t saved=c->busRead8(c,sb2+10);c->busWrite8(c,sb2+10,saved^1);
 refused.n=0;need(!fr_party_bag_plan(&w,w.flash,next,&refused),"stale native identity accepted");c->busWrite8(c,sb2+10,saved);
 size_t off=b0-next;next[off+8]^=1;refused.n=0;
 need(!fr_party_bag_plan(&w,w.flash,next,&refused),"changed gender accepted");next[off+8]^=1;
 const uint8_t *b2=native_section(next,2,0x08012025u);need(b2!=NULL,"no candidate flag sector");
 size_t fbyte=b2-next+flag-3968;next[fbyte]^=2;refused.n=0;
 need(!fr_party_bag_plan(&w,w.flash,next,&refused),"unrelated story flag accepted");next[fbyte]^=2;
 need(c->savedataClone(c,&after)==FLASH&&after&&!memcmp(after,live,FLASH),"negative probe mutated Flash");free(after);
 need(fr_party_bag_plan(&w,w.flash,next,&plan)&&plan.n>0,"native FR first plan rejected");
 need(c->savedataRestore(c,next,FLASH,true)&&apply_plan(c,&plan,true),"apply failed");
 for(unsigned i=0;i<14;i++)need(c->busRead8(c,sb2+i)==b0[i],"live identity differs");
 need(c->busRead16(c,sb2+0xf20)==key&&(c->busRead8(c,sb1+flag)&1)&&c->busRead8(c,0x02024029u)==1,"native flag/count/key differs");
 need(c->savedataClone(c,&after)==FLASH&&after&&!memcmp(after,next,FLASH),"projected Flash mismatch");free(after);
 hidden_frames(&w,8,1);hidden_frames(&w,0,60);capture(&w,argv[4],"first-menu");
 hidden_frames(&w,1,1);hidden_frames(&w,0,90);capture(&w,argv[4],"first-party");
 hidden_frames(&w,2,1);hidden_frames(&w,0,120);hidden_frames(&w,2,1);hidden_frames(&w,0,60);
 need(c->savedataRestore(c,live,FLASH,true)&&apply_plan(c,&plan,false),"rollback failed");
 need(c->savedataClone(c,&after)==FLASH&&after&&!memcmp(after,live,FLASH),"rollback Flash mismatch");free(after);
 printf("PASS native FR same-mounted first identity/party/flag, %zu live bytes, exact Flash apply/rollback and strict rejection\n",plan.n);
 free(live);free(next);
 return 0;
}
