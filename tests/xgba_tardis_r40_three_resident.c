/* Resident diagnostic; hosted source compile only. Do not enable in production. */
#define main coordinator_main
#include "../integration/mgba/xgba_tardis_coordinator.c"
#undef main
#include "xgba_tardis_fr_r36_live_adapter.h"
#include "xgba_tardis_hns_r35_tm_adapter.h"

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
 char op;unsigned n,actual=prior_save,requests=0;struct XgbaTardisRequest q;uint8_t last_saved[32]={0};
 while(fscanf(f," %c %u",&op,&n)==2){
  if(op=='p')continue;
  if(op=='v'){const char*dir=getenv("XGBA_PRIVATE_LCD_DIR");need(dir!=NULL,"private LCD destination missing");char name[256];int m=snprintf(name,sizeof name,"%s/%u.ppm",dir,n);need(m>0&&m<(int)sizeof name,"LCD path");FILE*out=fopen(name,"wbx");need(out!=NULL,"LCD output refused");fprintf(out,"P6\n%d %d\n255\n",W,H);for(unsigned i=0;i<W*H;i++){unsigned char pix[3];rgb(w->lcd[i],pix);need(fwrite(pix,1,3,out)==3,"LCD write");}need(!fclose(out),"LCD close");continue;}
  if(op=='s'){
   uint8_t *raw=flash_now(w);const uint8_t *b=native_section(raw,0,w->gated?0x01121999u:0x08012025u);
   need(b&&rd32(b+0xffc)>actual,"ordinary native Save did not advance");
   actual=rd32(b+0xffc);XgbaProviderSha256(raw,FLASH,last_saved);showhash("native saved checkpoint",raw);free(raw);continue;
  }
  unsigned key=op=='i'?0:op=='a'?1:op=='b'?2:op=='t'?8:op=='r'?16:op=='l'?32:op=='u'?64:op=='d'?128:512;
  need(key<512&&n&&n<=2500,"invalid native input");
  for(unsigned i=0;i<n;i++){
   hidden_frames(w,key,1);
   if(XgbaTardisTake(&w->device,&q)){
    need(actual>prior_save,"ordinary native Save required before travel");
    uint8_t *audit=flash_now(w),hash[32];XgbaProviderSha256(audit,FLASH,hash);free(audit);need(!memcmp(hash,last_saved,32),"native Flash drift after explicit checkpoint");
    need(!requests++&&target&&q.target==target&&q.generation==gen&&!memcmp(q.source_sha256,w->digest,32),"unexpected or invalid native request");
    need(!XgbaTardisTake(&w->device,&q),"duplicate native request");
    printf("PASS authenticated native request target=%u generation=%u\n",target,gen);fflush(stdout);
    fclose(f);return; /* No more input or frames to suspended source. */
   }
  }
 }
 need(feof(f)&&!ferror(f)&&!fclose(f),"bad controller input");
 need(!target&&actual>prior_save,"no native request or save witnessed");
 uint8_t *audit=flash_now(w),hash[32];XgbaProviderSha256(audit,FLASH,hash);free(audit);need(!memcmp(hash,last_saved,32),"native Flash drift after explicit prewarm checkpoint");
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
/* The same durable commit path used by the actual coordinator. */
static void commit_pair(const char *dir,struct World*w,const uint8_t*prior,const uint8_t*next,const struct LivePlan*plan){
 switch(r43_native_commit(dir,"candidate","state",w,prior,next,plan)){
 case R43_COMMITTED:return;
 case R43_PRECHECK_FAILED:fail("stale destination or candidate precheck; no mutation");
 case R43_RESTORED:fail("commit refused; verified native rollback");
 case R43_ROLLBACK_FAILED:fail("rollback could not be verified; fatal stop");
 case R43_PUBLISHED_UNSYNCED:fail("canonical rename succeeded but directory durability uncertain; fatal stop");}
 fail("unknown transaction result");
}
#include "xgba_tardis_ee_r40_live_adapter.h"
static void r40_dormant(struct World *w,const uint8_t *expected){
 uint8_t *check=flash_now(w);need(!memcmp(check,expected,FLASH),"suspended destination Flash changed");free(check);
}
static unsigned r40_generation(const uint8_t *raw){
 const uint8_t *s=native_section(raw,0,0x08012025u);need(s!=NULL,"native save unavailable");return rd32(s+0xffc);
}
static void r40_commit(const char *dir,struct World *w,const uint8_t *prior,const uint8_t *next,bool (*planfn)(struct World *,const uint8_t *,const uint8_t *,struct LivePlan *)){
 r40_dormant(w,prior);struct LivePlan plan={0};need(planfn(w,prior,next,&plan),"exact live projection refused");
 uint8_t *bad=malloc(FLASH);need(bad!=NULL,"allocation failed");memcpy(bad,next,FLASH);bad[FLASH-1]^=1;
 struct LivePlan rejected={0};need(!planfn(w,prior,bad,&rejected),"unreviewed Flash write accepted");free(bad);
 r40_dormant(w,prior);commit_pair(dir,w,prior,next,&plan);w->entered=true;
 printf("Committed exact native projection: %zu live bytes\n",plan.n);fflush(stdout);
}

