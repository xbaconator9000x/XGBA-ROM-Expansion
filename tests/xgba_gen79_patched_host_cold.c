#define XGBA_VISUAL_API 1
#define main coordinator_main
#include "../integration/mgba/xgba_tardis_coordinator.c"
#undef main
static void pin(const uint8_t*p,size_t n,const char*expected){char h[65];uint8_t sha[32];XgbaProviderSha256(p,n,sha);hex(sha,h);need(!strcmp(h,expected),"exact Gen79 input");}
int main(int argc,char**argv){
 if(argc!=7)return 2;
 static const unsigned ids[]={7,3,6};
 static const char*romsha[]={"85d31bba501726e953a278b48c5d4902ab73ba3992c6270e510e79e75d88c15f","0322c48dc6b29981edbe02f631194e4fcc194dc56ae426961888f82377157677","05155a60c4119d8b9705945d7235d47d736825d5426470212e233bd36ad6e232"};
 static const char*flashsha[]={"b8168fc8e7f6f705f653eae4c8d80239f590965de7b9e44b2916044d47363c42","7cb590238181969eeb7034d3a5b120fac62d7ba39e99bd82c6dbaf13b462819d","ddb463e38512527f116013481acd16d4a5808a042e90d77276e0e1772b59ca6c"};
 static const char*names[]={"hns-patched.bin","gg-patched.bin","rr-patched.bin"};
 struct Session*s=calloc(1,sizeof *s);need(s!=NULL,"host allocation");mLogSetDefaultLogger(&logger);api_session=s;
 for(unsigned j=0;j<3;j++){
  unsigned id=ids[j];struct World*w=s->world+id;
  w->rom=input(argv[1+j*2],32u<<20);w->flash=input(argv[2+j*2],FLASH);w->flash_size=FLASH;
  pin(w->rom,32u<<20,romsha[j]);pin(w->flash,FLASH,flashsha[j]);XgbaProviderSha256(w->rom,32u<<20,w->digest);mount(w,id);
  w->core->rtc.override=RTC_FIXED;w->core->rtc.value=1797991200000LL;
  if(id==7){static const unsigned k[]={0,8,0,1,0,1,0,1,0},f[]={1000,8,90,8,180,8,200,8,240};for(unsigned i=0;i<9;i++)hidden_frames(w,k[i],f[i]);}
  else if(id==6){static const unsigned k[]={0,8,0,1,0,1,0,1,0,1,0},f[]={900,15,60,8,140,12,75,10,155,10,395};for(unsigned i=0;i<11;i++)hidden_frames(w,k[i],f[i]);}
  else{hidden_frames(w,0,300);hidden_frames(w,8,1);hidden_frames(w,0,30);hidden_frames(w,1,1);hidden_frames(w,0,180);hidden_frames(w,1,8);hidden_frames(w,0,600);hidden_frames(w,1,12);hidden_frames(w,0,600);hidden_frames(w,2,6);hidden_frames(w,0,100);}
  uint8_t*p=malloc(XGBA_PC_SNAPSHOT_BYTES);need(p&&pc_copy_snapshot(w,p,XGBA_PC_SNAPSHOT_BYTES),"native snapshot");pin(p+XGBA_PC_FLASH_AT,FLASH,flashsha[j]);need(private_bytes(names[j],p,XGBA_PC_SNAPSHOT_BYTES),"cold output");free(p);printf("world %u exact native cold Flash\n",id);fflush(stdout);
 }
 return 0;
}
