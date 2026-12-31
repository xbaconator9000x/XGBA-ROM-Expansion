/* Isolated H&S -> exact FR native route using common guest live guard.
 * No source state injection; ordinary native Save and real portal request.
 * Source/target owner candidate published externally only after exact stage. */
#define XGBA_RETURN_EMBEDDED
#include "xgba_hns_scoped_return.c"
#include "../integration/mgba/xgba_guest_live_guard.h"
int main(int argc,char**argv){
 if(argc!=5)return 2;setvbuf(stdout,NULL,_IOLBF,0);
 struct Session*s=calloc(1,sizeof*s);need(s!=NULL,"host allocation");mLogSetDefaultLogger(&logger);api_session=s;
 struct World*h=s->world+7,*f=s->world+1;
 h->rom=input(argv[1],32u<<20);h->flash=input(argv[2],FLASH);h->flash_size=FLASH;
 f->rom=input(argv[3],16u<<20);f->flash=input(argv[4],FLASH);f->flash_size=FLASH;
 pin(h->rom,32u<<20,"85d31bba501726e953a278b48c5d4902ab73ba3992c6270e510e79e75d88c15f");
 pin(h->flash,FLASH,"e33d4183d4f20025ace6536b301972d538c8c34be90794315ff7ab0a557f8e3a");
 pin(f->rom,16u<<20,VIS_FR_ROM);pin(f->flash,FLASH,"021a2b121b474d013c01f8d68a43381fa8d1275a93362df7bc0f20b3b1e51cc1");
 XgbaProviderSha256(h->rom,32u<<20,h->digest);XgbaProviderSha256(f->rom,16u<<20,f->digest);mount(h,7);mount(f,1);
 h->core->rtc.override=f->core->rtc.override=RTC_FIXED;h->core->rtc.value=f->core->rtc.value=1797991200000LL;
 need(seamless_firered(f),"exact native FR guest field");
 f->device.tardis_walk_enabled=1;f->device.tardis_walk_phase=1;
 hidden_frames(f,2,1);hidden_frames(f,0,180);hidden_frames(f,64,1);hidden_frames(f,0,30);
 for(unsigned j=0;j<6&&!f->device.tardis_inside;j++){hidden_frames(f,1,1);hidden_frames(f,0,120);}
 need(f->device.tardis_inside&&native_tardis_oam(f,1)>=0,"FR exact native boarding failed");
 dump(f,"fr-boarded.bin");uint8_t*before=input("fr-boarded.bin",XGL_N);
 hidden_frames(h,0,1000);hidden_frames(h,8,8);hidden_frames(h,0,90);hidden_frames(h,1,8);hidden_frames(h,0,180);hidden_frames(h,1,8);hidden_frames(h,0,200);hidden_frames(h,1,8);hidden_frames(h,0,240);
 dump(h,"hns-cold.bin");s->active=7;s->generation=1;s->seamless=true;s->configured=(1u<<7)|(1u<<1);h->warmed=h->entered=f->warmed=f->entered=true;
 XgbaTardisDisarm(&f->device);
 char op[16],arg[4096];unsigned n;bool armed=false,frozen=false,staged=false,committed=false;
 uint8_t*src=NULL,*next=NULL,*tmp=malloc(XGL_N),*departure=NULL;need(tmp!=NULL,"snapshot allocation");
 puts("JOINED H&S source and native FR target; normal source Save required");
 while(scanf("%15s",op)==1){
  if(!strcmp(op,"quit"))break;
  if(!strcmp(op,"snap")){need(scanf("%4095s",arg)==1,"snapshot path");dump(committed?f:h,arg);continue;}
  if(!strcmp(op,"shot")){need(scanf("%4095s",arg)==1&&pc_copy_snapshot(committed?f:h,tmp,XGL_N),"LCD snapshot");FILE*fp=fopen(arg,"wbx");need(fp!=NULL,"shot");fprintf(fp,"P6\n%d %d\n255\n",W,H);need(fwrite(tmp+XGL_N-W*H*3,1,W*H*3,fp)==W*H*3&&!fclose(fp),"shot");continue;}
  if(!strcmp(op,"arm")){
   need(!armed&&pc_copy_snapshot(h,tmp,XGL_N),"source Save snapshot");
   const uint8_t*active=tmp+XGL_FA;const uint8_t*s1=native_section(active,1,0x08012025u);
   need(s1&&rd32(s1+0xffc)>6,"ordinary source native Save did not advance");
   hs_field(h,false);dump(h,"hns-portal-saved.bin");
   need(matches(f,before,tmp),"dormant FR changed");
   h->device.tardis_walk_enabled=1;h->device.tardis_walk_phase=0;
   need(XgbaTardisArm(&h->device,h->digest,1u<<1,s->generation),"native H&S FR arm");armed=true;puts("PASS ordinary source native Save; only FR route armed");continue;
  }
  if(!strcmp(op,"request")){
   struct XgbaTardisRequest req;need(armed&&!frozen&&!staged&&!committed&&XgbaTardisTake(&h->device,&req)&&req.target==1&&req.generation==1&&!memcmp(req.source_sha256,h->digest,32)&&h->device.tardis_inside,"native H&S FR request refused");
   need(!XgbaTardisTake(&h->device,&req),"duplicate request");
   hs_field(h,true);dump(h,"hns-request.bin");dump(f,"fr-frozen.bin");
   src=input("hns-request.bin",XGL_N);need(matches(f,before,tmp),"dormant FR changed");frozen=true;puts("FROZEN authenticated H&S native request and FR target");continue;
  }
  if(!strcmp(op,"stage")){
   char hash[65];need(frozen&&!staged&&scanf("%4095s %64s",arg,hash)==2,"candidate path/hash");
   next=input(arg,XGL_N);pin(next,XGL_N,hash);
   need(xgl_guard(1,before,next,XGL_N)&&matches(h,src,tmp)&&matches(f,before,tmp),"independent guest projection or actual frozen peer differs");
   if(!pc_portal_write(f,next)||!matches(f,next,tmp)){need(pc_portal_write(f,before)&&matches(f,before,tmp),"native rollback failed");fail("native projection refused");}
   need(matches(h,src,tmp),"source changed during stage");dump(f,"fr-staged.bin");staged=true;puts("PASS actual native FR staged readback; awaiting durable owner");continue;
  }
  if(!strcmp(op,"abort")){
   need(staged&&!committed&&pc_portal_write(f,before)&&matches(f,before,tmp)&&matches(h,src,tmp),"native rollback refused");puts("PASS exact native rollback");break;
  }
  if(!strcmp(op,"commit")){
   char hash[65];uint8_t sha[32];need(staged&&!committed&&scanf("%4095s %64s",arg,hash)==2,"durable owner path/hash");
   owner_hash(arg,hash,sha);need(matches(h,src,tmp)&&matches(f,next,tmp),"frozen native owner differs");
   XgbaTardisDisarm(&h->device);h->device.tardis_walk_phase=1;s->configured=0;s->pc_owned=false;s->pc_portal=false;s->pc_cold=false;
   s->pending_source=7;s->pending_dest=1;s->pending_generation=1;s->warp_frames=WARP_TOTAL;s->inside_warp=true;
   while(s->warp_frames){
    if(WARP_TOTAL-s->warp_frames==WARP_SWITCH){need(pc_copy_snapshot(h,tmp,XGL_N)&&!memcmp(tmp+XGL_FA,src+XGL_FA,FLASH),"actual source midpoint Flash differs");dump(h,"hns-departure.bin");}
    warp_frame(s);
   }
   for(unsigned j=0;j<180&&f->device.tardis_inside;j++)hidden_frames(f,0,1);
   hidden_frames(f,0,30);need(!f->device.tardis_inside&&s->active==1&&s->generation==2,"FR native walkout refused");
   departure=input("hns-departure.bin",XGL_N);need(matches(h,departure,tmp),"dormant source changed through walkout");
   dump(f,"fr-arrival.bin");dump(h,"hns-after.bin");committed=true;puts("PASS same resident FR context native walkout; no boot/reset/input injection");continue;
  }
  need(!frozen||committed,"frozen source until transaction resolve");
  need(scanf("%4095s %u",arg,&n)==2&&n&&n<=10000,"step arguments");unsigned key=keymask(arg);need(key!=UINT32_MAX,"key");
  if(!strcmp(op,"step"))hidden_frames(committed?f:h,key,n);else if(!strcmp(op,"tap"))for(unsigned i=0;i<n;i++){hidden_frames(committed?f:h,key,1);hidden_frames(committed?f:h,0,24);}else fail("unknown operation");
 }
 return 0;
}
