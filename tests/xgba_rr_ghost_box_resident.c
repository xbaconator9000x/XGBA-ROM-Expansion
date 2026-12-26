/* Exact settled private RR -> Ghost native boxed transfer. */
#define XGBA_TOWN_EMBEDDED
#include "xgba_rr_resident_town_probe.c"
#define PC_SIZE 33744
static void boxed_log(struct mLogger*log,int cat,enum mLogLevel level,const char*fmt,va_list args){(void)log;(void)cat;if(level&mLOG_FATAL){vfprintf(stderr,fmt,args);fputc('\n',stderr);fail("native core fatal; no boxed transaction");}}
static struct mLogger boxed_logger={.log=boxed_log};
static bool pc_payload(const uint8_t *f,bool rr,uint8_t *out){
 unsigned off=0;for(unsigned k=5;k<14;k++){const uint8_t *p=native_section(f,k,0x08012025u);unsigned n=k==13?(rr?1104:2000):(rr?4080:3968);if(!p||n>PC_SIZE-off)return false;memcpy(out+off,p,n);off+=n;}return off==PC_SIZE;
}
static uint32_t storage_ptr(struct mCore*c){uint32_t p=c->busRead32(c,0x03005010);need(p>=0x02000000&&p<=0x02040000-PC_SIZE,"native PC pointer bounds");return p;}
static void taps(struct World*w,unsigned k,unsigned n){for(unsigned i=0;i<n;i++){hidden_frames(w,k,1);hidden_frames(w,0,24);}}
static bool extension_ok(struct World*w,const uint8_t*flash){for(unsigned k=0;k<2;k++){unsigned o=(30+k)*4096,addr=k?0x0203d028u:0x0203c038u;for(unsigned j=4080;j<4096;j++)if(flash[o+j])return false;if(!memeq(w->core,addr,flash+o,4080))return false;}return true;}
static void prewarm_ghost_box(struct World*w){
 hidden_frames(w,0,300);hidden_frames(w,8,1);hidden_frames(w,0,30);taps(w,1,1);hidden_frames(w,0,180);taps(w,1,8);hidden_frames(w,0,600);taps(w,1,12);hidden_frames(w,0,600);taps(w,2,6);hidden_frames(w,0,100);hidden_frames(w,128,96);hidden_frames(w,0,180);hidden_frames(w,16,64);hidden_frames(w,0,30);
 struct mCore*c=w->core;uint32_t sb=c->busRead32(c,0x03005008);need(c->busRead32(c,0x02036dfc)==0x082dd4c0&&c->busRead16(c,sb)==25&&c->busRead16(c,sb+2)==14,"native Ghost prewarm Pallet");
 const uint8_t*p=native_section(w->flash,1,0x08012025u);uint8_t st[PC_SIZE];need(p&&rd32(p+0x34)==2&&c->busRead8(c,0x02024029)==2&&memeq(c,0x02024284,p+0x38,600)&&memeq(c,sb+0x38,p+0x38,600)&&pc_payload(w->flash,false,st)&&memeq(c,storage_ptr(c),st,PC_SIZE)&&flash_eq(w,w->flash),"native Ghost prewarm prior ownership drift");
 w->device.tardis_walk_enabled=1;w->device.tardis_walk_phase=1;hidden_frames(w,64,8);hidden_frames(w,0,40);hidden_frames(w,1,8);hidden_frames(w,0,120);need(w->device.tardis_inside,"native Ghost destination boarding");puts("PASS Ghost dormant original two cards and empty storage");
}
static void boxed_apply(struct World*r,struct World*g,const uint8_t*depart,const uint8_t*next){
 struct mCore*s=r->core,*d=g->core;const uint8_t*a=native_section(r->flash,1,0x08012025u),*b=native_section(g->flash,1,0x08012025u),*n=native_section(next,1,0x08012025u);uint8_t src[PC_SIZE],cleared[PC_SIZE],before[PC_SIZE],after[PC_SIZE];
 need(a&&b&&n&&rd32(a+0x34)==1&&rd32(b+0x34)==2&&rd32(n+0x34)==1,"native boxed custody roster counts");need(!memcmp(b+0x38,n+0x38,100)&&!memcmp(a+0x38,n+0x38,8),"destination Quilava identity drift");
 need(pc_payload(r->flash,true,src)&&pc_payload(depart,true,cleared)&&pc_payload(g->flash,false,before)&&pc_payload(next,false,after),"native PC payload");need(!memcmp(src+62,after+84,8)&&!memcmp(b+0x9c,after+84,80),"native canonical Rowlet box identity");
 for(unsigned j=0;j<PC_SIZE;j++){need((j>=84&&j<164)||before[j]==after[j],"unrelated native destination storage drift");need(j>=62&&j<120?cleared[j]==0:src[j]==cleared[j],"unrelated native source storage drift");}
 uint32_t sb=s->busRead32(s,0x03005008),db=d->busRead32(d,0x03005008),sp=storage_ptr(s),dp=storage_ptr(d);need(sb>=0x02000000&&sb<0x0203f000&&db>=0x02000000&&db<0x0203f000,"native SB1 pointer");
 need(flash_eq(r,r->flash)&&flash_eq(g,g->flash)&&extension_ok(r,r->flash)&&s->busRead8(s,0x02024029)==1&&d->busRead8(d,0x02024029)==2&&memeq(s,0x02024284,a+0x38,600)&&memeq(s,sb+0x38,a+0x38,600)&&memeq(d,0x02024284,b+0x38,600)&&memeq(d,db+0x38,b+0x38,600)&&memeq(s,sp,src,PC_SIZE)&&memeq(d,dp,before,PC_SIZE),"exact live source/destination alias drift");
 struct LivePlan srcplan={0},plan={0};for(unsigned j=0;j<4;j++)need(append_change(d,&plan,db+0x34+j,b[0x34+j],n[0x34+j]),"native party count drift");need(append_change(d,&plan,0x02024029,2,1),"native live count drift");
 for(unsigned j=0;j<600;j++)need(append_change(d,&plan,db+0x38+j,b[0x38+j],n[0x38+j])&&append_change(d,&plan,0x02024284+j,b[0x38+j],n[0x38+j]),"native party alias drift");
 for(unsigned j=0;j<PC_SIZE;j++)need(append_change(d,&plan,dp+j,before[j],after[j])&&append_change(s,&srcplan,sp+j,src[j],cleared[j]),"native PC alias drift");
 bool ok=s->savedataRestore(s,depart,FLASH,true)&&apply_plan(s,&srcplan,true)&&flash_eq(r,depart)&&memeq(s,sp,cleared,PC_SIZE)&&extension_ok(r,depart)&&d->savedataRestore(d,next,FLASH,true)&&apply_plan(d,&plan,true)&&flash_eq(g,next)&&d->busRead8(d,0x02024029)==1&&memeq(d,0x02024284,n+0x38,600)&&memeq(d,db+0x38,n+0x38,600)&&memeq(d,dp,after,PC_SIZE);
 if(!ok){bool undo=s->savedataRestore(s,r->flash,FLASH,true)&&apply_plan(s,&srcplan,false)&&flash_eq(r,r->flash)&&memeq(s,sp,src,PC_SIZE)&&d->savedataRestore(d,g->flash,FLASH,true)&&apply_plan(d,&plan,false)&&flash_eq(g,g->flash)&&memeq(d,dp,before,PC_SIZE)&&memeq(d,0x02024284,b+0x38,600)&&memeq(d,db+0x38,b+0x38,600);need(undo,"boxed native rollback failed");fail("boxed transaction refused/restored");}
 printf("PASS NATIVE BOXED MOVE: RR slot2 cleared (%zu live bytes), Ghost slot2 exact (%zu total live bytes), party1 and no duplicate\n",srcplan.n,plan.n);
}
int main(int argc,char**argv){
 if(argc!=7)return 2;mLogSetDefaultLogger(&boxed_logger);setvbuf(stdout,NULL,_IOLBF,0);struct World r={0},g={0};r.rom=input(argv[1],32u<<20);r.flash=input(argv[2],FLASH);g.rom=input(argv[3],32u<<20);g.flash=input(argv[4],FLASH);uint8_t*depart=input(argv[5],FLASH),*next=input(argv[6],FLASH);
 hashcheck(r.rom,32u<<20,"26f4427e209f754ff235b6918b0e99177549374c254954594f796169ed4d8140");hashcheck(r.flash,FLASH,"2299b993497878734f3ff295be0fbbf446ddc27504116227a032bd3b2845d45f");hashcheck(g.rom,32u<<20,"3b0acc493b636339a664fed478161e5af60a5009c83cc6bcc2a17e62c74540a4");hashcheck(g.flash,FLASH,"135effa77fb0a76c6490e62f520439961b5dca8715252c743087e4cc6c596543");hashcheck(depart,FLASH,"813659e6a9aa3986ba5c8066a1245b65d896ebc87a88f90c689bfb73e4317108");hashcheck(next,FLASH,"6c5428863194f15c4ee029afa0f9d060b885bf3ea5baa66bf84d01b1df6491e2");
 for(unsigned k=30;k<32;k++)for(unsigned j=4080;j<4096;j++)need(!r.flash[k*4096+j],"unsettled source footer");
 g.flash_size=r.flash_size=FLASH;XgbaProviderSha256(g.rom,32u<<20,g.digest);XgbaProviderSha256(r.rom,32u<<20,r.digest);mount(&g,3);g.core->rtc.override=RTC_FIXED;g.core->rtc.value=1797991200000LL;prewarm_ghost_box(&g);mount(&r,6);r.core->rtc.override=RTC_FIXED;r.core->rtc.value=1797991200000LL;r.device.tardis_walk_enabled=1;r.device.tardis_walk_phase=0;need(XgbaTardisArm(&r.device,r.digest,1u<<3,1),"authenticate boxed route");
 struct World*active=&r;bool traveled=false;unsigned idx=0;char op[16],arg[4096];unsigned n;size_t source_sz=0;uint8_t *source_state=NULL,*source_check=NULL;
 while(scanf("%15s",op)==1){
  if(!strcmp(op,"quit"))break;if(!strcmp(op,"p")){rs_state(active);continue;}
  if(!strcmp(op,"shot")){need(scanf("%4095s",arg)==1,"screen path");rs_shot(active,arg,16);continue;}
  if(!strcmp(op,"dump")){need(scanf("%4095s",arg)==1,"dump path");FILE*f=fopen(arg,"wbx");need(f!=NULL,"dump refused");for(unsigned a=0x02000000;a<0x02040000;a++){unsigned char v=active->core->busRead8(active->core,a);need(fwrite(&v,1,1,f)==1,"dump write");}need(!fclose(f),"dump close");continue;}
  if(!strcmp(op,"verify")||!strcmp(op,"box-save")||!strcmp(op,"withdraw-save")){
   need(traveled&&r.core->saveState(r.core,source_check)&&!memcmp(source_state,source_check,source_sz)&&flash_eq(&r,depart),"suspended RR cleared-source drift");
   bool withdraw=!strcmp(op,"withdraw-save");uint8_t*raw=flash_now(&g);const uint8_t*a=native_section(next,1,0x08012025u),*b=native_section(raw,1,0x08012025u);uint8_t st[PC_SIZE],expected[PC_SIZE];need(a&&b&&pc_payload(raw,false,st)&&pc_payload(next,false,expected),"destination native storage data");uint32_t sb=g.core->busRead32(g.core,0x03005008);
   need(rd32(b+0x34)==(withdraw?2:1)&&memeq(g.core,0x02024284,b+0x38,600)&&memeq(g.core,sb+0x38,b+0x38,600)&&memeq(g.core,storage_ptr(g.core),st,PC_SIZE),"native destination live readback");
   if(withdraw){const uint8_t*prior=native_section(g.flash,1,0x08012025u);need(prior&&!memcmp(b+0x9c,prior+0x9c,100),"native withdrawn original Rowlet differs");memset(expected+84,0,80);}need(!memcmp(st,expected,PC_SIZE),"native PC custody readback drift");
   if(!strcmp(op,"verify")){need(!memcmp(raw,next,FLASH),"destination projected Flash drift");puts("PASS source absent/suspended and exact Ghost boxed live/Flash");}
   else{need(scanf("%4095s",arg)==1&&rd32(b+0xffc)>rd32(a+0xffc)&&private_bytes(arg,raw,FLASH),"normal destination save did not advance");showhash(withdraw?"Ghost ordinary withdrawn Save":"Ghost ordinary boxed Save",raw);}free(raw);continue;
  }
  need(scanf("%4095s %u",arg,&n)==2&&n&&n<=10000,"step args");unsigned key=keymask(arg);need(key!=UINT32_MAX,"key");unsigned total=!strcmp(op,"tap")?n*25:n;need(!strcmp(op,"tap")||!strcmp(op,"step"),"unknown op");
  for(unsigned i=0;i<total;i++){hidden_frames(active,!strcmp(op,"tap")?(i%25?0:key):key,1);struct XgbaTardisRequest q={0};if(active==&r&&XgbaTardisTake(&r.device,&q)){
    need(!traveled&&q.target==3&&q.generation==1&&!memcmp(q.source_sha256,r.digest,32)&&!XgbaTardisTake(&r.device,&q),"native exact authenticated boxed request");need(g.device.tardis_inside&&r.device.tardis_inside&&box_oam(&g,3)>=0&&box_oam(&r,6)>=0,"native boarding acknowledgement");r.device.tardis_walk_phase=1;boxed_apply(&r,&g,depart,next);
    warp_pulse(&r,6,0,WARP_SWITCH,"",&idx);source_sz=r.core->stateSize(r.core);source_state=malloc(source_sz);source_check=malloc(source_sz);need(source_state&&source_check&&r.core->saveState(r.core,source_state),"suspend RR boxed source");active=&g;traveled=true;warp_pulse(&g,3,WARP_SWITCH,WARP_TOTAL,"",&idx);g.device.tardis_walk_phase=2;for(unsigned j=0;j<180&&g.device.tardis_inside;j++)hidden_frames(&g,0,1);uint32_t sb=g.core->busRead32(g.core,0x03005008);need(!g.device.tardis_inside&&g.core->busRead16(g.core,sb)==25&&g.core->busRead16(g.core,sb+2)==14,"native Ghost exit mismatch");puts("PASS NATIVE BOXED TARDIS WALK-OUT no initialization/Continue after request");break;
   }}rs_state(active);
 }
 need(traveled,"native boxed request absent");g.core->deinit(g.core);r.core->deinit(r.core);free(source_state);free(source_check);free(g.rom);free(r.rom);free(g.flash);free(r.flash);free(g.lcd);free(r.lcd);free(next);free(depart);return 0;
}
