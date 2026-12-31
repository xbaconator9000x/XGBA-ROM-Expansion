/* Independent cold Continue of a native R186 New Bark ordinary Save. */
#define XGBA_RETURN_EMBEDDED
#include "xgba_hns_scoped_return.c"
int main(int argc,char**argv){
 if(argc!=4)return 2;
 struct Session*s=calloc(1,sizeof*s);need(s!=NULL,"host allocation");mLogSetDefaultLogger(&logger);api_session=s;
 struct World*h=s->world+7;h->rom=input(argv[1],32u<<20);h->flash=input(argv[2],FLASH);h->flash_size=FLASH;
 pin(h->rom,32u<<20,"85d31bba501726e953a278b48c5d4902ab73ba3992c6270e510e79e75d88c15f");
 pin(h->flash,FLASH,"b712a6490f814c4b888b9d2ead9ca9f8f576eccaa44aea12dae47e0d9360a7fc");
 XgbaProviderSha256(h->rom,32u<<20,h->digest);mount(h,7);h->core->rtc.override=RTC_FIXED;h->core->rtc.value=1797991200000LL;
 static const unsigned k[]={0,8,0,1,0,1,0,1,0},f[]={1000,8,90,8,180,8,200,8,240};
 for(unsigned i=0;i<9;i++)hidden_frames(h,k[i],f[i]);
 hs_field(h,false);
 void*actual=NULL;size_t n=h->core->savedataClone(h->core,&actual);
 need(actual&&n==FLASH&&!memcmp(actual,h->flash,FLASH),"independent native cold exact Flash");free(actual);
 dump(h,argv[3]);puts("PASS independent H&S cold Continue after ordinary Save");xgba_visual_close((struct XgbaVisual*)s);return 0;
}
