#include "xgba_visual_api.h"
#include <stdio.h>
#include <stdlib.h>
#include <string.h>
#undef NDEBUG
#include <assert.h>
static uint32_t pixels[240*160];
int main(int argc,char**argv){
 char err[256]={0};const char*missing[6]={"/dev/null","/dev/null","/dev/null","/dev/null","/dev/null","/dev/null"};
 assert(xgba_visual_input_size(0,0)==33554432&&xgba_visual_input_size(1,0)==16777216);
 assert(xgba_visual_input_size(5,1)==131072&&!xgba_visual_input_size(6,0));
 assert(!xgba_visual_verify_input(0,0,"/dev/null"));
 assert(!xgba_visual_verify_input(9,0,"/dev/null"));
 assert(!xgba_visual_open(missing,missing,err,sizeof err)&&strstr(err,"ROM refused"));
 assert(!xgba_visual_open(missing,missing,err,sizeof err)&&strstr(err,"ROM refused"));
 assert(xgba_visual_step(NULL,0,1,pixels,err,sizeof err)<0);
 xgba_visual_close(NULL);
 puts("PASS visual API exact input rejection, repeat lifecycle, invalid frame refused");
 if(argc==1)return 0;
 if(argc==5&&!strcmp(argv[1],"--preflight")){
  assert(xgba_visual_verify_input(0,0,argv[2]));
  assert(xgba_visual_verify_input(0,1,argv[3]));
  assert(!xgba_visual_verify_input(0,0,argv[4])); /* same valid bytes via forbidden symlink */
  assert(!xgba_visual_verify_input(2,0,argv[2])); /* other 32 MiB world */
  const char*rom[6]={argv[2],"/dev/null"},*save[6]={argv[3],"/dev/null"};
  assert(!xgba_visual_open(rom,save,err,sizeof err)&&strstr(err,"ROM refused"));
  assert(!xgba_visual_open(rom,save,err,sizeof err)&&strstr(err,"ROM refused"));
  puts("PASS exact native H&S pair, foreign slot and symlink refuse, partial lifecycle recoverable");return 0;
 }
 if(argc!=14)return 2;
 bool oneframe=getenv("XGBA_VISUAL_ONE_FRAME")!=NULL;
 bool hold=getenv("XGBA_VISUAL_HOLD_DURING_WARP")!=NULL;
 const char*rom[6],*save[6];for(int i=0;i<6;i++){rom[i]=argv[2+2*i];save[i]=argv[3+2*i];}
 for(int i=0;i<6;i++){assert(xgba_visual_verify_input(i,0,rom[i]));assert(xgba_visual_verify_input(i,1,save[i]));}
 struct XgbaVisual*s=xgba_visual_open(rom,save,err,sizeof err);if(!s){fprintf(stderr,"%s\n",err);return 1;}
 FILE*f=fopen(argv[1],"r");assert(f);
 char line[256],key[32];unsigned n;int last=7;unsigned transfers=0;
 static const int expected[]={1,3,2,4,5,3};
 while(fgets(line,sizeof line,f)){
  if(sscanf(line,"step %31s %u",key,&n)!=2)continue;
  const char*k[]={"A","B","Select","Start","Right","Left","Up","Down","R","L"};
  unsigned mask=0;if(strcmp(key,"-")){for(unsigned i=0;i<10;i++)if(!strcmp(key,k[i]))mask=1u<<i;assert(mask);}
  if(hold&&n==618&&mask==0)mask=1;
  for(unsigned i=0;i<(oneframe?n:1);i++){
   int active=xgba_visual_step(s,mask,oneframe?1:n,pixels,err,sizeof err);if(active<0){fprintf(stderr,"%s\n",err);return 1;}
   if(active!=last){assert(transfers<6&&active==expected[transfers++]);last=active;}
  }
 }
 fclose(f);assert(transfers==6);
 uint32_t checksum=2166136261u;for(unsigned i=0;i<240*160;i++){checksum^=pixels[i];checksum*=16777619u;}
 printf("Final native LCD FNV1a32=%08x\n",checksum);
 xgba_visual_close(s);puts(oneframe?"PASS visual API JNI-sized single-frame six-hop itinerary":"PASS visual API actual native six-hop itinerary");return 0;
}
