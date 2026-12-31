/* Paired exact native packed custody route, temporary isolated fixture. */
#define XGBA_RETURN_EMBEDDED
#include "xgba_hns_scoped_return.c"
#include "../integration/mgba/xgba_guest_live_guard.h"
static const char *const source_pin="0293a8ebed940aa2d50cb45d42fa782c28dc7771cb0c304bcb3ccc2de9005e54";
static const char *const source_next="9917a87cf4bb59ddcd28c4ebd4a4c253a5d358b8cd56d3bf652cf0427a23c058";
static const char *const target_pin="354b179144f04da245112562f5d7787b3744f31cda11681d959237a12125efd3";
static const char *const target_next="80203e8d90e5cc2095a0accfae5c0babf3614534563ff35548c4d0f1aeacf4ff";
int main(int argc,char**argv){
 if(argc!=5)return 2;setvbuf(stdout,NULL,_IOLBF,0);
 struct Session*s=calloc(1,sizeof*s);need(s!=NULL,"allocate native paired host");mLogSetDefaultLogger(&logger);api_session=s;
 struct World*u=s->world+4,*e=s->world+2;
 u->rom=input(argv[1],profiles[4].size);u->flash=input(argv[2],FLASH);u->flash_size=FLASH;u->gated=true;
 e->rom=input(argv[3],profiles[2].size);e->flash=input(argv[4],FLASH);e->flash_size=FLASH;
 pin(u->rom,profiles[4].size,VIS_UB_ROM);pin(u->flash,FLASH,source_pin);
 pin(e->rom,profiles[2].size,VIS_EE_ROM);pin(e->flash,FLASH,target_pin);
 XgbaProviderSha256(u->rom,profiles[4].size,u->digest);XgbaProviderSha256(e->rom,profiles[2].size,e->digest);
 mount(u,4);mount(e,2);e->core->rtc.override=RTC_FIXED;e->core->rtc.value=1797991200000LL;
 need(seamless_unbound(u)&&seamless_ee(e),"native exact source/target field Continue");
 e->device.tardis_walk_enabled=1;e->device.tardis_walk_phase=1;
 hidden_frames(e,64,8);hidden_frames(e,0,30);
 for(unsigned j=0;j<6&&!e->device.tardis_inside;j++){hidden_frames(e,1,1);hidden_frames(e,0,120);}
 need(e->device.tardis_inside&&native_tardis_oam(e,2)>=0,"exact native EE target boarding");
 XgbaTardisDisarm(&e->device);dump(e,"ee-boarded.bin");
 uint8_t*before=input("ee-boarded.bin",XGL_N),*tmp=malloc(XGL_N),*source=NULL,*sc=NULL,*tc=NULL,*dep=NULL;need(tmp!=NULL,"native snapshot allocation");
 s->active=4;s->generation=1;s->seamless=true;u->warmed=u->entered=e->warmed=e->entered=true;
 u->device.tardis_walk_enabled=1;u->device.tardis_walk_phase=0;
 need(XgbaTardisArm(&u->device,u->digest,1u<<2,s->generation),"exact native UB Past Hoenn arm");
 puts("READY native UB field and exact prewarmed EE");
 bool frozen=false,staged=false,arrived=false;char op[16],path[4096];unsigned n;
 while(scanf("%15s",op)==1){
  struct World*w=arrived?e:u;
  if(!strcmp(op,"quit")){need(!staged||arrived,"pending paired stage requires rollback or commit");break;}
  if(!strcmp(op,"snap")){need(scanf("%4095s",path)==1,"native snapshot path");dump(w,path);continue;}
  if(!strcmp(op,"shot")){need(scanf("%4095s",path)==1&&pc_copy_snapshot(w,tmp,XGL_N),"native LCD snapshot");FILE*f=fopen(path,"wbx");need(f!=NULL,"LCD file");fprintf(f,"P6\n%d %d\n255\n",W,H);need(fwrite(tmp+XGL_N-W*H*3,1,W*H*3,f)==W*H*3&&!fclose(f),"LCD write");continue;}
  if(!strcmp(op,"request")){
   struct XgbaTardisRequest req;
   need(!frozen&&!arrived&&XgbaTardisTake(&u->device,&req)&&req.target==2&&req.generation==1&&
        !memcmp(req.source_sha256,u->digest,32)&&u->device.tardis_inside&&!XgbaTardisTake(&u->device,&req),"actual native UB source request required");
   need(native_tardis_oam(u,4)>=0&&matches(e,before,tmp),"UB native OAM or dormant EE changed");
   dump(u,"ub-request.bin");dump(e,"ee-frozen.bin");source=input("ub-request.bin",XGL_N);
   frozen=true;puts("FROZEN native UB request and EE target");continue;
  }
  if(!strcmp(op,"stage")){
   char ssha[65],tsha[65];need(frozen&&!staged&&scanf("%4095s %64s",path,ssha)==2,"packed source release candidate required");
   sc=input(path,XGL_N);pin(sc,XGL_N,ssha);pin(sc+XGL_FA,FLASH,source_next);
   need(scanf("%4095s %64s",path,tsha)==2,"80B target candidate required");
   tc=input(path,XGL_N);pin(tc,XGL_N,tsha);pin(tc+XGL_FA,FLASH,target_next);
   need(matches(u,source,tmp)&&matches(e,before,tmp)&&xgl_guard(4,source,sc,XGL_N)&&xgl_guard(2,before,tc,XGL_N),"independent exact two-world C projection guards refused");
   if(!pc_portal_write(u,sc)||!matches(u,sc,tmp)||!pc_portal_write(e,tc)||!matches(e,tc,tmp)){
    need(pc_portal_write(u,source)&&pc_portal_write(e,before)&&matches(u,source,tmp)&&matches(e,before,tmp),"paired rollback failed");
    fail("paired stage failed, exact rollback recovered");
   }
   need(matches(u,sc,tmp)&&matches(e,tc,tmp),"native paired stage readback differs");
   dump(u,"ub-staged.bin");dump(e,"ee-staged.bin");staged=true;puts("STAGED both native PC views with full readback");continue;
  }
  if(!strcmp(op,"abort")){
   need(staged&&!arrived&&pc_portal_write(u,source)&&pc_portal_write(e,before)&&matches(u,source,tmp)&&matches(e,before,tmp),"paired exact rollback refused");
   puts("PASS exact paired rollback");break;
  }
  if(!strcmp(op,"commit")){
   char sha[65];uint8_t receipt[32];need(staged&&!arrived&&scanf("%4095s %64s",path,sha)==2,"durable isolated owner receipt required");
   owner_hash(path,sha,receipt);need(matches(u,sc,tmp)&&matches(e,tc,tmp),"paired staged peers changed");
   XgbaTardisDisarm(&u->device);u->device.tardis_walk_phase=1;s->configured=0;
   s->pending_source=4;s->pending_dest=2;s->pending_generation=1;s->warp_frames=WARP_TOTAL;s->inside_warp=true;
   while(s->warp_frames){
    if(WARP_TOTAL-s->warp_frames==WARP_SWITCH){need(pc_copy_snapshot(u,tmp,XGL_N)&&!memcmp(tmp+XGL_FA,sc+XGL_FA,FLASH),"packed source release lost at midpoint");dump(u,"ub-departure.bin");}
    warp_frame(s);
   }
   for(unsigned j=0;j<180&&e->device.tardis_inside;j++)hidden_frames(e,0,1);
   hidden_frames(e,0,30);need(!e->device.tardis_inside&&s->active==2&&s->generation==2,"native EE walkout refused");
   dep=input("ub-departure.bin",XGL_N);need(matches(u,dep,tmp),"packed source changed while dormant");
   dump(u,"ub-dormant.bin");dump(e,"ee-arrival.bin");arrived=true;puts("ARRIVED exact native UB->EE with released packed source slot");continue;
  }
  need(!frozen||arrived,"keep both contexts frozen during transaction");
  need(scanf("%4095s %u",path,&n)==2&&n&&n<=10000,"native controller arguments");unsigned key=keymask(path);need(key!=UINT32_MAX,"native controller key");
  if(!strcmp(op,"step"))hidden_frames(w,key,n);else if(!strcmp(op,"tap"))for(unsigned i=0;i<n;i++){hidden_frames(w,key,1);hidden_frames(w,0,24);}else fail("unknown operation");
 }
 free(before);free(tmp);free(source);free(sc);free(tc);free(dep);xgba_visual_close((struct XgbaVisual*)s);return 0;
}
