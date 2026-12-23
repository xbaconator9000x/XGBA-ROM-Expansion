#define main prior_trip_main
#include "xgba_tardis_first_trip.c"
#undef main
int main(int argc,char **argv){
 require(argc>=5,"rom save output-dir rom-sha [key,frame]...");
 uint8_t *e=checked(argv[1],32u<<20,argv[4]);
 mColor *el=calloc(240*160,sizeof(mColor));require(el!=NULL,"LCD allocation");
 mLogSetDefaultLogger(&trip_logger);
 struct mCore *ee=mount(e,32u<<20,argv[2],el);ee->rtc.override=RTC_FIXED;ee->rtc.value=1797991200000LL;
 run(ee,0,1000);run(ee,8,1);run(ee,0,100);run(ee,1,1);run(ee,0,150);run(ee,1,1);run(ee,0,150);run(ee,1,1);run(ee,0,300);
 char p[4096];snprintf(p,sizeof(p),"%s/cold.ppm",argv[3]);ppm(p,el);
 for(int i=5;i<argc;i++){unsigned k,n;require(sscanf(argv[i],"%u,%u",&k,&n)==2,"sequence");run(ee,k,n);snprintf(p,sizeof(p),"%s/step%02d.ppm",argv[3],i-5);ppm(p,el);}
 ee->deinit(ee);free(e);free(el); return 0;
}
