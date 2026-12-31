#define XGBA_VISUAL_API 1
#define main coordinator_main
#include "xgba_tardis_coordinator.c"
#undef main
static void snap(struct World*w,const char*path){
 uint8_t*p=malloc(XGBA_PC_SNAPSHOT_BYTES);need(p&&pc_copy_snapshot(w,p,XGBA_PC_SNAPSHOT_BYTES),"native snapshot");need(private_bytes(path,p,XGBA_PC_SNAPSHOT_BYTES),"write private snapshot");free(p);
}
static void pin(const uint8_t*p,size_t n,const char*expected){char h[65];uint8_t sha[32];XgbaProviderSha256(p,n,sha);hex(sha,h);need(!strcmp(h,expected),"exact native diagnostic input");}
static void cold(struct World*w,uint8_t*rom,uint8_t*flash){
 w->rom=rom;w->flash=flash;w->flash_size=FLASH;XgbaProviderSha256(rom,profiles[2].size,w->digest);mount(w,2);w->core->rtc.override=RTC_FIXED;w->core->rtc.value=1797991200000LL;
 need(seamless_ee(w),"native EE cold field");void*actual=NULL;size_t n=w->core->savedataClone(w->core,&actual);need(actual&&n==FLASH&&!memcmp(actual,flash,FLASH),"exact native cold Flash");free(actual);
}
int main(int argc,char**argv){
 if(argc!=6)return 2;
 const char*mode=argv[1];need(!strcmp(mode,"box")||!strcmp(mode,"return"),"reviewed diagnostics only");
 uint8_t*rom=input(argv[2],profiles[2].size),*raw=input(argv[3],FLASH);
 pin(rom,profiles[2].size,visual_identity(2,false));
 pin(raw,FLASH,!strcmp(mode,"box")?"b67ad3eed544fc84fa8ce4c0cf57953d75ce1c1d4d6f240aee72cc7020e20cd4":"fed52f933f0dc15cf53576bad3a526ae4cb9a865dbbd5628309055053962dbeb");
 struct Session*s=calloc(1,sizeof*s);need(s,"allocate session");mLogSetDefaultLogger(&logger);api_session=s;
 struct World*w=s->world+2;cold(w,rom,raw);snap(w,argv[4]);puts("PASS candidate exact native cold");
 // Ordinary native Save control from historical EE witness. No RAM writes.
 hidden_frames(w,2,1);hidden_frames(w,0,100);hidden_frames(w,2,1);hidden_frames(w,0,100);
 hidden_frames(w,8,1);hidden_frames(w,0,100);
 for(int j=0;j<3;j++){hidden_frames(w,128,1);hidden_frames(w,0,20);}
 unsigned waits[]={120,120,500,600,150};
 for(int j=0;j<5;j++){hidden_frames(w,1,1);hidden_frames(w,0,waits[j]);}
 void*after=NULL;size_t n=w->core->savedataClone(w->core,&after);need(after&&n==FLASH&&memcmp(after,raw,FLASH),"ordinary native Save must change Flash");
 need(private_bytes(argv[5],after,FLASH),"private native saved bytes");
 struct Session*t=calloc(1,sizeof*t);need(t,"second independent native context");api_session=t;
 struct World*x=t->world+2;cold(x,rom,after);char path[512];need(snprintf(path,sizeof path,"%s.cold.bin",argv[5])<(int)sizeof(path),"output path");snap(x,path);
 puts("PASS ordinary native Save and independent cold reload");return 0;
}
