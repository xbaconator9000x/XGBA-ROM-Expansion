/* Private native test of a reviewed Python bag plan. No common host changes.
 * Volatile input only; snapshot and plan are exact hash-bound diagnostic files. */
#include <mgba/internal/arm/arm.h>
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
#define SNAP_HEAD 84u
#define RAM_LEN 0x40000u
static void put32le(uint8_t*p,uint32_t n){for(unsigned i=0;i<4;i++)p[i]=(uint8_t)(n>>(8*i));}
static uint8_t *snapshot(struct World*w){
 struct mCore*c=w->core;uint8_t*p=malloc(SNAP_HEAD+RAM_LEN);need(p!=NULL,"snapshot allocation");
 memcpy(p,"XGBS",4);memcpy(p+4,w->digest,32);uint8_t *v=flash_now(w);XgbaProviderSha256(v,FLASH,p+36);free(v);
 for(unsigned i=0;i<4;i++)put32le(p+68+4*i,c->busRead32(c,i==0?0x03005008u:i==1?0x0300500cu:i==2?0x030030f0u:0x030030f4u));
 for(unsigned i=0;i<RAM_LEN;i++)p[SNAP_HEAD+i]=c->busRead8(c,0x02000000u+i);
 return p;
}
static void snapfile(struct World*w,const char*path){uint8_t*p=snapshot(w);need(private_bytes(path,p,SNAP_HEAD+RAM_LEN),"snapshot file");free(p);}
static bool within(uint32_t a,uint32_t b,uint32_t size){return a>=b&&a-b<size;}
static bool allowed(unsigned route,uint32_t a,uint32_t sb1,bool pair){
 if(pair&&(within(a,sb1+0x38u,200u)||within(a,0x02024284u,200u)))return true;
 if(route==3)return within(a,sb1+0x430u,13u*4);
 return route==6&&(within(a,0x0203bb20u,450u*4)||within(a,0x0203c354u,50u*4));
}
static bool trial(struct World*w,unsigned route,const uint8_t*plan,unsigned n,const uint8_t*old,const uint8_t*next,const uint8_t*expected,bool pair){
 struct mCore*c=w->core;uint8_t*actual=snapshot(w);bool valid=!memcmp(actual,expected,SNAP_HEAD+RAM_LEN);
 free(actual);if(!valid)return false;
 uint8_t h[32];XgbaProviderSha256(old,FLASH,h);if(memcmp(h,plan+4,32))return false;
 XgbaProviderSha256(next,FLASH,h);if(memcmp(h,plan+36,32))return false;
 XgbaProviderSha256(expected,SNAP_HEAD+RAM_LEN,h);if(memcmp(h,plan+68,32))return false;
 uint32_t sb1=rd32(expected+68);
 for(unsigned i=0;i<n;i++){const uint8_t*r=plan+104+8*i;uint32_t a=rd32(r);
  if(!allowed(route,a,sb1,pair)||r[4]==r[5]||r[6]||r[7]||c->busRead8(c,a)!=r[4])return false;
  for(unsigned j=0;j<i;j++)if(a==rd32(plan+104+8*j))return false;
 }
 return true;
}
int main(int argc,char**argv){
 if(argc!=6)return 2;mLogSetDefaultLogger(&logger);setvbuf(stdout,NULL,_IOLBF,0);
 struct World w={0};unsigned route=(unsigned)atoi(argv[5]);need(route==3||route==6,"route");
 w.rom=input(argv[1],32u<<20);hashcheck(w.rom,32u<<20,argv[3]);w.flash=input(argv[2],FLASH);hashcheck(w.flash,FLASH,argv[4]);w.flash_size=FLASH;
 XgbaProviderSha256(w.rom,32u<<20,w.digest);mount(&w,route);w.core->rtc.override=RTC_FIXED;w.core->rtc.value=1797991200000LL;
 struct mCore*c=w.core;unsigned n,idx=0,frames=0;char op[16],arg[4096],dir[4096]={0};
 while(scanf("%15s",op)==1){
  if(!strcmp(op,"quit"))break;
  if(!strcmp(op,"snap")){need(scanf("%4095s",arg)==1,"snap path");snapfile(&w,arg);puts("SNAP READY");continue;}
  if(!strcmp(op,"shot")){need(scanf("%4095s",arg)==1,"shot path");rrshot(&w,arg);continue;}
  if(!strcmp(op,"apply")||!strcmp(op,"applypair")){
   bool pair=!strcmp(op,"applypair");
   char pp[4096],sp[4096],np[4096];need(scanf("%4095s %4095s %4095s %u",pp,sp,np,&n)==4&&n&&n<=1600,"plan input");
   uint8_t*p=input(pp,104+8*n),*expect=input(sp,SNAP_HEAD+RAM_LEN),*next=input(np,FLASH);
   need(!memcmp(p,"XGBP",4)&&rd32(p+100)==n,"plan format");
   need(trial(&w,route,p,n,w.flash,next,expect,pair),"stale native plan");
   /* Deliberately perturb a live byte, require full snapshot rejection, restore. */
   uint32_t a=rd32(p+104);uint8_t v=c->busRead8(c,a);c->busWrite8(c,a,v^1);
   need(!trial(&w,route,p,n,w.flash,next,expect,pair),"stale snapshot accepted");c->busWrite8(c,a,v);
   need(trial(&w,route,p,n,w.flash,next,expect,pair),"restored plan refused");
   need(c->savedataRestore(c,next,FLASH,true),"restore projected Flash");
   uint8_t*expected_after=malloc(SNAP_HEAD+RAM_LEN);need(expected_after!=NULL,"post snapshot allocation");memcpy(expected_after,expect,SNAP_HEAD+RAM_LEN);
   XgbaProviderSha256(next,FLASH,expected_after+36);
   for(unsigned i=0;i<n;i++){const uint8_t*r=p+104+8*i;uint32_t at=rd32(r);c->busWrite8(c,at,r[5]);expected_after[SNAP_HEAD+at-0x02000000u]=r[5];}
   uint8_t*observed=snapshot(&w);need(!memcmp(expected_after,observed,SNAP_HEAD+RAM_LEN),"live apply readback mismatch");free(observed);
   /* Roll back both Flash and RAM before normal execution resumes. */
   need(c->savedataRestore(c,w.flash,FLASH,true),"rollback Flash");
   for(unsigned i=0;i<n;i++){const uint8_t*r=p+104+8*i;c->busWrite8(c,rd32(r),r[4]);}
   observed=snapshot(&w);need(!memcmp(expect,observed,SNAP_HEAD+RAM_LEN),"exact rollback mismatch");free(observed);
   free(p);free(expect);free(next);free(expected_after);printf("PASS LIVE BAG APPLY ROLLBACK STALE REFUSAL route=%u bytes=%u\n",route,n);continue;
  }
  need(scanf("%4095s %u",arg,&n)==2&&n&&n<=10000,"step args");unsigned key=keymask(arg);need(key!=UINT32_MAX,"key");
  if(!strcmp(op,"step"))frame(&w,key,n,dir,&idx,&frames);
  else if(!strcmp(op,"tap")){for(unsigned i=0;i<n;i++){frame(&w,key,1,dir,&idx,&frames);frame(&w,0,24,dir,&idx,&frames);}}
  else fail("unknown op");
 }
 w.core->deinit(w.core);free(w.lcd);free(w.flash);free(w.rom);return 0;
}
