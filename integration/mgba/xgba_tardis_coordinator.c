/* Native headless XGBA phonebox session. All guest Flash changes are volatile. */
#include <mgba/core/core.h>
#include <mgba/core/log.h>
#include <mgba/gba/core.h>
#include <mgba/internal/gba/gba.h>
#include <mgba-util/image.h>
#include <mgba-util/vfs.h>
#include "xgba_mgba_device.h"
#include <errno.h>
#include <inttypes.h>
#include <stdint.h>
#include <stdio.h>
#include <stdlib.h>
#include <string.h>
#include <sys/stat.h>
extern void XgbaProviderSha256(const uint8_t*,size_t,uint8_t[32]);

enum { N=7, FLASH=128<<10, W=240, H=160, L=16384 };
static const struct Profile { const char *name,*rom,*flash; size_t size; } profiles[N+1]={
 [1]={"firered","886e909b2f88566cd0f6a84ef3723267d8ca7b97439de4b7f9f810ef15d3792f","38b4c9587f5953ebd9dd857ebc839771ba7ec9a3efd1dfa91a273dacbce1f487",16u<<20},
 [2]={"emerald","a8f3ed0efc1919fefec81477857ada52a9f84c024c64fcdebcd3fa449f79c40e","a9b272953f812ccbdf077ef72092710b6c69fd4c62471b0efbe30bc31b851096",32u<<20},
 [3]={"ghost-grey","c710a0880e0a541eb664f9e098ac8698743b96f76db0875490c4415664857c19","5bd689971776149c47425ade32417877b871df6d77cda60f71a4324c9bdc2e3b",32u<<20},
 [4]={"unbound","b5abdfe1f2ee9c98a4793eca9a8fc54ee9f3905fd3481e6d828e3a3e46a36faa","45adf5519135e889d9f5ca2b384714afbd6127a9ded033e23cb8cb2f1a244b01",32u<<20},
 [5]={"odyssey",NULL,NULL,0},
 [6]={"radical-red","4b4390c126e2806a1d69e4f428b45794e048bec27dac31e21308eb97c0118feb","f88a6a851b4ef9cc042c24db81d081fdfb7273e2b3d48d2a1d5f8ad31f6cd62c",32u<<20},
 [7]={"heart-soul","d200cc8f9bb25b9872a8af789d913673a6b909178a8ab2c8bd770d961731514c","729d8868fad52b3346d741e74c7cadd4c5a9eef8071a562dd2ff4c4e7b1d2424",32u<<20}
};
struct World {
 uint8_t *rom,*flash,digest[32];
 mColor *lcd;struct mCore *core;struct XgbaGbaDevice device;
 bool entered;
};
struct Session {struct World world[N+1];uint32_t configured;unsigned active;uint64_t generation;};

