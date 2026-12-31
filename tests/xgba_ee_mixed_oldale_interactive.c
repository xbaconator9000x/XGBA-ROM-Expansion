/* Independent post-R188 native cold Continue, exact diagnostic saved bank. */
#define XGBA_RETURN_EMBEDDED
#include "xgba_hns_scoped_return.c"
int main(int argc,char**argv){
 if(argc!=4)return 2;
 struct Session*s=calloc(1,sizeof*s);need(s!=NULL,"independent native host allocation");
 mLogSetDefaultLogger(&logger);api_session=s;
 struct World*e=s->world+2;e->rom=input(argv[1],profiles[2].size);e->flash=input(argv[2],FLASH);e->flash_size=FLASH;
 pin(e->rom,profiles[2].size,VIS_EE_ROM);
 XgbaProviderSha256(e->rom,profiles[2].size,e->digest);mount(e,2);e->core->rtc.override=RTC_FIXED;e->core->rtc.value=1797991200000LL;
 struct mCore*c=e->core;hidden_frames(e,0,1000);
 need(c->busRead32(c,EE_MAIN+4)==0x0815f711u,"cold title");
 hidden_frames(e,8,8);hidden_frames(e,0,80);
 need(c->busRead32(c,EE_MAIN+4)==0x08211b61u,"cold intro menu");
 hidden_frames(e,8,8);hidden_frames(e,0,80);
 hidden_frames(e,1,8);hidden_frames(e,0,120);
 need(c->busRead32(c,EE_MAIN+4)==0x0817a3a9u,"native cold Continue selection");
 hidden_frames(e,1,1);hidden_frames(e,0,270);
 need(c->busRead32(c,EE_MAIN)==0x08191119u&&c->busRead32(c,EE_MAIN+4)==0x08193c89u,"native Oldale field callbacks");
 uint32_t sb=c->busRead32(c,EE_SB1_PTR);
 need(c->busRead16(c,sb)==10&&c->busRead16(c,sb+2)==2&&c->busRead8(c,sb+4)==2&&c->busRead8(c,sb+5)==2,"actual Oldale Center PC position");

 need(c->busRead8(c,EE_PARTY_COUNT)==6,"expected full private diagnostic party");
 setvbuf(stdout,NULL,_IOLBF,0);dump(e,argv[3]);puts("READY actual private modern diagnostic native Oldale field");
 char op[16],arg[4096];unsigned n;uint8_t*snap=malloc(XGBA_PC_SNAPSHOT_BYTES);need(snap,"snapshot allocation");
 while(scanf("%15s",op)==1){
  if(!strcmp(op,"quit"))break;
  if(!strcmp(op,"snap")){need(scanf("%4095s",arg)==1,"snapshot");dump(e,arg);puts("OK snap");continue;}
  if(!strcmp(op,"shot")){need(scanf("%4095s",arg)==1&&pc_copy_snapshot(e,snap,XGBA_PC_SNAPSHOT_BYTES),"shot");FILE*f=fopen(arg,"wbx");need(f,"shot file");fprintf(f,"P6\n%d %d\n255\n",W,H);need(fwrite(snap+XGBA_PC_SNAPSHOT_BYTES-W*H*3,1,W*H*3,f)==W*H*3&&!fclose(f),"shot bytes");continue;}
  if(!strcmp(op,"where")){
    struct mCore*c=e->core;uint32_t sb=c->busRead32(c,EE_SB1_PTR);
    printf("field map=%u,%u xy=%u,%u CB=%08x/%08x\n",c->busRead8(c,sb+4),c->busRead8(c,sb+5),c->busRead16(c,sb),c->busRead16(c,sb+2),c->busRead32(c,EE_MAIN),c->busRead32(c,EE_MAIN+4));continue;
  }
  need(scanf("%4095s %u",arg,&n)==2&&n&&n<=10000,"normal controller args");unsigned key=keymask(arg);need(key!=UINT32_MAX,"key");
  if(!strcmp(op,"step"))hidden_frames(e,key,n);else if(!strcmp(op,"tap"))for(unsigned i=0;i<n;i++){hidden_frames(e,key,1);hidden_frames(e,0,24);}else fail("unknown operation");
 }
 free(snap);
 xgba_visual_close((struct XgbaVisual*)s);return 0;
}
