#define main prior_trip_main
#include "xgba_tardis_first_trip.c"
#undef main
int main(int argc,char **argv){
 require(argc>=6,"rom save output-dir rom-sha [key,frame]...");
 int is_fr=strcmp(argv[5],"fr")==0;size_t size=is_fr?16u<<20:32u<<20;uint8_t *e=checked(argv[1],size,argv[4]);
 mColor *el=calloc(240*160,sizeof(mColor));require(el!=NULL,"LCD allocation");
 mLogSetDefaultLogger(&trip_logger);
 struct mCore *ee=mount(e,size,argv[2],el);ee->rtc.override=RTC_FIXED;ee->rtc.value=1797991200000LL;
 uint8_t sha[32];XgbaProviderSha256(e,size,sha);struct XgbaMgbaProviderV1 provider={.abi_version=1,.struct_size=sizeof(provider),.lookup=deny_lookup,.read=deny_read};strcpy(provider.source_id,"selected-placement");memcpy(provider.source_sha256,sha,32);
 struct XgbaGbaDevice dev;require(!XgbaDeviceInit(&dev,&provider,1,provider.source_id,sha),"provider init");((struct GBA*)ee->board)->xgbaDevice=&dev;require(XgbaTardisArm(&dev,sha,1u<<(is_fr?2:1),1),"arm selected destination");
 run(ee,0,1000);run(ee,8,1);run(ee,0,100);run(ee,1,1);run(ee,0,150);if(size==16u<<20){run(ee,8,8);run(ee,0,60);run(ee,1,8);run(ee,0,260);run(ee,1,1);run(ee,0,300);run(ee,2,1);run(ee,0,400);}else{run(ee,1,1);run(ee,0,150);run(ee,1,1);run(ee,0,300);}
 char p[4096];snprintf(p,sizeof(p),"%s/cold.ppm",argv[3]);ppm(p,el);
 for(int i=6;i<argc;i++){unsigned k,n;require(sscanf(argv[i],"%u,%u",&k,&n)==2,"sequence");run(ee,k,n);snprintf(p,sizeof(p),"%s/step%02d.ppm",argv[3],i-6);ppm(p,el);}
 struct XgbaTardisRequest q={0};require(XgbaTardisTake(&dev,&q)&&q.target==(is_fr?2:1)&&q.generation==1&&!memcmp(q.source_sha256,sha,32),"native selected-location guest request");require(!XgbaTardisTake(&dev,&q),"take once");XgbaTardisDisarm(&dev);((struct GBA*)ee->board)->xgbaDevice=NULL;ee->deinit(ee);free(e);free(el);puts("PASS_NATIVE_SELECTED_LOCATION_REQUEST");return 0;
}
