#define main prior_trip_main
#include "xgba_tardis_first_trip.c"
#undef main
int main(int argc,char **argv){
 require(argc==4,"rom save output-dir");
 uint8_t *e=checked(argv[1],32u<<20,"44c7e3eafab19c39df7c39d54bafb78a1d9caf7c371244b6f5efb12cfd98d0d0");
 mColor *lcd=calloc(240*160,sizeof(mColor));mLogSetDefaultLogger(&trip_logger);
 struct mCore *c=mount(e,32u<<20,argv[2],lcd);c->rtc.override=RTC_FIXED;c->rtc.value=1797991200000LL;
 run(c,0,1000);run(c,8,1);run(c,0,100);run(c,1,1);run(c,0,150);run(c,1,1);run(c,0,150);run(c,1,1);run(c,0,300);
 unsigned key,frames;char line[128],path[4096];unsigned i=0;
 while(fgets(line,sizeof(line),stdin)){
  if(line[0]=='q')break;
  if(line[0]=='s'){
    void *f=NULL;size_t n=c->savedataClone(c,&f);
    snprintf(path,sizeof(path),"%s/save%04u.sav",argv[3],i++);FILE *o=fopen(path,"wbx");require(o&&f&&n==131072,"Flash snapshot");fwrite(f,1,n,o);fclose(o);free(f);continue;
  }
  if(line[0]=='p'){
    snprintf(path,sizeof(path),"%s/frame%04u.ppm",argv[3],i++);ppm(path,lcd);continue;
  }
  require(sscanf(line,"%u,%u",&key,&frames)==2,"keys,frames");run(c,key,frames);
 }
 c->deinit(c);free(e);free(lcd);return 0;
}
