/* Exact bounded post-battle Ghost -> RR native resident continuation. */
#define XGBA_TOWN_EMBEDDED
#include "xgba_rr_resident_town_probe.c"
static void prewarm_rr_both(struct World*w){
 hidden_frames(w,0,900);hidden_frames(w,8,15);hidden_frames(w,0,60);
 hidden_frames(w,1,8);hidden_frames(w,0,140);hidden_frames(w,1,12);hidden_frames(w,0,75);
 hidden_frames(w,1,10);hidden_frames(w,0,155);hidden_frames(w,1,10);hidden_frames(w,0,395);
 struct mCore*c=w->core;uint32_t sb=c->busRead32(c,0x03005008);
 need(c->busRead16(c,sb)==21&&c->busRead16(c,sb+2)==14,"RR exact saved Pallet start");
 hidden_frames(w,32,80);hidden_frames(w,0,30);hidden_frames(w,64,24);hidden_frames(w,0,160);
 hidden_frames(w,128,24);hidden_frames(w,0,160);hidden_frames(w,16,64);hidden_frames(w,0,120);
 sb=c->busRead32(c,0x03005008);
 const uint8_t*s=native_section(w->flash,1,0x08012025u);
 need(c->busRead32(c,0x02036dfc)==0x082dd4c0&&c->busRead16(c,sb)==20&&c->busRead16(c,sb+2)==14&&s&&rd32(s+0x34)==2&&memeq(c,0x02024284,s+0x38,600)&&memeq(c,sb+0x38,s+0x38,600)&&flash_eq(w,w->flash),"RR dormant exact two cards");
 w->device.tardis_walk_enabled=1;w->device.tardis_walk_phase=1;
 hidden_frames(w,64,8);hidden_frames(w,0,20);hidden_frames(w,1,8);hidden_frames(w,0,100);
 need(w->device.tardis_inside,"RR destination boarding refused");
 puts("PASS RR prewarmed native Pallet phonebox with old two cards");
}
static void return_both(struct World*g,struct World*r,const uint8_t*next){
 const uint8_t*a=native_section(g->flash,1,0x08012025u),*b=native_section(r->flash,1,0x08012025u),*n=native_section(next,1,0x08012025u);
 struct mCore*s=g->core,*d=r->core;uint32_t sb=s->busRead32(s,0x03005008),db=d->busRead32(d,0x03005008);
 need(a&&b&&n&&rd32(a+0x34)==2&&rd32(b+0x34)==2&&rd32(n+0x34)==2,"native source/target counts");
 need(!memcmp(a+0x38,n+0x38,8)&&!memcmp(a+0x9c,n+0x9c,8)&&rd16(n+0x38+32)==155&&rd16(n+0x38+34)==0&&rd32(n+0x38+36)==186&&rd16(n+0x9c+32)==252&&rd32(n+0x9c+36)==168,"post-battle semantic projection drift");
 need(flash_eq(g,g->flash)&&flash_eq(r,r->flash)&&memeq(s,0x02024284,a+0x38,600)&&memeq(s,sb+0x38,a+0x38,600)&&memeq(d,0x02024284,b+0x38,600)&&memeq(d,db+0x38,b+0x38,600),"native source/destination aliases drift");
 struct LivePlan plan={0};
 for(unsigned j=0;j<600;j++)need(append_change(d,&plan,db+0x38+j,b[0x38+j],n[0x38+j])&&append_change(d,&plan,0x02024284+j,b[0x38+j],n[0x38+j]),"RR native old party stale");
 bool ok=d->savedataRestore(d,next,FLASH,true)&&apply_plan(d,&plan,true)&&flash_eq(r,next)&&memeq(d,0x02024284,n+0x38,600)&&memeq(d,db+0x38,n+0x38,600);
 if(!ok){bool undo=d->savedataRestore(d,r->flash,FLASH,true)&&apply_plan(d,&plan,false)&&flash_eq(r,r->flash);need(undo,"RR inverse rollback");fail("RR inverse rejected/restored");}
 puts("PASS NATIVE POST-BATTLE LIVE PARTY: Cyndaquil XP186 Lv6, held consumed; Rowlet origin XP169 projects168");
}
int main(int argc,char**argv){
 if(argc!=6)return 2;mLogSetDefaultLogger(&logger);setvbuf(stdout,NULL,_IOLBF,0);
 struct World g={0},r={0};g.rom=input(argv[1],32u<<20);g.flash=input(argv[2],FLASH);r.rom=input(argv[3],32u<<20);r.flash=input(argv[4],FLASH);uint8_t*next=input(argv[5],FLASH);
 hashcheck(g.rom,32u<<20,"c630efd2e8e26f60c3cbd3a131ec996b1046ac28586c9d4e52df42f18cc2404e");
 hashcheck(g.flash,FLASH,"a745928422ca7a4d78029336c48e0d0490e2d2282714f4c9bd8f0ee2f0e5dff1");
 hashcheck(r.rom,32u<<20,"26f4427e209f754ff235b6918b0e99177549374c254954594f796169ed4d8140");
 hashcheck(r.flash,FLASH,"2a9f9abb2f1aa07425ce8aad43fdd0b514c0de21b6e355b97618f5c0bfe1f9ec");
 hashcheck(next,FLASH,"295527ffc97a909db0a54aa9aebc2d754912d4261f921e0df3326cb45557650c");
 g.flash_size=r.flash_size=FLASH;XgbaProviderSha256(g.rom,32u<<20,g.digest);XgbaProviderSha256(r.rom,32u<<20,r.digest);
 mount(&r,6);r.core->rtc.override=RTC_FIXED;r.core->rtc.value=1797991200000LL;prewarm_rr_both(&r);
 mount(&g,3);g.core->rtc.override=RTC_FIXED;g.core->rtc.value=1797991200000LL;
 g.device.tardis_walk_enabled=1;g.device.tardis_walk_phase=0;need(XgbaTardisArm(&g.device,g.digest,1u<<6,1),"authenticate postbattle route");
 struct World*active=&g;bool traveled=false;unsigned idx=0;char op[16],arg[4096];unsigned n;size_t source_sz=0;uint8_t *source_state=NULL,*source_check=NULL;
 while(scanf("%15s",op)==1){
  if(!strcmp(op,"quit"))break;
  if(!strcmp(op,"shot")){need(scanf("%4095s",arg)==1,"screen path");rs_shot(active,arg,16);continue;}
  if(!strcmp(op,"verify")||!strcmp(op,"native-save")){
   need(traveled&&g.core->saveState(g.core,source_check)&&!memcmp(source_state,source_check,source_sz)&&flash_eq(&g,g.flash),"postbattle Ghost source drift");
   uint8_t*raw=flash_now(&r);const uint8_t*a=native_section(next,1,0x08012025u),*b=native_section(raw,1,0x08012025u);uint32_t sb=r.core->busRead32(r.core,0x03005008);
   need(a&&b&&rd32(b+0x34)==2&&!memcmp(a+0x38,b+0x38,600)&&memeq(r.core,0x02024284,b+0x38,600)&&memeq(r.core,sb+0x38,b+0x38,600),"RR changed native party drift");
   if(!strcmp(op,"native-save")){need(scanf("%4095s",arg)==1&&rd32(b+0xffc)>rd32(a+0xffc)&&private_bytes(arg,raw,FLASH),"normal RR save did not advance");showhash("RR ordinary post-battle inverse Save",raw);}
   else{need(!memcmp(raw,next,FLASH),"RR projected Flash drift");puts("PASS RR postbattle source suspended and native two cards exact");}
   free(raw);continue;
  }
  need(scanf("%4095s %u",arg,&n)==2&&n&&n<=10000,"step args");unsigned key=keymask(arg);need(key!=UINT32_MAX,"key");
  unsigned total=!strcmp(op,"tap")?n*25:n;need(!strcmp(op,"tap")||!strcmp(op,"step"),"unknown op");
  for(unsigned i=0;i<total;i++){
   hidden_frames(active,!strcmp(op,"tap")?(i%25?0:key):key,1);
   struct XgbaTardisRequest q={0};
   if(active==&g&&XgbaTardisTake(&g.device,&q)){
    need(!traveled&&q.target==6&&q.generation==1&&!memcmp(q.source_sha256,g.digest,32)&&!XgbaTardisTake(&g.device,&q),"native exact authenticated postbattle request");
    need(g.device.tardis_inside&&r.device.tardis_inside&&box_oam(&g,3)>=0&&box_oam(&r,6)>=0,"native boarding acknowledgement");
    g.device.tardis_walk_phase=1;return_both(&g,&r,next);
    warp_pulse(&g,3,0,WARP_SWITCH,"",&idx);source_sz=g.core->stateSize(g.core);source_state=malloc(source_sz);source_check=malloc(source_sz);need(source_state&&source_check&&g.core->saveState(g.core,source_state),"suspend Ghost");
    active=&r;traveled=true;warp_pulse(&r,6,WARP_SWITCH,WARP_TOTAL,"",&idx);r.device.tardis_walk_phase=2;
    for(unsigned j=0;j<180&&r.device.tardis_inside;j++)hidden_frames(&r,0,1);
    uint32_t sb=r.core->busRead32(r.core,0x03005008);need(!r.device.tardis_inside&&r.core->busRead16(r.core,sb)==20&&r.core->busRead16(r.core,sb+2)==14,"native RR exit mismatch");
    puts("PASS NATIVE POSTBATTLE TARDIS WALK-OUT no initialization/Continue after request");break;
   }
  }rs_state(active);
 }
 need(traveled,"native postbattle request absent");g.core->deinit(g.core);r.core->deinit(r.core);free(source_state);free(source_check);free(g.rom);free(r.rom);free(g.flash);free(r.flash);free(g.lcd);free(r.lcd);free(next);return 0;
}
