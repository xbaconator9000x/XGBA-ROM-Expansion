/* Probe the same independent C guard the resident host uses. Reads native
 * snapshot files only, never opens or alters a save/cartridge. */
#include <stdbool.h>
#include <stdint.h>
#include <stdio.h>
#include <stdlib.h>
#include <string.h>
static unsigned rd16(const uint8_t*p){return p[0]|(unsigned)p[1]<<8;}
static unsigned rd32(const uint8_t*p){return rd16(p)|(unsigned)rd16(p+2)<<16;}
#include "../integration/mgba/xgba_guest_live_guard.h"
static uint8_t *load(const char*name){
 FILE*f=fopen(name,"rb");if(!f)return NULL;
 uint8_t*b=malloc(XGL_N);if(!b||fread(b,1,XGL_N,f)!=XGL_N||fgetc(f)!=EOF){free(b);b=NULL;}
 fclose(f);return b;
}
int main(int argc,char**argv){
 if(argc!=3)return 2;
 uint8_t*a=load(argv[1]),*b=load(argv[2]);if(!a||!b){free(a);free(b);return 2;}
 bool accepted=xgl_guard(2,a,b,XGL_N);free(a);free(b);
 puts(accepted?"ACCEPT":"REJECT");return accepted?0:1;
}
