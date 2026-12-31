#define XGBA_VISUAL_API 1
#define main coordinator_main
#include "xgba_tardis_coordinator.c"
#undef main
static void pin(const uint8_t*p,size_t n,const char*expected){char h[65];uint8_t sha[32];XgbaProviderSha256(p,n,sha);hex(sha,h);need(!strcmp(h,expected),"exact historical visual input");}
int main(int argc,char**argv){
 if(argc!=5)return 2;
 unsigned id=atoi(argv[1]);need(id==1||id==4||id==5,"reviewed missing world only");
 struct Session*s=calloc(1,sizeof*s);need(s!=NULL,"host allocation");mLogSetDefaultLogger(&logger);api_session=s;
 struct World*w=s->world+id;w->rom=input(argv[2],profiles[id].size);w->flash=input(argv[3],FLASH);w->flash_size=FLASH;
 pin(w->rom,profiles[id].size,visual_identity(id,false));pin(w->flash,FLASH,id==1?"021a2b121b474d013c01f8d68a43381fa8d1275a93362df7bc0f20b3b1e51cc1":id==4?"1f921d0b94311525fe93b7817b8fbbadb6aa17f90a7b8a0af24e191221e3a7d2":"aee3f43ca806b6cddc77b55311bb08f0eda6af4f8dcf613a2021995edcd5ac65");XgbaProviderSha256(w->rom,profiles[id].size,w->digest);w->gated=id==4;mount(w,id);
 if(id!=4){w->core->rtc.override=RTC_FIXED;w->core->rtc.value=1797991200000LL;}
 need(id==1?seamless_firered(w):id==2?seamless_ee(w):id==4?seamless_unbound(w):seamless_odyssey(w),"exact historical cold native field");
 void*actual=NULL;size_t n=w->core->savedataClone(w->core,&actual);need(actual&&n==FLASH&&!memcmp(actual,w->flash,FLASH),"exact cold Flash");free(actual);
 uint8_t*p=malloc(XGBA_PC_SNAPSHOT_BYTES);need(p&&pc_copy_snapshot(w,p,XGBA_PC_SNAPSHOT_BYTES),"native snapshot");need(private_bytes(argv[4],p,XGBA_PC_SNAPSHOT_BYTES),"cold snapshot");free(p);
 w->device.tardis_walk_enabled=1;w->device.tardis_walk_phase=1;
 if(id==1){hidden_frames(w,2,1);hidden_frames(w,0,180);hidden_frames(w,64,1);hidden_frames(w,0,30);}
 else if(id!=4){hidden_frames(w,64,8);hidden_frames(w,0,30);}
 for(unsigned j=0;j<6&&!w->device.tardis_inside;j++){hidden_frames(w,1,1);hidden_frames(w,0,120);}
 need(w->device.tardis_inside&&native_tardis_oam(w,id)>=0,"native boarding exact historical visual context");
 actual=NULL;n=w->core->savedataClone(w->core,&actual);need(actual&&n==FLASH&&!memcmp(actual,w->flash,FLASH),"native Flash unchanged after boarding");free(actual);
 printf("PASS COLD_VISUAL_RUNTIME world=%s native_field=1 boarding=1 flash_unchanged=1 exact_visual_hash=1\n",profiles[id].name);fflush(stdout);return 0;
}
