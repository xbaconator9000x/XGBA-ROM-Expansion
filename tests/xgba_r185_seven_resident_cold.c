/* R185: closed seven-resident startup. No routing, Save, or owner mutation. */
#define XGBA_RETURN_EMBEDDED
#include "xgba_hns_scoped_return.c"

static const char *const rom_pin[N+1]={
 [1]=VIS_FR_ROM,[2]=VIS_EE_ROM,
 [3]="0322c48dc6b29981edbe02f631194e4fcc194dc56ae426961888f82377157677",
 [4]=VIS_UB_ROM,[5]=VIS_OD_ROM,
 [6]="05155a60c4119d8b9705945d7235d47d736825d5426470212e233bd36ad6e232",
 [7]="85d31bba501726e953a278b48c5d4902ab73ba3992c6270e510e79e75d88c15f"};
static const char *const flash_pin[N+1]={
 [1]="4cdb8445ca1fed5639f5d7ad65795c5fff1867b5d69d35747f4e7a5b5e9fe116",
 [2]="c93b15a5c0935fc32edc86c3cd6bb002755dbb4892964849ba78edea9803cb88",
 [3]="7cb590238181969eeb7034d3a5b120fac62d7ba39e99bd82c6dbaf13b462819d",
 [4]="6dcb8fd89a20019d8b0acd9663664902e219c4e380840c99a1fee29dc66d91e4",
 [5]="6fc6a53a79759904ef66f2262f325f0abe3568fe5bad1c77946ba358a4915efb",
 [6]="ddb463e38512527f116013481acd16d4a5808a042e90d77276e0e1772b59ca6c",
 [7]="b8168fc8e7f6f705f653eae4c8d80239f590965de7b9e44b2916044d47363c42"};
static void scoped_continue(struct World*w,unsigned id){
 if(id==7){static const unsigned k[]={0,8,0,1,0,1,0,1,0},f[]={1000,8,90,8,180,8,200,8,240};for(unsigned i=0;i<9;i++)hidden_frames(w,k[i],f[i]);}
 else if(id==6){static const unsigned k[]={0,8,0,1,0,1,0,1,0,1,0},f[]={900,15,60,8,140,12,75,10,155,10,395};for(unsigned i=0;i<11;i++)hidden_frames(w,k[i],f[i]);}
 else {static const unsigned k[]={0,8,0,1,0,1,0,1,0,2,0},f[]={300,1,30,1,180,8,600,12,600,6,100};for(unsigned i=0;i<11;i++)hidden_frames(w,k[i],f[i]);}
}
int main(int argc,char**argv){
 if(argc!=1+2*N)return 2;
 setvbuf(stdout,NULL,_IOLBF,0);
 struct Session*s=calloc(1,sizeof*s);need(s!=NULL,"resident host allocation");
 mLogSetDefaultLogger(&logger);api_session=s;
 uint8_t*baseline[N+1]={0},*scratch=malloc(XGBA_PC_SNAPSHOT_BYTES);
 unsigned seq[]={7,3,6,1,2,4,5};need(scratch!=NULL,"snapshot allocation");
 for(unsigned j=0;j<N;j++){
  unsigned id=seq[j];struct World*w=s->world+id;
  w->rom=input(argv[2*id-1],profiles[id].size);
  w->flash=input(argv[2*id],FLASH);w->flash_size=FLASH;
  pin(w->rom,profiles[id].size,rom_pin[id]);pin(w->flash,FLASH,flash_pin[id]);
  XgbaProviderSha256(w->rom,profiles[id].size,w->digest);w->gated=id==4;
  mount(w,id);
  if(id!=4){w->core->rtc.override=RTC_FIXED;w->core->rtc.value=1797991200000LL;}
  if(id==3||id==6||id==7)scoped_continue(w,id);
  else need(id==1?seamless_firered(w):id==2?seamless_ee(w):id==4?seamless_unbound(w):seamless_odyssey(w),"reviewed guest native Continue");
  need((baseline[id]=malloc(XGBA_PC_SNAPSHOT_BYTES))&&pc_copy_snapshot(w,baseline[id],XGBA_PC_SNAPSHOT_BYTES),"native cold snapshot");
  pin(baseline[id]+XGBA_PC_FLASH_AT,FLASH,flash_pin[id]);
  char name[80];snprintf(name,sizeof name,"%s-cold.bin",profiles[id].name);
  need(private_bytes(name,baseline[id],XGBA_PC_SNAPSHOT_BYTES),"write private native cold proof");
  for(unsigned i=0;i<j;i++)need(matches(s->world+seq[i],baseline[seq[i]],scratch),"earlier resident context changed during peer admission");
 }
 /* Route authorization is deliberately absent. Advance only the reviewed
  * H&S native clock, then prove all six dormant peers remain frozen. */
 s->active=7;s->sealed=true;
 hidden_frames(s->world+7,0,120);
 for(unsigned i=1;i<7;i++)need(matches(s->world+i,baseline[i],scratch),"dormant peer changed while H&S was active");
 need(pc_copy_snapshot(s->world+7,scratch,XGBA_PC_SNAPSHOT_BYTES),"active H&S final snapshot");
 pin(scratch+XGBA_PC_FLASH_AT,FLASH,flash_pin[7]);
 need(private_bytes("heart-soul-active-after.bin",scratch,XGBA_PC_SNAPSHOT_BYTES),"write private H&S final proof");
 puts("PASS one host, seven exact native contexts, H&S advanced, six dormant peers byte-identical");
 for(unsigned i=1;i<=N;i++)free(baseline[i]);free(scratch);xgba_visual_close((struct XgbaVisual*)s);return 0;
}
