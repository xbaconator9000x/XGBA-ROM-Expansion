/* Exact read-only RR native sector-loss reproducer. No host changes. */
#define XGBA_TOWN_EMBEDDED
#include "xgba_rr_resident_town_probe.c"

#define PC_SIZE 33744
static void boxed_log(struct mLogger*log,int cat,enum mLogLevel level,const char*fmt,va_list args){(void)log;(void)cat;if(level&mLOG_FATAL){vfprintf(stderr,fmt,args);fputc('\n',stderr);fail("native core fatal; no boxed transaction");}}
static struct mLogger boxed_logger={.log=boxed_log};
/* This exact normal-save source has a known truncated extension sector.
 * Diagnostic only: never arm a request or mount a destination writer. */
int main(int argc,char**argv){
 if(argc!=3)return 2;mLogSetDefaultLogger(&boxed_logger);setvbuf(stdout,NULL,_IOLBF,0);
 struct World r={0};r.rom=input(argv[1],32u<<20);r.flash=input(argv[2],FLASH);
 hashcheck(r.rom,32u<<20,"26f4427e209f754ff235b6918b0e99177549374c254954594f796169ed4d8140");
 hashcheck(r.flash,FLASH,"c118d11a579322ca2e8b499b35aa9704cb3ac298ad7926edff4bab7815549b5c");
 for(unsigned i=0;i<474;i++)need(r.flash[30*4096+i]==0,"unexpected native truncated prefix");
 for(unsigned i=474;i<4096;i++)need(r.flash[30*4096+i]==255,"unexpected native erased suffix");
 puts("FAIL CLOSED: source extended sector30 incomplete; diagnostic only, TARDIS never armed");
 r.flash_size=FLASH;XgbaProviderSha256(r.rom,32u<<20,r.digest);
 mount(&r,6);r.core->rtc.override=RTC_FIXED;r.core->rtc.value=1797991200000LL;
 char op[16],arg[4096];unsigned n;
 while(scanf("%15s",op)==1){
  if(!strcmp(op,"quit"))break;
  if(!strcmp(op,"shot")){need(scanf("%4095s",arg)==1,"screen path");rs_shot(&r,arg,16);continue;}
  if(!strcmp(op,"dump")){need(scanf("%4095s",arg)==1,"dump path");FILE*f=fopen(arg,"wbx");need(f!=NULL,"dump refused");for(unsigned a=0x02000000;a<0x02040000;a++){unsigned char v=r.core->busRead8(r.core,a);need(fwrite(&v,1,1,f)==1,"dump write");}need(!fclose(f),"dump close");continue;}
  need(scanf("%4095s %u",arg,&n)==2&&n&&n<=10000,"step args");unsigned key=keymask(arg);need(key!=UINT32_MAX&&!strcmp(op,"step"),"read-only step args");
  for(unsigned i=0;i<n;i++)hidden_frames(&r,key,1);
  rs_state(&r);
 }
 need(flash_eq(&r,r.flash),"diagnostic Flash changed");r.core->deinit(r.core);free(r.rom);free(r.flash);free(r.lcd);return 0;
}
