/* Independent title / Continue across four disposable native modern fixtures
 * for each one exact cart. No change to Flash, story flags, or owner. */
#define XGBA_RETURN_EMBEDDED
#include "xgba_hns_scoped_return.c"
static void verify_home(struct World*w){
 struct mCore*c=w->core;uint32_t sb=c->busRead32(c,0x030041d8);
 need(sb>=0x02000000&&sb<=0x02040000-0x3d00&&!(sb&3)&&c->busRead16(c,sb+4)==23&&c->busRead16(c,sb+6)==14&&
 !c->busRead16(c,sb+8)&&c->busRead32(c,0x03005bd8)==0x081974ed&&c->busRead32(c,0x03005bdc)==0x0819a0a1&&
 !w->device.tardis_inside&&short_oam(w)>=0,"exact H&S short-art field");
 need(c->busRead8(c,0x020342a4)==6,"all six expanded native H&S party slots");
}
static void verify_ee(struct World*w){
 struct mCore*c=w->core;hidden_frames(w,0,1000);
 need(c->busRead32(c,EE_MAIN+4)==0x0815f711u,"cold title");
 hidden_frames(w,8,8);hidden_frames(w,0,80);
 need(c->busRead32(c,EE_MAIN+4)==0x08211b61u,"cold intro menu");
 hidden_frames(w,8,8);hidden_frames(w,0,80);
 hidden_frames(w,1,8);hidden_frames(w,0,120);
 need(c->busRead32(c,EE_MAIN+4)==0x0817a3a9u,"native cold Continue selection");
 hidden_frames(w,1,1);hidden_frames(w,0,270);
 need(c->busRead32(c,EE_MAIN)==0x08191119u&&c->busRead32(c,EE_MAIN+4)==0x08193c89u,"native Oldale field callbacks");
 uint32_t sb=c->busRead32(c,EE_SB1_PTR);
 need(c->busRead16(c,sb)==10&&c->busRead16(c,sb+2)==2&&c->busRead8(c,sb+4)==2&&c->busRead8(c,sb+5)==2,"actual Oldale Center PC position");
 need(c->busRead8(c,EE_PARTY_COUNT)==6,"all six expanded native Emerald party slots");
}
int main(int argc,char**argv){
 if(argc!=11)return 2;
 unsigned world=atoi(argv[1]);need(world==2||world==7,"exact modern diagnostic world");
 mLogSetDefaultLogger(&logger);
 for(unsigned i=3;i<11;i+=2){
  struct Session*s=calloc(1,sizeof*s);need(s!=NULL,"native session");api_session=s;
  struct World*w=s->world+world;w->rom=input(argv[2],32u<<20);
  pin(w->rom,32u<<20,world==2?VIS_EE_ROM:"85d31bba501726e953a278b48c5d4902ab73ba3992c6270e510e79e75d88c15f");
  w->flash=input(argv[i],FLASH);w->flash_size=FLASH;
  XgbaProviderSha256(w->rom,32u<<20,w->digest);mount(w,world);
  w->core->rtc.override=RTC_FIXED;w->core->rtc.value=1797991200000LL;
  if(world==2)verify_ee(w);
  else{
   static const unsigned k[]={0,8,0,1,0,1,0,1,0},f[]={1000,8,90,8,180,8,200,8,240};
   for(unsigned j=0;j<9;j++)hidden_frames(w,k[j],f[j]);
   verify_home(w);
  }
  void*actual=NULL;size_t n=w->core->savedataClone(w->core,&actual);
  need(actual&&n==FLASH&&!memcmp(actual,w->flash,FLASH),"independent native cold exact Flash");free(actual);
  dump(w,argv[i+1]);printf("PASS modern native cold fixture %u %u\n",world,i/2);
  xgba_visual_close((struct XgbaVisual*)s);
 }
 return 0;
}
