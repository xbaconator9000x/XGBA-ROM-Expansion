/* Private native RR PC custody witness; input untouched. */
#define XGBA_R40_EMBEDDED
#include "xgba_tardis_r40_three_resident.c"
static void rrshot(struct World*w,const char*path){
 FILE*f=fopen(path,"wbx");need(f!=NULL,"private LCD refused");
 fprintf(f,"P6\n%d %d\n255\n",W,H);
 for(unsigned i=0;i<W*H;i++){unsigned char p[3];rgb(w->lcd[i],p);need(fwrite(p,1,3,f)==3,"LCD write");}
 need(!fclose(f),"LCD close");
}
static void frame(struct World*w,unsigned key,unsigned count,const char*dir,unsigned*idx,unsigned*frames){
 for(unsigned i=0;i<count;i++){
  hidden_frames(w,key,1);++*frames;
  if(dir&&*dir&&*frames%4==0){char p[4096];int n=snprintf(p,sizeof(p),"%s/%06u.ppm",dir,(*idx)++);need(n>0&&n<(int)sizeof(p),"capture path");rrshot(w,p);}
 }
}
static void state(struct World*w){
 struct mCore*c=w->core;printf("MAP=%08x ",c->busRead32(c,0x02036dfcu));
 for(unsigned off=0x03005000;off<=0x03005020;off+=4){
  unsigned p=c->busRead32(c,off);if(p>=0x02000000&&p<=0x0203fff8&&(p&3u)==0&&c->busRead8(c,p+4)<=16&&c->busRead16(c,p)<128&&c->busRead16(c,p+2)<128)
   printf("PTR=%08x POS=%u,%u group=%u map=%u ",p,c->busRead16(c,p),c->busRead16(c,p+2),c->busRead8(c,p+4),c->busRead8(c,p+5));
 }
 puts("");fflush(stdout);
}
int main(int argc,char**argv){
 if(argc!=5)return 2;mLogSetDefaultLogger(&logger);setvbuf(stdout,NULL,_IOLBF,0);
 struct World w={0};w.rom=input(argv[1],32u<<20);hashcheck(w.rom,32u<<20,"26f4427e209f754ff235b6918b0e99177549374c254954594f796169ed4d8140");hashcheck(w.rom,32u<<20,argv[3]);w.flash=input(argv[2],FLASH);hashcheck(w.flash,FLASH,argv[4]);w.flash_size=FLASH;
 XgbaProviderSha256(w.rom,32u<<20,w.digest);mount(&w,6);w.core->rtc.override=RTC_FIXED;w.core->rtc.value=1797991200000LL;
 unsigned n,idx=0,frames=0;char op[16],arg[4096],dir[4096]={0};
 while(scanf("%15s",op)==1){
  if(!strcmp(op,"quit"))break;
  if(!strcmp(op,"p")){state(&w);continue;}
  if(!strcmp(op,"shot")){need(scanf("%4095s",arg)==1,"shot path");rrshot(&w,arg);continue;}
  if(!strcmp(op,"record")){need(scanf("%4095s",dir)==1,"directory");continue;}
  if(!strcmp(op,"stop")){*dir=0;continue;}
  if(!strcmp(op,"unchanged")){uint8_t*raw=flash_now(&w);need(!memcmp(raw,w.flash,FLASH),"RR private diagnostic Flash changed");free(raw);puts("PASS FLASH UNCHANGED");continue;}
  /* Ordinary native Flash may still be programming after field UI returns.
   * Capture only after a complete fixed extension + two unchanged snapshots.
   * Never restore, fill or rewrite native sectors from this witness. */
  if(!strcmp(op,"flash-settled")){need(scanf("%4095s",arg)==1,"save path");
   uint8_t*prior=NULL,*raw=NULL;bool complete=false;
   for(unsigned j=0;j<25;j++){
    frame(&w,0,240,"",&idx,&frames);raw=flash_now(&w);bool match=true;
    for(unsigned k=0;k<2;k++){
     unsigned off=(30+k)*4096,addr=k?0x0203d028u:0x0203c038u;
     for(unsigned a=0;a<4080;a++)if(raw[off+a]!=w.core->busRead8(w.core,addr+a)){match=false;break;}
     for(unsigned a=4080;a<4096;a++)if(raw[off+a])match=false;
    }
    if(match&&prior&&!memcmp(raw,prior,FLASH)&&memcmp(raw,w.flash,FLASH)){complete=true;break;}
    free(prior);prior=match?raw:NULL;if(!match)free(raw);raw=NULL;
   }
   need(complete&&raw&&private_bytes(arg,raw,FLASH),"native Save did not settle; no receipt written");
   showhash("native settled Flash",raw);free(prior);free(raw);continue;
  }
  if(!strcmp(op,"flash")){need(scanf("%4095s",arg)==1,"save path");uint8_t*raw=flash_now(&w);need(private_bytes(arg,raw,FLASH),"private save write");showhash("native Flash",raw);free(raw);continue;}
  if(!strcmp(op,"dump")){need(scanf("%4095s",arg)==1,"dump path");FILE*f=fopen(arg,"wbx");need(f!=NULL,"dump refused");for(unsigned a=0x02000000;a<0x02040000;a++){unsigned char v=w.core->busRead8(w.core,a);need(fwrite(&v,1,1,f)==1,"dump write");}need(!fclose(f),"dump close");continue;}
  need(scanf("%4095s %u",arg,&n)==2&&n&&n<=10000,"step args");unsigned key=keymask(arg);need(key!=UINT32_MAX,"key");
  if(!strcmp(op,"step"))frame(&w,key,n,dir,&idx,&frames);
  else if(!strcmp(op,"tap")){for(unsigned i=0;i<n;i++){frame(&w,key,1,dir,&idx,&frames);frame(&w,0,24,dir,&idx,&frames);}}
  else fail("unknown op");
  state(&w);
 }
 w.core->deinit(w.core);free(w.lcd);free(w.flash);free(w.rom);return 0;
}
