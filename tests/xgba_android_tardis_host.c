#define _FILE_OFFSET_BITS 64
#define _POSIX_C_SOURCE 200809L
#include "route_probe.h"
#include <stdio.h>
#include <stdlib.h>
#include <string.h>
static unsigned char *readfile(const char *p,size_t *n){
 FILE*f=fopen(p,"rb");if(!f)return NULL;fseek(f,0,SEEK_END);*n=ftell(f);rewind(f);unsigned char*b=malloc(*n);if(!b||fread(b,1,*n,f)!=*n){free(b);b=NULL;}fclose(f);return b;
}
static void ppm(const char *p,uint32_t *v){
 FILE*f=fopen(p,"wb");if(!f)exit(2);fprintf(f,"P6\n240 160\n255\n");for(unsigned i=0;i<TARDIS_LCD_PIXELS;i++){fputc(v[i]>>16,f);fputc(v[i]>>8,f);fputc(v[i],f);}fclose(f);
}
int main(int argc,char**argv){
 if(argc!=6){fprintf(stderr,"route-a.gba route-b.gba private-sidecar.bin source.ppm dest.ppm\n");return 2;}
 size_t an,bn;unsigned char*a=readfile(argv[1],&an),*b=readfile(argv[2],&bn);if(!a||!b)return 2;
 FILE*f=fopen(argv[3],"wb");if(!f)return 2;for(unsigned j=0;j<2;j++){fseeko(f,0x02000100+j*0x100,SEEK_SET);for(unsigned i=0;i<64;i++)fputc((j?0xa0:0x31)+i,f);}fclose(f);
 char err[256];uint32_t *sl=calloc(TARDIS_LCD_PIXELS,4),*dl=calloc(TARDIS_LCD_PIXELS,4);
 if(!sl||!dl||!XgbaAndroidRouteProbe(a,an,b,bn,argv[3],sl,dl,err,sizeof(err))){fprintf(stderr,"FAIL %s\n",err);return 1;}
 ppm(argv[4],sl);ppm(argv[5],dl);puts("PASS_TARDIS_NATIVE_SYNTHETIC_MMIO_SIDECAR_INPUT_ROUNDTRIP");
 /* Fail-closed source and destination identities, and corrupted external data. */
 a[0]^=1;if(XgbaAndroidRouteProbe(a,an,b,bn,argv[3],sl,dl,err,sizeof(err)))return 3;a[0]^=1;
 b[0]^=1;if(XgbaAndroidRouteProbe(a,an,b,bn,argv[3],sl,dl,err,sizeof(err)))return 4;b[0]^=1;
 f=fopen(argv[3],"r+b");fseeko(f,0x02000100,SEEK_SET);fputc(0,f);fclose(f);
 if(XgbaAndroidRouteProbe(a,an,b,bn,argv[3],sl,dl,err,sizeof(err)))return 5;
 puts("PASS_TARDIS_SYNTHETIC_REFUSE_WRONG_ROM_AND_BAD_SIDECAR");
 free(a);free(b);free(sl);free(dl);return 0;
}
