/* Exact isolated R184 Odyssey save -> original H&S cache return pilot. */
#define XGBA_RETURN_EMBEDDED
#include "xgba_hns_scoped_return.c"
#include "../integration/mgba/xgba_guest_live_guard.h"
int main(int argc,char**argv){
 if(argc!=5)return 2;setvbuf(stdout,NULL,_IOLBF,0);
 struct Session*s=calloc(1,sizeof*s);need(s!=NULL,"host allocation");mLogSetDefaultLogger(&logger);api_session=s;
 struct World*h=s->world+7,*o=s->world+5;
 h->rom=input(argv[1],32u<<20);h->flash=input(argv[2],FLASH);h->flash_size=FLASH;
 o->rom=input(argv[3],32u<<20);o->flash=input(argv[4],FLASH);o->flash_size=FLASH;
 pin(h->rom,32u<<20,"85d31bba501726e953a278b48c5d4902ab73ba3992c6270e510e79e75d88c15f");pin(h->flash,FLASH,"943adeb6234a08d67b3b64361fd057e8dc822cf40032784c2267097ab9faecaa");
 pin(o->rom,32u<<20,VIS_OD_ROM);pin(o->flash,FLASH,"a17938a3e3a3861b60ec83fcb4f902af22c9bb1ab4cabeb7419d8343ae5427f1");
 XgbaProviderSha256(h->rom,32u<<20,h->digest);XgbaProviderSha256(o->rom,32u<<20,o->digest);mount(h,7);mount(o,5);
 h->core->rtc.override=o->core->rtc.override=RTC_FIXED;h->core->rtc.value=o->core->rtc.value=1797991200000LL;
 need(seamless_odyssey(o),"native exact Odyssey field cold");
 hidden_frames(h,0,1000);hidden_frames(h,8,8);hidden_frames(h,0,90);hidden_frames(h,1,8);hidden_frames(h,0,180);hidden_frames(h,1,8);hidden_frames(h,0,200);hidden_frames(h,1,8);hidden_frames(h,0,240);
 hs_field(h,false);dump(h,"hns-cold.bin");
 h->device.tardis_walk_enabled=1;h->device.tardis_walk_phase=1;
 hidden_frames(h,64,8);hidden_frames(h,0,30);
 for(unsigned j=0;j<6&&!h->device.tardis_inside;j++){hidden_frames(h,1,1);hidden_frames(h,0,120);}
 hs_field(h,true);XgbaTardisDisarm(&h->device);dump(h,"hns-boarded.bin");
 uint8_t*before=input("hns-boarded.bin",XGL_N),*tmp=malloc(XGL_N),*src=NULL,*next=NULL,*departure=NULL;need(tmp!=NULL,"snapshot allocation");
 s->active=5;s->generation=6;s->seamless=true;o->warmed=o->entered=h->warmed=h->entered=true;
 o->device.tardis_walk_enabled=1;o->device.tardis_walk_phase=0;
 need(XgbaTardisArm(&o->device,o->digest,1u<<7,s->generation),"Odyssey Home Johto only arm");
 puts("READY exact Odyssey native home route");
 char op[16],arg[4096];unsigned n;bool frozen=false,staged=false,arrived=false;
 while(scanf("%15s",op)==1){
  struct World*w=arrived?h:o;
  if(!strcmp(op,"quit"))break;
  if(!strcmp(op,"snap")){need(scanf("%4095s",arg)==1,"snapshot path");dump(w,arg);continue;}
  if(!strcmp(op,"shot")){need(scanf("%4095s",arg)==1&&pc_copy_snapshot(w,tmp,XGL_N),"LCD snapshot");FILE*fp=fopen(arg,"wbx");need(fp!=NULL,"shot");fprintf(fp,"P6\n%d %d\n255\n",W,H);need(fwrite(tmp+XGL_N-W*H*3,1,W*H*3,fp)==W*H*3&&!fclose(fp),"shot");continue;}
  if(!strcmp(op,"request")){
   struct XgbaTardisRequest req;need(!frozen&&!arrived&&XgbaTardisTake(&o->device,&req)&&req.target==7&&req.generation==6&&!memcmp(req.source_sha256,o->digest,32)&&o->device.tardis_inside&&!XgbaTardisTake(&o->device,&req),"native Odyssey request refused");
   need(native_tardis_oam(o,5)>=0&&matches(h,before,tmp),"native OAM or dormant H&S changed");
   dump(o,"od-request.bin");dump(h,"hns-frozen.bin");src=input("od-request.bin",XGL_N);frozen=true;puts("FROZEN authenticated Odyssey native request and H&S target");continue;
  }
  if(!strcmp(op,"stage")){
   char hash[65];need(frozen&&!staged&&scanf("%4095s %64s",arg,hash)==2,"candidate path/hash");next=input(arg,XGL_N);pin(next,XGL_N,hash);
   need(!memcmp(before,next,XGL_N)&&xgba_hns_joint_guard(before,next,XGL_N)&&matches(o,src,tmp)&&matches(h,before,tmp),"independent H&S projection or exact peer refused");
   if(!pc_portal_write(h,next)||!matches(h,next,tmp)){need(pc_portal_write(h,before)&&matches(h,before,tmp),"native rollback failed");fail("native H&S projection refused");}
   need(matches(o,src,tmp),"Odyssey changed during stage");dump(h,"hns-staged.bin");staged=true;puts("STAGED");continue;
  }
  if(!strcmp(op,"commit")){
   char hash[65];uint8_t sha[32];need(staged&&!arrived&&scanf("%4095s %64s",arg,hash)==2,"durable owner path/hash");
   owner_hash(arg,hash,sha);need(matches(o,src,tmp)&&matches(h,next,tmp),"frozen native owner differs");
   XgbaTardisDisarm(&o->device);o->device.tardis_walk_phase=1;s->configured=0;
   s->pending_source=5;s->pending_dest=7;s->pending_generation=6;s->warp_frames=WARP_TOTAL;s->inside_warp=true;
   while(s->warp_frames){if(WARP_TOTAL-s->warp_frames==WARP_SWITCH){need(pc_copy_snapshot(o,tmp,XGL_N)&&!memcmp(tmp+XGL_FA,src+XGL_FA,FLASH),"source Flash changed at midpoint");dump(o,"od-departure.bin");}warp_frame(s);}
   for(unsigned j=0;j<180&&h->device.tardis_inside;j++)hidden_frames(h,0,1);
   hidden_frames(h,0,30);need(!h->device.tardis_inside&&s->active==7&&s->generation==7,"native H&S walkout refused");
   departure=input("od-departure.bin",XGL_N);need(matches(o,departure,tmp),"dormant Odyssey changed");
   dump(h,"hns-arrival.bin");dump(o,"od-dormant.bin");arrived=true;puts("ARRIVED native H&S from Odyssey, no reset");continue;
  }
  need(!frozen||arrived,"source frozen until committed");
  need(scanf("%4095s %u",arg,&n)==2&&n&&n<=10000,"controller arguments");unsigned key=keymask(arg);need(key!=UINT32_MAX,"key");
  if(!strcmp(op,"step"))hidden_frames(w,key,n);else if(!strcmp(op,"tap"))for(unsigned i=0;i<n;i++){hidden_frames(w,key,1);hidden_frames(w,0,24);}else fail("unknown operation");
 }
 free(before);free(tmp);free(src);free(next);free(departure);xgba_visual_close((struct XgbaVisual*)s);return 0;
}
