/* Exact native empty first-visit cold load. Volatile Flash only, no writes. */
#include <stdio.h>
#include <stdint.h>
#include <stdlib.h>
#include <string.h>
#include <mgba/core/core.h>
#include <mgba/core/log.h>
#include <mgba/gba/core.h>
#include <mgba-util/vfs.h>
static void fail(const char*s){fprintf(stderr,"%s\n",s);exit(2);}
static void frames(struct mCore*c,unsigned k,unsigned n){c->setKeys(c,k);for(unsigned i=0;i<n;i++)c->runFrame(c);}
static void taps(struct mCore*c,unsigned k,unsigned n){for(unsigned i=0;i<n;i++){frames(c,k,1);frames(c,0,24);}}
static void logmsg(struct mLogger*log,int category,enum mLogLevel level,const char*msg,va_list args){(void)log;(void)category;if(level&mLOG_FATAL){vfprintf(stderr,msg,args);fputc('\n',stderr);}}
static struct mLogger logger={.log=logmsg};
int main(int argc,char**argv){
 mLogSetDefaultLogger(&logger);
 if(argc!=4)fail("rom save identity14");
 uint8_t raw[0x20000],who[14];FILE*f=fopen(argv[2],"rb");if(!f||fread(raw,1,sizeof raw,f)!=sizeof raw||fgetc(f)!=EOF)fail("save");fclose(f);
 f=fopen(argv[3],"rb");if(!f||fread(who,1,sizeof who,f)!=sizeof who||fgetc(f)!=EOF)fail("identity");fclose(f);
 struct mCore*c=GBACoreCreate();if(!c||!c->init(c))fail("core");mCoreInitConfig(c,NULL);
 mColor* lcd=calloc(240*160,sizeof(mColor));c->setVideoBuffer(c,lcd,240);
 struct VFile*rom=VFileOpen(argv[1],0),*sv=VFileMemChunk(raw,sizeof raw);if(!rom||!sv||!c->loadROM(c,rom)||!c->loadSave(c,sv))fail("mount");
 c->reset(c);frames(c,0,300);frames(c,8,1);frames(c,0,30);taps(c,1,1);frames(c,0,180);taps(c,1,8);frames(c,0,600);taps(c,1,12);frames(c,0,600);taps(c,2,6);frames(c,0,100);
 uint32_t s=c->busRead32(c,0x0300500cu),b=c->busRead32(c,0x03005008u),cb1=c->busRead32(c,0x030030f0u),cb2=c->busRead32(c,0x030030f4u);
 printf("SB2=%08x SB1=%08x callback1=%08x callback2=%08x field_position=%u,%u native_count=%u\n",s,b,cb1,cb2,c->busRead16(c,b),c->busRead16(c,b+2),c->busRead8(c,0x02024029u));
 if(s<0x02000000||s>0x0203fff0||cb1!=0x08056535u||cb2!=0x080565b5u||c->busRead8(c,0x02024029u)!=0)fail("native empty field not reached");
 for(unsigned i=0;i<14;i++)if(c->busRead8(c,s+i)!=who[i])fail("native trainer fields differ");
 void*audit=NULL;size_t n=c->savedataClone(c,&audit);if(n!=sizeof raw||memcmp(raw,audit,n))fail("native Flash drift");
 printf("PASS native cold first visit empty party, exact player fields, entire Flash unchanged\n");
 free(audit);free(lcd);mCoreConfigDeinit(&c->config);c->deinit(c);return 0;
}