static void fail(const char *why){fprintf(stderr,"TARDIS: %s\n",why);exit(2);}
static void need(bool ok,const char *why){if(!ok)fail(why);}
static void logmsg(struct mLogger *log,int category,enum mLogLevel level,const char *fmt,va_list args){
 (void)log;(void)category;if(level&mLOG_FATAL){vfprintf(stderr,fmt,args);fputc('\n',stderr);}
}
static struct mLogger logger={.log=logmsg};
static void hex(const uint8_t digest[32],char out[65]){
 for(unsigned i=0;i<32;i++)snprintf(out+2*i,3,"%02x",digest[i]);
}
static uint8_t *input(const char *path,size_t length){
 struct stat st;
 if(stat(path,&st)||!S_ISREG(st.st_mode)||st.st_size<0||(uintmax_t)st.st_size!=length){
  fprintf(stderr,"TARDIS: expected a regular %zu-byte file: %s\n",length,path);exit(2);
 }
 FILE *f=fopen(path,"rb");need(f!=NULL,"cannot read local input");
 uint8_t *b=malloc(length);need(b!=NULL,"out of memory");
 need(fread(b,1,length,f)==length&&fgetc(f)==EOF&&!ferror(f),"local input changed or cannot be read");
 need(!fclose(f),"local input close failed");return b;
}
static unsigned route(const char *name){
 for(unsigned i=1;i<=N;i++)if(!strcmp(name,profiles[i].name))return i;
 return 0;
}
/* No resource sidecar callbacks: native complete cartridges only. */
static int deny_lookup(void *ctx,const char *name,uint64_t *size,uint8_t sha[32]){
 (void)ctx;(void)name;(void)size;(void)sha;return -1;
}
static int deny_read(void *ctx,const char *name,uint8_t *data,size_t size,size_t *got){
 (void)ctx;(void)name;(void)data;(void)size;(void)got;return -1;
}
static void mount(struct World *w,unsigned id){
 w->lcd=calloc(W*H,sizeof(mColor));w->core=GBACoreCreate();
 struct mCore *c=w->core;need(w->lcd&&c&&c->init(c),"cannot initialise native core");
 mCoreInitConfig(c,NULL);c->setVideoBuffer(c,w->lcd,W);
 struct VFile *rom=VFileFromConstMemory(w->rom,profiles[id].size);
 struct VFile *save=VFileMemChunk(w->flash,FLASH); /* Never a file-backed VFile. */
 need(rom&&save&&c->loadROM(c,rom)&&c->loadSave(c,save),"native ROM or volatile Flash mount failed");
 c->reset(c);
 struct XgbaMgbaProviderV1 host={.abi_version=1,.struct_size=sizeof(host),.lookup=deny_lookup,.read=deny_read};
 snprintf(host.source_id,sizeof(host.source_id),"%s",profiles[id].name);memcpy(host.source_sha256,w->digest,32);
 need(!XgbaDeviceInit(&w->device,&host,1,host.source_id,w->digest),"cannot initialise native routing");
 ((struct GBA*)c->board)->xgbaDevice=&w->device;
}
/* Read bounded, NUL-free lines. Return -1 for invalid, 0 at EOF, 1 on success. */
static int line_from(FILE *f,char dst[L]){
 size_t n=0;int c;bool bad=false;
 while((c=fgetc(f))!=EOF&&c!='\n'){
  if(!c||n==L-1)bad=true;
  else dst[n++]=(char)c;
 }
 if(ferror(f)||bad)return -1;
 if(c==EOF&&!n)return 0;
 if(n&&dst[n-1]=='\r')n--;
 dst[n]=0;return 1;
}
static void manifest(struct Session *s,const char *path){
 FILE *f=fopen(path,"r");need(f!=NULL,"cannot open manifest");
 char line[L];int status;
 while((status=line_from(f,line))>0){
  if(!line[0]||line[0]=='#')continue;
  char *rom=strchr(line,'\t');need(rom!=NULL,"manifest needs campaign, ROM and Flash separated by tabs");*rom++=0;
  char *flash=strchr(rom,'\t');need(flash!=NULL,"missing Flash path");*flash++=0;
  need(*rom&&*flash&&!strchr(flash,'\t'),"invalid path columns");
  unsigned id=route(line);need(id!=0,"unknown campaign");
  need(!(s->configured&(1u<<id)),"duplicate campaign");
  const struct Profile *p=profiles+id;struct World *w=s->world+id;
  if(!p->rom){fprintf(stderr,"TARDIS: no reviewed direct profile for %s\n",p->name);exit(2);}
  w->rom=input(rom,p->size);XgbaProviderSha256(w->rom,p->size,w->digest);
  char h[65];hex(w->digest,h);
  if(strcmp(h,p->rom)){fprintf(stderr,"TARDIS: %s ROM does not match its reviewed build\n",p->name);exit(2);}
  for(unsigned i=1;i<=N;i++)if(s->configured&(1u<<i))
   need(memcmp(w->digest,s->world[i].digest,32)!=0,"duplicate executable fingerprint");
  uint8_t digest[32];w->flash=input(flash,FLASH);XgbaProviderSha256(w->flash,FLASH,digest);hex(digest,h);
  if(strcmp(h,p->flash)&&!(id==4&&!strcmp(h,"a11ffbee1b188a5130d27e71572f0a3272f6606d0e3f69b8c101421a1f95b74d"))&&!(id==6&&!strcmp(h,"ee9c25a84497248673ac87586e47746ca06f5dda333e0fe281893a996d32d43d"))){fprintf(stderr,"TARDIS: %s Flash does not match its reviewed arrival save\n",p->name);exit(2);}
  s->configured|=1u<<id;
 }
 need(status==0&&!fclose(f)&&s->configured!=0,"invalid manifest or no configured campaigns");
}
static uint32_t ready(const struct Session *s){return s->configured&~(1u<<s->active);}
static void activate(struct Session *s,unsigned id){
 s->active=id;struct World *w=s->world+id;++s->generation;
 if(ready(s))need(XgbaTardisArm(&w->device,w->digest,ready(s),s->generation),"failed to arm ready routes");
 else XgbaTardisDisarm(&w->device);
 printf("ACTIVE %s %s generation=%"PRIu64" ready=0x%02"PRIx32"\n",profiles[id].name,w->entered?"resumed":"cold",s->generation,ready(s));
 w->entered=true;
}
static void advance(struct Session *s,unsigned keys,unsigned frames){
 struct World *w=s->world+s->active;
 for(unsigned i=0;i<frames;i++){
  w->core->setKeys(w->core,keys);w->core->runFrame(w->core);w->core->setKeys(w->core,0);
  struct XgbaTardisRequest request={0};
  if(!XgbaTardisTake(&w->device,&request))continue;
  need(request.target>0&&request.target<=N&&(ready(s)&(1u<<request.target))&&
       request.generation==s->generation&&!memcmp(request.source_sha256,w->digest,32),"native route request did not match active session");
  struct XgbaTardisRequest duplicate={0};
  need(!XgbaTardisTake(&w->device,&duplicate),"unexpected duplicate request");
  XgbaTardisDisarm(&w->device);
  printf("TRANSFER %s %s generation=%"PRIu64" released_input=1\n",profiles[s->active].name,profiles[request.target].name,request.generation);
  activate(s,request.target);
  return; /* Neither this key nor the remaining batch crosses a route. */
 }
}
static void rgb(mColor value,unsigned char c[3]){
#ifdef COLOR_16_BIT
 c[0]=(value&31u)*255/31;
 #ifdef COLOR_5_6_5
 c[1]=((value>>5)&63u)*255/63;c[2]=((value>>11)&31u)*255/31;
 #else
 c[1]=((value>>5)&31u)*255/31;c[2]=((value>>10)&31u)*255/31;
 #endif
#else
 c[0]=value&255u;c[1]=(value>>8)&255u;c[2]=(value>>16)&255u;
#endif
}
static bool shot(const struct Session *s,const char *path){
 FILE *f=fopen(path,"wbx");if(!f)return false;
 fprintf(f,"P6\n%d %d\n255\n",W,H);
 for(unsigned i=0;i<W*H;i++){unsigned char color[3];rgb(s->world[s->active].lcd[i],color);if(fwrite(color,1,3,f)!=3)break;}
 bool ok=!ferror(f);return !fclose(f)&&ok;
}
static void fingerprint(struct World *w,unsigned id){
 struct mCore *c=w->core;size_t n=c->stateSize(c);
 uint8_t *state=calloc(1,n),d[32];char a[65],b[65],f[65]="not-initialised";
 need(state&&c->saveState(c,state),"cannot serialize diagnostic native state");
 XgbaProviderSha256(state,n,d);hex(d,a);free(state);
 XgbaProviderSha256((const uint8_t*)w->lcd,W*H*sizeof(mColor),d);hex(d,b);
 void *flash=NULL;size_t size=c->savedataClone(c,&flash);
 if(flash&&size==FLASH){XgbaProviderSha256(flash,size,d);hex(d,f);}
 free(flash);printf("DIGEST %s native=%s lcd=%s flash=%s\n",profiles[id].name,a,b,f);
}
static unsigned keymask(const char *key){
 static const char *keys[]={"A","B","Select","Start","Right","Left","Up","Down","R","L"};
 if(!strcmp(key,"-"))return 0;
 for(unsigned i=0;i<10;i++)if(!strcmp(key,keys[i]))return 1u<<i;
 return UINT32_MAX;
}
static unsigned count(const char *s){
 if(*s<'0'||*s>'9')return 0;
 errno=0;char *e;unsigned long x=strtoul(s,&e,10);
 return !errno&&!*e&&x<=10000?(unsigned)x:0;
}
static void help(void){
 puts("Commands: status | step KEY FRAMES | shot PATH | digest CAMPAIGN | help | quit");
 puts("Keys: A B Select Start Right Left Up Down R L or - (no key); frames: 1 to 10000.");
}
static void commands(struct Session *s){
 char line[L];int result;
 while((result=line_from(stdin,line))!=0){
  if(result<0){if(ferror(stdin))fail("command input failed");puts("ERROR invalid command line");continue;}
  char *rest=NULL,*cmd=strtok_r(line," \t",&rest);if(!cmd||cmd[0]=='#')continue;
  if(!strcmp(cmd,"shot")){
   while(rest&&(*rest==' '||*rest=='\t'))rest++;
   puts(rest&&*rest&&shot(s,rest)?"CAPTURED":"ERROR cannot create screenshot (target must not exist)");
   continue;
  }
  char *arg=strtok_r(NULL," \t",&rest),*val=strtok_r(NULL," \t",&rest),*extra=strtok_r(NULL," \t",&rest);
  if(!arg&&!strcmp(cmd,"quit"))break;
  if(!arg&&!strcmp(cmd,"help")){help();continue;}
  if(!arg&&!strcmp(cmd,"status")){
   printf("STATUS %s generation=%"PRIu64"\n",profiles[s->active].name,s->generation);
   for(unsigned i=1;i<=N;i++)printf("  %s %s\n",profiles[i].name,i==s->active?"current":(ready(s)&(1u<<i))?"ready":"not configured");
   continue;
  }
  if(arg&&!val&&!strcmp(cmd,"digest")){
   unsigned id=route(arg);
   if(id&&(s->configured&(1u<<id)))fingerprint(s->world+id,id);else puts("ERROR campaign not configured");
   continue;
  }
  if(arg&&val&&!extra&&!strcmp(cmd,"step")){
   unsigned frames=count(val),keys=keymask(arg);
   if(frames&&keys!=UINT32_MAX)advance(s,keys,frames);else puts("ERROR invalid key or frame count");
   continue;
  }
  puts("ERROR unknown command or arguments (try help)");
 }
}
int main(int argc,char **argv){
 if(argc==2&&!strcmp(argv[1],"--profiles")){
  for(unsigned i=1;i<=N;i++)printf("%s\t%s\t%s\n",profiles[i].name,profiles[i].rom?profiles[i].rom:"not-reviewed",profiles[i].flash?profiles[i].flash:"not-reviewed");
  return 0;
 }
 if(argc!=4||strcmp(argv[1],"--local-only")){
  fprintf(stderr,"Usage: %s --local-only manifest.tsv start-campaign\nUse --profiles for reviewed identities. Shared party/items are unsupported; all session changes are temporary.\n",argv[0]);return 2;
 }
 struct Session *s=calloc(1,sizeof(*s));need(s!=NULL,"out of memory");
 manifest(s,argv[2]);unsigned start=route(argv[3]);need(start&&(s->configured&(1u<<start)),"start campaign is not configured");
 mLogSetDefaultLogger(&logger);
 for(unsigned i=1;i<=N;i++)if(s->configured&(1u<<i))mount(s->world+i,i);
 setvbuf(stdout,NULL,_IOLBF,0);
 puts("LOCAL ONLY: no shared items/party; originals read-only; quitting discards session changes.");
 activate(s,start);help();commands(s);
 for(unsigned i=1;i<=N;i++)if(s->configured&(1u<<i)){
  struct World *w=s->world+i;((struct GBA*)w->core->board)->xgbaDevice=NULL;
  mCoreConfigDeinit(&w->core->config);w->core->deinit(w->core);free(w->rom);free(w->flash);free(w->lcd);
 }
 free(s);puts("CLOSED local session (no save files written)");return 0;
}

