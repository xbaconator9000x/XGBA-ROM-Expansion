/* Four resident native adapter pilot. Exact startup native saves, explicit
 * unmodified phonebox requests, independent frozen guest stage and atomic
 * owner receipt. No native memory writes other than reviewed candidate stage.
 * Diagnostic outcome does not authorize unreviewed species/items/routes. */
#define XGBA_RETURN_EMBEDDED
#include "xgba_hns_scoped_return.c"
#include "../integration/mgba/xgba_guest_live_guard.h"
static void labeled(struct World*w,const char*prefix,const char*kind,unsigned leg){
 char name[128];snprintf(name,sizeof name,"%s-%u-%s.bin",prefix,leg,kind);dump(w,name);
}
static bool field(unsigned id,struct World*w){
 struct mCore*c=w->core;
 return id==2?c->busRead32(c,0x030066d0)==0x08191119&&c->busRead32(c,0x030066d4)==0x08193c89:
 c->busRead32(c,0x030030f0)==0x08056535&&c->busRead32(c,0x030030f4)==0x080565b5;
}
int main(int argc,char**argv){
 if(argc!=9)return 2;setvbuf(stdout,NULL,_IOLBF,0);
 struct Session*s=calloc(1,sizeof*s);need(s!=NULL,"host allocation");mLogSetDefaultLogger(&logger);api_session=s;
 const unsigned ids[]={1,2,4,5};
 const char*flashsha[]={"ba92bbca429769da400d015fb8a4bb337a062d2e322bf2e55c9ebb7346052b68","722ee2aa9dfe94f558f3ee5991e8384e49960fb10492b25927fbe080b589ea56","1f921d0b94311525fe93b7817b8fbbadb6aa17f90a7b8a0af24e191221e3a7d2","aee3f43ca806b6cddc77b55311bb08f0eda6af4f8dcf613a2021995edcd5ac65"};
 uint8_t*before[8]={0},*src=NULL,*next=NULL,*tmp=malloc(XGL_N),*departure=malloc(XGL_N);need(tmp&&departure,"snapshot allocation");
 for(unsigned i=0;i<4;i++){
  unsigned id=ids[i];struct World*w=s->world+id;w->rom=input(argv[1+2*i],profiles[id].size);w->flash=input(argv[2+2*i],FLASH);w->flash_size=FLASH;
  pin(w->rom,profiles[id].size,visual_identity(id,false));pin(w->flash,FLASH,flashsha[i]);XgbaProviderSha256(w->rom,profiles[id].size,w->digest);w->gated=id==4;mount(w,id);
  if(id!=4){w->core->rtc.override=RTC_FIXED;w->core->rtc.value=1797991200000LL;}
  need(id==1?seamless_firered(w):id==2?seamless_ee(w):id==4?seamless_unbound(w):seamless_odyssey(w),"native prewarm exact field");
  if(i){w->device.tardis_walk_enabled=1;w->device.tardis_walk_phase=1;
   if(id!=4){hidden_frames(w,64,8);hidden_frames(w,0,30);}
   for(unsigned j=0;j<6&&!w->device.tardis_inside;j++){hidden_frames(w,1,1);hidden_frames(w,0,120);}
   need(w->device.tardis_inside&&native_tardis_oam(w,id)>=0,"native destination boarding");
   XgbaTardisDisarm(&w->device);
  }
  before[id]=malloc(XGL_N);need(before[id]&&pc_copy_snapshot(w,before[id],XGL_N)&&!memcmp(before[id]+XGL_FA,w->flash,FLASH),"native startup snapshot");
  labeled(w,profiles[id].name,"startup",0);w->warmed=w->entered=true;
 }
 s->active=1;s->generation=3;s->seamless=true;s->configured=0;
 unsigned leg=0,target=0;bool armed=false,frozen=false,staged=false;
 bool visited[8]={0};visited[1]=true;
 puts("READY native four resident contexts");
 char op[16],arg[4096],name[128];unsigned n;
 while(scanf("%15s",op)==1){
  struct World*w=s->world+s->active;
  if(!strcmp(op,"quit"))break;
  if(!strcmp(op,"snap")){need(scanf("%4095s",arg)==1,"snapshot path");dump(w,arg);continue;}
  if(!strcmp(op,"shot")){need(scanf("%4095s",arg)==1&&pc_copy_snapshot(w,tmp,XGL_N),"LCD snapshot");FILE*fp=fopen(arg,"wbx");need(fp!=NULL,"shot");fprintf(fp,"P6\n%d %d\n255\n",W,H);need(fwrite(tmp+XGL_N-W*H*3,1,W*H*3,fp)==W*H*3&&!fclose(fp),"shot");continue;}
  if(!strcmp(op,"arm")){
   need(!armed&&!frozen&&!staged&&scanf("%u",&target)==1&&(target==2||target==4||target==5)&&!visited[target],"reviewed unused pilot target");
   need(field(s->active,w)&&native_tardis_oam(w,s->active)>=0&&!w->device.tardis_inside&&matches(s->world+target,before[target],tmp),"native source field or dormant target changed");
   w->device.tardis_walk_enabled=1;w->device.tardis_walk_phase=0;
   need(XgbaTardisArm(&w->device,w->digest,1u<<target,s->generation),"native exact route arm");
   leg++;armed=true;labeled(w,profiles[s->active].name,"arm",leg);puts("ARMED");continue;
  }
  if(!strcmp(op,"request")){
   struct XgbaTardisRequest req;need(armed&&!frozen&&!staged&&XgbaTardisTake(&w->device,&req)&&req.target==target&&req.generation==s->generation&&!memcmp(req.source_sha256,w->digest,32)&&w->device.tardis_inside,"native actual request refused");
   need(!XgbaTardisTake(&w->device,&req)&&field(s->active,w)&&native_tardis_oam(w,s->active)>=0,"duplicate request or native field refused");
   src=malloc(XGL_N);need(src&&pc_copy_snapshot(w,src,XGL_N)&&matches(s->world+target,before[target],tmp),"native frozen pair");
   labeled(w,profiles[s->active].name,"request",leg);labeled(s->world+target,profiles[target].name,"frozen",leg);
   frozen=true;puts("FROZEN");continue;
  }
  if(!strcmp(op,"stage")){
   char hash[65];need(frozen&&!staged&&scanf("%4095s %64s",arg,hash)==2,"candidate path/hash");
   next=input(arg,XGL_N);pin(next,XGL_N,hash);
   struct World*d=s->world+target;
   need(xgl_guard(target,before[target],next,XGL_N)&&matches(w,src,tmp)&&matches(d,before[target],tmp),"independent native projection or frozen peers differ");
   if(!pc_portal_write(d,next)||!matches(d,next,tmp)){need(pc_portal_write(d,before[target])&&matches(d,before[target],tmp),"native rollback failed");fail("native stage refused");}
   need(matches(w,src,tmp),"source changed during stage");labeled(d,profiles[target].name,"staged",leg);staged=true;puts("STAGED");continue;
  }
  if(!strcmp(op,"abort")){
   need(staged&&pc_portal_write(s->world+target,before[target])&&matches(s->world+target,before[target],tmp)&&matches(w,src,tmp),"native rollback refused");puts("ROLLED BACK");break;
  }
  if(!strcmp(op,"commit")){
   char hash[65];uint8_t sha[32];need(staged&&scanf("%4095s %64s",arg,hash)==2,"durable owner receipt");
   owner_hash(arg,hash,sha);need(matches(w,src,tmp)&&matches(s->world+target,next,tmp),"frozen owner peers differ");
   unsigned old=s->active;uint64_t gen=s->generation;XgbaTardisDisarm(&w->device);w->device.tardis_walk_phase=1;
   s->configured=0;s->pc_owned=false;s->pc_portal=false;s->pc_cold=false;s->pending_source=old;s->pending_dest=target;s->pending_generation=gen;s->warp_frames=WARP_TOTAL;s->inside_warp=true;
   while(s->warp_frames){if(WARP_TOTAL-s->warp_frames==WARP_SWITCH){need(pc_copy_snapshot(w,departure,XGL_N)&&!memcmp(departure+XGL_FA,src+XGL_FA,FLASH),"source midpoint Flash changed");labeled(w,profiles[old].name,"departure",leg);}warp_frame(s);}
   struct World*d=s->world+target;for(unsigned j=0;j<180&&d->device.tardis_inside;j++)hidden_frames(d,0,1);
   hidden_frames(d,0,30);need(!d->device.tardis_inside&&s->active==target&&s->generation==gen+1&&matches(w,departure,tmp),"native walkout or dormant source differs");
   labeled(d,profiles[target].name,"arrival",leg);labeled(w,profiles[old].name,"dormant",leg);
   visited[target]=true;free(src);free(next);src=next=NULL;armed=frozen=staged=false;target=0;puts("ARRIVED native same resident context");continue;
  }
  need(!frozen,"frozen source until resolve");need(scanf("%4095s %u",arg,&n)==2&&n&&n<=10000,"controller arguments");unsigned key=keymask(arg);need(key!=UINT32_MAX,"key");
  if(!strcmp(op,"step"))hidden_frames(w,key,n);else if(!strcmp(op,"tap"))for(unsigned i=0;i<n;i++){hidden_frames(w,key,1);hidden_frames(w,0,24);}else fail("unknown operation");
 }
 return 0;
}
