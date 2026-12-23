#include <fcntl.h>
#define main oldmain
#include "xgba_tardis_first_trip.c"
#undef main
static void loc(struct mCore *c) {
 fprintf(stderr,"layout=%08x", c->busRead32(c,0x02036dfc));
 for(unsigned a=0x03005000;a<=0x03005020;a+=4){
   unsigned p=c->busRead32(c,a);
   if(p<0x02000000||p>0x0203fff8||(p&3u))continue;
   fprintf(stderr," %08x->%08x=(%d,%d;%d,%d)",a,p,c->busRead16(c,p),c->busRead16(c,p+2),c->busRead8(c,p+4),c->busRead8(c,p+5));
 }
 fputc('\n',stderr);
}
int main(int argc,char **argv) {
 require(argc>=5,"ROM out-prefix state-or-none-or-flash:path output-flash-or-none [key:frames ...]");
 mLogSetDefaultLogger(&trip_logger);
 struct mCore *c=GBACoreCreate();require(c&&c->init(c),"core");
 static mColor lcd[240*160];c->setVideoBuffer(c,lcd,240);mCoreInitConfig(c,NULL);
 struct VFile *vf=VFileOpen(argv[1],O_RDONLY);require(vf&&c->loadROM(c,vf),"rom");
 if (!strncmp(argv[3],"flash:",6)) require(mCoreLoadSaveFile(c,argv[3]+6,false),"mount native Flash");
 c->reset(c);
 size_t sz=c->stateSize(c); void *state=malloc(sz);require(state!=NULL,"state alloc");
 if(strcmp(argv[3],"none")&&strncmp(argv[3],"flash:",6)){FILE *f=fopen(argv[3],"rb");require(f&&fread(state,1,sz,f)==sz,"read state");fclose(f);require(c->loadState(c,state),"restore state");}
 loc(c);
 for(int i=5;i<argc;i++){
   unsigned k,n;require(sscanf(argv[i],"%u:%u",&k,&n)==2,"action");run(c,k,n);loc(c);
 }
 char p[4096];snprintf(p,sizeof(p),"%s.ppm",argv[2]);ppm(p,lcd);
 snprintf(p,sizeof(p),"%s.state",argv[2]);FILE *f=fopen(p,"wbx");require(f&&c->saveState(c,state)&&fwrite(state,1,sz,f)==sz&&!fclose(f),"save test state");
 if (strcmp(argv[4],"none")) {
   void *flash = NULL; size_t n=c->savedataClone(c,&flash);
   fprintf(stderr,"Flash clone length %zu\n",n);require(n==131072&&flash,"128 KiB Flash clone");
   FILE *f=fopen(argv[4],"wbx");require(f&&fwrite(flash,1,n,f)==n&&!fclose(f),"save Flash evidence");free(flash);
 }
 c->deinit(c);free(state);
}
