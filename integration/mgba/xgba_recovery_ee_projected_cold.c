#define XGBA_VISUAL_API 1
#define main coordinator_main
#include "xgba_tardis_coordinator.c"
#undef main
static void pin(const uint8_t*p,size_t n,const char*expected){char h[65];uint8_t sha[32];XgbaProviderSha256(p,n,sha);hex(sha,h);need(!strcmp(h,expected),"exact historical visual input");}
int main(int argc,char**argv){
 if(argc!=5)return 2;
 unsigned id=atoi(argv[1]);need(id==2,"reviewed Emerald-only projected fixture");
 struct Session*s=calloc(1,sizeof*s);need(s!=NULL,"host allocation");mLogSetDefaultLogger(&logger);api_session=s;
 struct World*w=s->world+id;w->rom=input(argv[2],profiles[id].size);w->flash=input(argv[3],FLASH);w->flash_size=FLASH;
 pin(w->rom,profiles[id].size,visual_identity(id,false));pin(w->flash,FLASH,"722ee2aa9dfe94f558f3ee5991e8384e49960fb10492b25927fbe080b589ea56");XgbaProviderSha256(w->rom,profiles[id].size,w->digest);w->gated=id==4;mount(w,id);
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
