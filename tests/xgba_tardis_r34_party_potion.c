/* Standalone exact H&S/R32 pair diagnostic, not a production profile. */
#define main coordinator_main
#include "../integration/mgba/xgba_tardis_coordinator.c"
#undef main
#include "xgba_tardis_fr_r33_live_adapter.h"
#include "xgba_tardis_hns_r34_potion_adapter.h"

static uint8_t *flash_now(struct World *w){
 void *buf=NULL;need(w->core->savedataClone(w->core,&buf)==FLASH&&buf,"native Flash clone failed");
 return buf;
}
static void hashcheck(const uint8_t *buf,size_t n,const char *expected){
 uint8_t digest[32];char hexbuf[65];XgbaProviderSha256(buf,n,digest);hex(digest,hexbuf);
 need(!strcmp(hexbuf,expected),"exact private input hash mismatch");
}
static void showhash(const char *label,const uint8_t *buf){
 uint8_t digest[32];char hexbuf[65];XgbaProviderSha256(buf,FLASH,digest);hex(digest,hexbuf);
 printf("%s SHA256=%s\n",label,hexbuf);fflush(stdout);
}
static void play(struct World *w,const char *path,unsigned target,unsigned gen,unsigned prior_save){
 FILE *f=fopen(path,"r");need(f!=NULL,"controller input missing");
 char op;unsigned n,actual=prior_save,requests=0;struct XgbaTardisRequest q;
 while(fscanf(f," %c %u",&op,&n)==2){
  if(op=='p')continue;
  if(op=='s'){
   uint8_t *raw=flash_now(w);const uint8_t *b=native_section(raw,0,0x08012025u);
   need(b&&rd32(b+0xffc)>actual,"ordinary native Save did not advance");
   actual=rd32(b+0xffc);showhash("native saved checkpoint",raw);free(raw);continue;
  }
  unsigned key=op=='i'?0:op=='a'?1:op=='b'?2:op=='t'?8:op=='r'?16:op=='l'?32:op=='u'?64:op=='d'?128:512;
  need(key<512&&n&&n<=2500,"invalid native input");
  for(unsigned i=0;i<n;i++){
   hidden_frames(w,key,1);
   if(XgbaTardisTake(&w->device,&q)){
    need(!requests++&&target&&q.target==target&&q.generation==gen&&!memcmp(q.source_sha256,w->digest,32),"unexpected or invalid native request");
    need(!XgbaTardisTake(&w->device,&q),"duplicate native request");
    printf("PASS authenticated native request target=%u generation=%u\n",target,gen);fflush(stdout);
    fclose(f);return; /* No more input or frames to suspended source. */
   }
  }
 }
 need(feof(f)&&!ferror(f)&&!fclose(f),"bad controller input");
 need(!target&&actual>prior_save,"no native request or save witnessed");
}
static uint8_t *stage_pair(const char *dir,const char *bridge,unsigned generation,const char *source,const char *target,const uint8_t *from,const uint8_t *to){
 char a[256],b[256],out[256],state[256],candidate[256],g[20];
 snprintf(a,sizeof(a),"%s/from",dir);snprintf(b,sizeof(b),"%s/to",dir);
 snprintf(out,sizeof(out),"%s/out",dir);snprintf(state,sizeof(state),"%s/state",dir);snprintf(candidate,sizeof(candidate),"%s/candidate",dir);
 unlink(a);unlink(b);unlink(out);unlink(candidate);
 need(private_bytes(a,from,FLASH)&&private_bytes(b,to,FLASH),"private projection files failed");
 snprintf(g,sizeof(g),"%u",generation);
 pid_t pid=fork();need(pid>=0,"cannot launch shared bridge");
 if(!pid){execlp("python3","python3",bridge,state,source,target,g,a,b,out,candidate,(char*)NULL);_exit(127);}
 int status;need(waitpid(pid,&status,0)==pid&&WIFEXITED(status)&&WEXITSTATUS(status)==0,"shared bridge refused");
 return input(out,FLASH);
}
static void commit_pair(const char *dir,struct World *w,const uint8_t *prior,const uint8_t *next,const struct LivePlan *plan){
 char a[256],b[256];snprintf(a,sizeof(a),"%s/candidate",dir);snprintf(b,sizeof(b),"%s/state",dir);
 uint8_t rtc[16],newrtc[16];int n=rtc_snapshot(w,rtc);need(n>=0,"old RTC unavailable");
 bool ok=w->core->savedataRestore(w->core,next,FLASH,true)&&apply_plan(w->core,plan,true);
 uint8_t *audit=flash_now(w);
 ok=ok&&!memcmp(audit,next,FLASH)&&rtc_snapshot(w,newrtc)==n&&(!n||!memcmp(rtc,newrtc,n));free(audit);
 if(!ok||rename(a,b)){
  need(w->core->savedataRestore(w->core,prior,FLASH,true)&&apply_plan(w->core,plan,false),"rollback failed");fail("commit refused; rolled back");
 }
}
static void fr_interactive_potion(struct World *w){
 struct mCore *c=w->core;char line[256],op;unsigned n;
 puts("FR ACTIVE: native Potion use and native Save required. Commands: i/a/b/t/r/l/u/d number, v 1 (private LCD), p 1 (native live HP and potion count), c 1 (verify saved heal and leave input).");fflush(stdout);
 while(fgets(line,sizeof(line),stdin)){
  if(sscanf(line," %c %u",&op,&n)!=2)continue;
  if(op=='v'){
   const char *path=getenv("R34_PRIVATE_LCD");need(path!=NULL,"private LCD path missing");FILE *f=fopen(path,"wb");need(f!=NULL,"LCD open");
   fprintf(f,"P6\n%d %d\n255\n",W,H);for(unsigned j=0;j<W*H;j++){unsigned char px[3];rgb(w->lcd[j],px);need(fwrite(px,1,3,f)==3,"LCD write");}need(!fclose(f),"LCD close");
  }else if(op=='p'){
   unsigned sb1=c->busRead32(c,XGBA_R32_gSaveBlock1Ptr),sb2=c->busRead32(c,XGBA_R32_gSaveBlock2Ptr),qty=0,key=c->busRead16(c,sb2+0xf20);
   for(unsigned j=0;j<42;j++){unsigned addr=sb1+0x310+4*j;if(c->busRead16(c,addr)==13)qty+=c->busRead16(c,addr+2)^key;}
   printf("FR native live HP=%u Potion=%u\n",c->busRead16(c,XGBA_R32_gPlayerParty+86),qty);
  }else if(op=='c'){
   uint8_t *raw=flash_now(w);const uint8_t *a=native_section(raw,1,0x08012025u),*a0=native_section(raw,0,0x08012025u);
   need(a&&a0&&rd32(a+0xffc)>2&&a[0x34]==1&&rd16(a+0x38+86)==20&&rd16(a+0x38+88)==20,"native ordinary saved Cyndaquil HP20 not witnessed");
   for(unsigned j=0;j<42;j++)need(rd16(a+0x310+4*j)!=13,"native saved Potion still present");
   showhash("PASS ordinary FR post-Potion Save",raw);free(raw);return;
  }else{
   unsigned key=op=='i'?0:op=='a'?1:op=='b'?2:op=='t'?8:op=='r'?16:op=='l'?32:op=='u'?64:op=='d'?128:512;
   need(key<512&&n&&n<=2500,"invalid native input");hidden_frames(w,key,n);
   struct XgbaTardisRequest q;need(!XgbaTardisTake(&w->device,&q),"unexpected early request");
  }
  puts("READY");fflush(stdout);
 }
 fail("interactive input ended before native heal/save");
}
int main(int argc,char **argv){
 if(argc!=8)return 2;
 mLogSetDefaultLogger(&logger);
 /* FR and H&S loaded once prior to beginning actual route. */
 struct World h={0},f={0};h.rom=input(argv[1],32u<<20);f.rom=input(argv[2],16u<<20);
 h.flash=input(argv[3],FLASH);f.flash=malloc(FLASH);need(f.flash!=NULL,"allocation failed");memset(f.flash,255,FLASH);
 h.flash_size=f.flash_size=FLASH;
 hashcheck(h.rom,32u<<20,HNS_WALK_ROM);hashcheck(f.rom,16u<<20,XGBA_R32_FR_ROM_SHA256);
 hashcheck(h.flash,FLASH,"bfe458abb9ea12a05bd264e3af4a94de8b1ff322458ac928a50c55a71ea813e1");
 XgbaProviderSha256(h.rom,32u<<20,h.digest);XgbaProviderSha256(f.rom,16u<<20,f.digest);
 mount(&h,7);mount(&f,1);struct mCore *hcore=h.core,*fcore=f.core;
 play(&f,argv[4],0,0,0);
 uint8_t *fr=flash_now(&f);hashcheck(fr,FLASH,"56f6c2253f283e3fd544d65282d902bf797bdf44c4d0bd20f301172afe109123");
 puts("PASS destination native Pallet prewarmed once, BEFORE beginning source route");fflush(stdout);
 h.device.tardis_walk_enabled=1;h.device.tardis_walk_phase=0;
 need(XgbaTardisArm(&h.device,h.digest,1u<<1,1),"source mailbox arm failed");
 play(&h,argv[5],1,1,5);uint8_t *hs=flash_now(&h);
 need(h.device.tardis_inside,"source native boarding not acknowledged");
 uint8_t *check=flash_now(&f);need(!memcmp(check,fr,FLASH),"dormant destination Flash mutated");free(check);
 char dir[]="/tmp/xgba-r33-pair-XXXXXX";need(mkdtemp(dir)!=NULL,"private stage directory failed");
 uint8_t *to=stage_pair(dir,argv[7],1,"heart-soul","firered",hs,fr);
 struct LivePlan plan={0};
 need(fr_r33_party_bag_plan(&f,fr,to,&plan)&&plan.n>0,"R32 exact live projection refused");
 /* Unrelated Flash byte must not make a plan, and leave native state untouched. */
 uint8_t *bad=malloc(FLASH);need(bad!=NULL,"malloc");memcpy(bad,to,FLASH);bad[FLASH-1]^=1;struct LivePlan rejected={0};
 need(!fr_r33_party_bag_plan(&f,fr,bad,&rejected),"unreviewed Flash write accepted");free(bad);
 check=flash_now(&f);need(!memcmp(check,fr,FLASH),"rejected plan mutated native Flash");free(check);
 commit_pair(dir,&f,fr,to,&plan);f.entered=true;
 printf("PASS resident H&S -> FR committed exact native Flash, RAM writes=%zu, boot/reset=0\n",plan.n);showhash("FR projected",to);
 need(h.core==hcore&&f.core==fcore,"resident context replaced");
 check=flash_now(&h);need(!memcmp(check,hs,FLASH),"suspended source changed");free(check);
 fr_interactive_potion(&f);
 /* Native return script from independently reviewed R32 candidate. */
 need(XgbaTardisArm(&f.device,f.digest,1u<<7,2),"return mailbox arm failed");
 play(&f,argv[6],7,2,0);uint8_t *returned=flash_now(&f);
 uint8_t *home=stage_pair(dir,argv[7],2,"firered","heart-soul",returned,hs);
 struct LivePlan homeplan={0};need(r34_hns_potion_plan(&h,hs,home,&homeplan)&&homeplan.n>0,"reviewed H&S healing/materia return plan refused");
 commit_pair(dir,&h,hs,home,&homeplan);
 printf("PASS native return applied H&S Cyndaquil healing and Potion consumption; RAM writes=%zu\n",homeplan.n);
 h.device.tardis_walk_phase=2;
 for(unsigned i=0;i<180&&h.device.tardis_inside;i++)hidden_frames(&h,0,1);
 need(!h.device.tardis_inside&&h.core==hcore&&f.core==fcore,"native return walk-out or context continuity failed");
 check=flash_now(&h);need(!memcmp(check,home,FLASH),"home Flash changed on exit");
 showhash("H&S returned exact native Flash",check);free(check);
 puts("PASS two actual authenticated guest requests, both resident contexts unchanged; H&S->FR->H&S; no title/reset/Continue during trips");
 return 0;
}
