/* Native request-only developer test. No cartridge handoff, no save edits.
 * Run with a verified local source-built H&S ROM and a copied fictional native
 * Flash fixture at the New Bark player's house exit. No ROMs bundled. */
#include <mgba/core/core.h>
#include <mgba/gba/core.h>
#include <mgba/internal/gba/gba.h>
#include <mgba-util/vfs.h>
#include <stdint.h>
#include <stdio.h>
#include <stdlib.h>
#include <string.h>
#include "xgba_mgba_device.h"
extern void XgbaProviderSha256(const uint8_t*,size_t,uint8_t[32]);
static void require(int ok,const char *why){if(!ok){fprintf(stderr,"TARDIS native probe: %s\n",why);exit(2);}}
static int deny_lookup(void *c,const char *id,uint64_t *n,uint8_t sha[32]){(void)c;(void)id;(void)n;(void)sha;return -1;}
static int deny_read(void *c,const char *id,uint8_t *buf,size_t n,size_t *got){(void)c;(void)id;(void)buf;(void)n;(void)got;return -1;}
static unsigned nibble(char c){if(c>='0'&&c<='9')return c-'0';if(c>='a'&&c<='f')return c-'a'+10;require(0,"Bad ROM digest");return 0;}
static void run(struct mCore *c,unsigned keys,unsigned frames){c->setKeys(c,keys);while(frames--)c->runFrame(c);c->setKeys(c,0);}
int main(int argc,char **argv){
 require(argc==4,"usage: rom copy-of-fixture exact-reviewed-sha256");
 require(strlen(argv[3])==64&&(!strcmp(argv[3],"225c82e8b23776920347d774d8a696cb95bbb1723df9f5aeb490892a97409e40")||!strcmp(argv[3],"2943c31b8ae129bf757a1ceb416bc8f661ed0740bcee0327f8c7afa0c7210fd5")),"Expected reviewed source-built H&S digest");
 FILE *fp=fopen(argv[1],"rb");require(fp!=NULL,"Open local ROM");
 uint8_t *rom=malloc(32u<<20);require(rom!=NULL,"ROM buffer");
 require(fread(rom,1,32u<<20,fp)==(32u<<20)&&fgetc(fp)==EOF,"Exact ROM size");fclose(fp);
 uint8_t digest[32],expected[32];XgbaProviderSha256(rom,32u<<20,digest);
 for(int i=0;i<32;i++)expected[i]=(nibble(argv[3][2*i])<<4)|nibble(argv[3][2*i+1]);
 require(!memcmp(digest,expected,32),"ROM identity mismatch");
 struct XgbaMgbaProviderV1 host={.abi_version=1,.struct_size=sizeof(host),.lookup=deny_lookup,.read=deny_read};
 strcpy(host.source_id,"hns-tardis-test");memcpy(host.source_sha256,digest,32);
 struct XgbaGbaDevice device;require(!XgbaDeviceInit(&device,&host,1,"hns-tardis-test",expected),"Host provider handshake");
 struct mCore *c=GBACoreCreate();require(c&&c->init(c),"Native mGBA core init");
 mColor *video=calloc(240*160,sizeof(mColor));require(video!=NULL,"Video buffer");c->setVideoBuffer(c,video,240);
 mCoreInitConfig(c,NULL);struct VFile *vf=VFileFromConstMemory(rom,32u<<20);
 require(vf&&c->loadROM(c,vf),"Load native H&S");require(mCoreLoadSaveFile(c,argv[2],false),"Attach copied test Flash");
 c->reset(c);struct GBA *gba=c->board;require(gba!=NULL,"Native GBA board");gba->xgbaDevice=&device;
 require(XgbaTardisArm(&device,digest,2,1),"Arm only route one for request test");
 /* Actual native D-pad and A route from same cold test fixture as stock-core
  * acceptance. Match the input sequence, never edit guest RAM or force a warp. */
 run(c,0,1500);run(c,8,8);run(c,0,90);run(c,1,8);run(c,0,180);
 run(c,64,12);run(c,0,100);run(c,128,14);run(c,0,180);
 run(c,0,100);run(c,128,17);run(c,0,24);run(c,16,47);run(c,0,30);run(c,64,1);run(c,0,12);run(c,1,8);run(c,0,100);
 for(int i=0;i<3;i++){run(c,1,8);run(c,0,100);}
 /* Native menu select first route and native YES confirmation. */
 run(c,1,8);run(c,0,100);run(c,1,8);run(c,0,100);
 struct XgbaTardisRequest request={0};require(XgbaTardisTake(&device,&request),"No real guest TARDIS request reached patched mGBA");
 require(request.target==1&&request.generation==1&&!memcmp(request.source_sha256,digest,32),"Guest request identity mismatch");
 require(!XgbaTardisTake(&device,&request),"Request accepted twice");
 puts("PASS_NATIVE_TARDIS_GUEST_MMIO route=1 identity_verified=1 take_once=1 cartridge_transfer=0");
 XgbaTardisDisarm(&device);gba->xgbaDevice=NULL;c->deinit(c);free(video);free(rom);return 0;
}