#ifndef XGBA_R40_EMBEDDED
int main(int argc,char**argv){
 /* hns.gba fr.gba ee.gba hns.sav fr-prewarm ee-prewarm hns-out fr-to-ee ee-to-hns bridge */
 if(argc!=11)return 2;mLogSetDefaultLogger(&logger);
 struct World h={0},f={0},e={0};h.rom=input(argv[1],32u<<20);f.rom=input(argv[2],16u<<20);e.rom=input(argv[3],32u<<20);
 h.flash=input(argv[4],FLASH);f.flash=malloc(FLASH);e.flash=malloc(FLASH);need(f.flash&&e.flash,"allocation");memset(f.flash,255,FLASH);memset(e.flash,255,FLASH);h.flash_size=f.flash_size=e.flash_size=FLASH;
 hashcheck(h.rom,32u<<20,HNS_WALK_ROM);hashcheck(f.rom,16u<<20,"5ec55ffa463eeab1455deaf41b96357adbe98a5d31489222184f37085e17aed3");hashcheck(e.rom,32u<<20,R40_EE_ROM);hashcheck(h.flash,FLASH,"bfe458abb9ea12a05bd264e3af4a94de8b1ff322458ac928a50c55a71ea813e1");
 XgbaProviderSha256(h.rom,32u<<20,h.digest);XgbaProviderSha256(f.rom,16u<<20,f.digest);XgbaProviderSha256(e.rom,32u<<20,e.digest);
 mount(&h,7);mount(&f,1);mount(&e,2);struct mCore*hc=h.core,*fc=f.core,*ec=e.core;
 play(&f,argv[5],0,0,0);uint8_t*fr=flash_now(&f);hashcheck(fr,FLASH,"56f6c2253f283e3fd544d65282d902bf797bdf44c4d0bd20f301172afe109123");
 play(&e,argv[6],0,0,0);uint8_t*ee=flash_now(&e);const uint8_t*eb=native_section(ee,1,0x08012025u);
 need(eb&&rd16(eb)==2&&rd16(eb+2)==17&&eb[4]==0&&eb[5]==9&&rd32(eb+0xffc)==1,"must prewarm first native south-side Hoenn Save");
 h.device.tardis_walk_enabled=1;h.device.tardis_walk_phase=0;need(XgbaTardisArm(&h.device,h.digest,1u<<1,1),"H&S arm");
 play(&h,argv[7],1,1,5);uint8_t*hs=flash_now(&h);need(h.device.tardis_inside,"native board not acknowledged");
 char dir[]="/tmp/xgba-r40-three-XXXXXX";need(mkdtemp(dir)!=NULL,"private stage");
 r40_dormant(&f,fr);r40_dormant(&e,ee);
 uint8_t*to=stage_pair(dir,argv[10],1,"heart-soul","firered",hs,fr);
 r40_commit(dir,&f,fr,to,fr_r33_party_bag_plan);
 r40_dormant(&h,hs);r40_dormant(&e,ee);need(h.core==hc&&f.core==fc&&e.core==ec,"core replacement");
 need(XgbaTardisArm(&f.device,f.digest,1u<<2,2),"FR arm");play(&f,argv[8],2,2,r40_generation(to));uint8_t*kanto=flash_now(&f);
 r40_dormant(&e,ee);r40_dormant(&h,hs);
 uint8_t*hoenn=stage_pair(dir,argv[10],2,"firered","emerald",kanto,ee);r40_commit(dir,&e,ee,hoenn,ee_r40_plan);
 r40_dormant(&f,kanto);r40_dormant(&h,hs);need(h.core==hc&&f.core==fc&&e.core==ec,"core replacement");
 need(XgbaTardisArm(&e.device,e.digest,1u<<7,3),"EE arm");play(&e,argv[9],7,3,r40_generation(hoenn));uint8_t*dep=flash_now(&e);
 r40_dormant(&h,hs);r40_dormant(&f,kanto);
 uint8_t*home=stage_pair(dir,argv[10],3,"emerald","heart-soul",dep,hs);r40_commit(dir,&h,hs,home,r40_home_plan);
 h.device.tardis_walk_phase=2;for(unsigned i=0;i<180&&h.device.tardis_inside;i++)hidden_frames(&h,0,1);
 need(!h.device.tardis_inside&&h.core==hc&&f.core==fc&&e.core==ec,"same resident context/walk-out failed");
 r40_dormant(&h,home);r40_dormant(&f,kanto);r40_dormant(&e,dep);
 showhash("native Johto return",home);puts("PASS direct three-resident route; mutation claims require independent native Flash receipts");return 0;
}

#endif
