/* Native headless XGBA phonebox session. All guest Flash changes are volatile. */
#include <mgba/core/core.h>
#include <mgba/core/log.h>
#include <mgba/gba/core.h>
#include <mgba/internal/gba/gba.h>
#include <mgba-util/image.h>
#include <mgba-util/vfs.h>
#include "xgba_mgba_device.h"
#include "xgba_tardis_hns_bag.h"
#include "xgba_tardis_fr_bag.h"
#include "xgba_resident_pc_handoff.h"
#include "xgba_pc_page_guard.h"
#include "xgba_pc_joint_guard.h"
#include <errno.h>
#include <inttypes.h>
#include <stdint.h>
#include <stdio.h>
#include <stdlib.h>
#include <string.h>
#include <sys/stat.h>
#include <unistd.h>
#include <sys/wait.h>
#ifdef XGBA_VISUAL_API
#include <setjmp.h>
#include <stdatomic.h>
#include <fcntl.h>
#include "xgba_visual_api.h"
#endif
extern void XgbaProviderSha256(const uint8_t*,size_t,uint8_t[32]);

enum { N=7, FLASH=128<<10, W=240, H=160, L=16384 };
static const struct Profile { const char *name,*rom,*flash; size_t size; } profiles[N+1]={
 [1]={"firered","d2e795694f5a29b97b9b576735cc2ecf793d0759b1a4a97b4dda6cbd85e23935","38b4c9587f5953ebd9dd857ebc839771ba7ec9a3efd1dfa91a273dacbce1f487",16u<<20},
 [2]={"emerald","ba239f1349cc4ae662aefa5d4340ac2d6b3a32945b9f988a27ece4559486723c","ddc5dd2be02b1c82f853210ef52d5a83d62a9b4db5042f75e060cdb0171ffce0",32u<<20},
 [3]={"ghost-grey","c710a0880e0a541eb664f9e098ac8698743b96f76db0875490c4415664857c19","699b54fbabeab9ead8142dbe865028c76285f1e3a65ea45371da3ff0476acae2",32u<<20},
 [4]={"unbound","b5abdfe1f2ee9c98a4793eca9a8fc54ee9f3905fd3481e6d828e3a3e46a36faa","a882b695258b732ac7981f14251096068eee38aa8e854513a0f0e6690dbadc5d",32u<<20},
 [5]={"odyssey","cf763fdf82055ff01fa78176fa2574e0eb3c3b919cef39e6d61da73fa096aad4","9e7532db80f3fc081d6654bc158ad545a59fff91e9f57059ea2e07ebb264a011",32u<<20},
 [6]={"radical-red","4b4390c126e2806a1d69e4f428b45794e048bec27dac31e21308eb97c0118feb","75a0dc6f6551b2e34ae320f321b3495613c9e41b49e74d3f7e30c92f0825525f",32u<<20},
 [7]={"heart-soul","2943c31b8ae129bf757a1ceb416bc8f661ed0740bcee0327f8c7afa0c7210fd5","ed9c651aa19139495d3f629177f7f1077df2541bb539354f8cf8db59c23fdc83",32u<<20}
};
#define UB_GATE_ROM "3aedb26c3e7c81537104a6190474c4997b59ca0b38283c6638071e610d51b6a7"
/* Guest-only normal walk avatar; fresh Unbound character selection portrait
 * is not part of the cold saved checkpoint proof and is not approved. */
#define EE_WALK_AVATAR_ROM "dd9b627a56fc05e48dc7e64026242917f2b6547b88596b1ee46a6f686957e0de"
#define EE_WALK_ROM "c81006c7c877abcf95b8e52cb6f512bfb6b86fc643117d50f293f353993471d5"
#define EE_WALK_SAVE "f8a43a8c17b140039e5852796a3b0a6b003996b456eff7d2b7083c7db7b59761"
#define FR_WALK_ROM "0f6020b3992c3ef5f3120f60ae1253f8cff83b3f1d26caf8ebff9ae3a16f6759"
#define FR_WALK_SAVE "adbda77938ffd5cc1514edc786f734ff289702167d9de9d270d90ad922862403"
#define HNS_WALK_ROM "4eba64103cd7f700e800c6a972a12b7a2368daa76e09e8790d371124deb347e0"
#define JOINT_GG_ROM "3b0acc493b636339a664fed478161e5af60a5009c83cc6bcc2a17e62c74540a4"
#define JOINT_GG_SEED "2032e92991ad54bb38fbf16d9d0ebf68b7b228c59565a7757c59220745e036c7"
#define JOINT_RR_SCOPED_ROM "dbc70098167bf7eff8ee8d784fafa49a8a43ecca42c5691bedace4cca1d2a2cd"
#define JOINT_RR_SEED "8f1e89ed75e39b638dae2e9d55391e38c62ee2a76a359d4009e1c771f5501b04"
#define HELD_RR_ROM "d41dbaa48be498019eee1911aaafed804fbd31fd0694a5aae26e87dd64311f94"
#define HELD_GG_SEED "74391b546c96dd71f5f6598cc0a6363c670bbcd6b9407501a52d4d7b44cf18f6"
#define TRAINER_GG_SEED "fdd618ec5c238f10cc3be1773918f4262e7597e11cef0ca8faf0eb79a17c894f"
#define TRAINER_RR_SEED "48666a83a12759d72e2b4b19035682169ce09935fd6f2d1c24a99d1913ad4ead"
#define MIXED_OD_SEED "ef58848229f7425bdbeec9d6b349bf8500c93f72e1a374b97a1b0ba499332b59"
#define MIXED_OD_ROM "7e7ac97dec9dd0743ee52c396b2bd2be0fdbd8af15c4370ce2a273925fff65f6"
#define MIXED_UB_SEED "c794780a0e857aa8fd5b5da5e7ec8defca9af676368f383a02efbaecd6eed517"
#define UB_WALK_ROM "1cfc98a9e2afc1912ca4786b821176f64fba4bd79e2ffdbb5cae44200a024275"
#define HNS_WALK_SAVE "9aadc50e37550f43cb8df381df09b978218fa008b12a029c55ac76baaa348f12"
#define UB_WALK_SAVE "c8b6bb720a84b85dc50e3beca3df13c16f82bfcd38d782d2953c05519e4a2f31"
#define MIXED_EE_SEED "85ab34d7601bf7ecebcf1ac578b1b1becb61b013de4150a44ff67f4ad013a642"
#define MIXED_HNS_SEED "cfec754a68c2c38226c2e3011cdf110ac02d47b2030e33ddd660bda6cf153b0b"
#define JOHTO_START_HNS_REVISED_ROM "4e7b3afe3997105eae9c6577f6081f08452be1253709be209026bf8fe5871c25"
#define VIS_EE_ROM "84e1fc89b84c7b079ee7722352e4a517c7e005910c6470b450f71e3389c3f750"
#define VIS_HNS_ROM "4e7b3afe3997105eae9c6577f6081f08452be1253709be209026bf8fe5871c25"
#define VIS_FR_ROM "707a5e8695e59315f98ffc245e4edb8518e2d8cb96faa47b56db2e2f3dc5429b"
#define VIS_GG_ROM "fd06bbca66a803e350d63bca96b08158b57b04c9c58f1b8628f3ded3b033da8b"
#define VIS_UB_ROM "0c5f0a5d4ba6124dd580fbae0011a944a7d692990c421da5e0679bf1b2f3bea6"
#define VIS_OD_ROM "fab09cf4a20670294e9f02ebffc47bc731ce0909b38bd6f0792174d89727368b"
#define VIS_GG_SEED "0eb8e50081a6b04b3ce2ca5d2b404dc51c259b8f2106a5f0c83e58fc5aec5a5f"
#define THREE_HNS_ROM "5d72afe520b60a02a400b153ed3d36def8adb1246a5e2ed4a416d27c6df7e6b2"
#define THREE_GG_ROM "9510f535f4f892bbf31d318957d9b126bb44a587b55999e1497136b881562807"
#define THREE_GG_SQUIRTLE_ROM "ca7350df74e1262cd1bff37155a8b9d4fb424c1ddcb37ba4a8582c6179f726e5"
#define THREE_HNS_FRAMED_ROM "e7b36d4afd54fd1f0e4b11693e68a75e16daab07daeb6e22fec5f3714706c6cc"
#define THREE_HNS_FOLLOWER_ROM "ec451f9d413660549cf927bf9f5ac0fd5601163dbb21496969b7773b82fe4189"
#define THREE_HNS_POLISHED_ROM "da91b4cf1ad3743ce8c814889a19e9cae32d23a4ce996c10e38c910e46debb0b"
#define THREE_HNS_COMBINED_VISUAL_ROM "cbbc1bd836cb13a707a292768213305d981870894e0fa1d770ce047ee6a93410"
#define THREE_GG_COMBINED_VISUAL_ROM "0d691726481bf716532a7d40cd708ef28700824a63a66d58f92220f6568e8e34"
#define THREE_GG_FRAMED_ROM "f1fb4efab4367b78a6c7647b6084e3e25575aea7bce7ce90943a9fc43f6c0c0c"
#define THREE_GG_SEED "af3af9076719f58958db696ce98d4543aa2c60aaecd7d0cd072f1ef6aa782ee0"
#define JOHTO_START_HNS_ROM "b7f6666d6f3840571e36156f7673f96bfcb73ee55b483738f5017b84f3c285d1"
#define JOHTO_START_FR_ROM "63b0722746ad847c175c241dbb37d10d85c01e29019a655c765e628f11a26b47"
#define JOHTO_START_FR_SEED "4cdb8445ca1fed5639f5d7ad65795c5fff1867b5d69d35747f4e7a5b5e9fe116"
#define MIXED_FR_ROM "4f18d158e2183eab71b81410f6526c6f45d72eebcc995c9acb03d9fc1ebfa7e7"
#define MIXED_FR_SEED "ff77697b6afb8b26479b70c572e4cc0f3bde542c2e7a0285f01d5d67e043ff69"
#define PAIR_GG_ROM "c630efd2e8e26f60c3cbd3a131ec996b1046ac28586c9d4e52df42f18cc2404e"
#define PAIR_RR_ROM "26f4427e209f754ff235b6918b0e99177549374c254954594f796169ed4d8140"
#define PAIR_GG_BOOT "8ca1eea453bc85f1cd6db132a3000012d2e68b163dc8e71948a3908f60830fe9"
#define PAIR_GG_ACTIVE "a745928422ca7a4d78029336c48e0d0490e2d2282714f4c9bd8f0ee2f0e5dff1"
#define PAIR_RR_BOOT "2a9f9abb2f1aa07425ce8aad43fdd0b514c0de21b6e355b97618f5c0bfe1f9ec"
#define WARP_TOTAL 618u
#define WARP_SWITCH 309u
#define WARP_OUT 246u
#define WARP_IN 369u
#define HNS_D_WARP_REVISED_ROM "3c8f0324ba02b05fd41ebb1c6374beb4e6a23cb17bea2d007a4f1f2303c574df"
#define HNS_D_WARP_ROM "1a5a32e74c072eac29604471d071db5367349794bae64ef5918b4cdaa46f2c99"
#define UB_WARP_ROM "ee389583cc5b605dd868aecc98ffb285caa47843c68cb28e96845396fe80a519"
#define UB_GATE_BATTLE_AVATAR_ROM "b94e03c157ebb1e7848eb60ab04f76bc84c44996d449df4f7a8debcf1e1dea51"
#define UB_GATE_AVATAR_ROM "22e917206dd9aeb7761863e07c3942d63ddbe18d34527b60b931edb7da25de42"
#define UB_GATE_FRESH "87a84610e293ac4443daa316a1dabc2cbf81102ce5124730c6336509ed91a3ee"
/* Exact separate local replay fixture produced by original native escape tail
 * diagnostic and coordinate-only probe followed by a genuine native town Save.
 * No diagnostic script or save is used in the production gate ROM. */
#define UB_GATE_TOWN_DIAGNOSTIC "f12674d13a606c4cf9959aa631680711f7d7fc5e8d1cad45b515503fe7503db6"
struct World {
 uint8_t *rom,*flash,*resident_baseline,digest[32];size_t flash_size;
 mColor *lcd;struct mCore *core;struct XgbaGbaDevice device;
 bool entered,gated,warmed,initialized;
};
struct PcLatch {struct XgbaPcEvent event;unsigned age,zero,portal_previous;bool staged;uint64_t stage_id;uint8_t before_sha[32],after_sha[32],source_sha[32];};
struct Session {struct World world[N+1];struct PcLatch pc;struct XjDeparture departure;uint32_t configured;unsigned active;uint64_t generation,pc_serial;bool pc_owned,pc_saved,pc_cold,pc_portal;uint8_t pc_saved_sha[32],pc_save_seen_sha[32];uint32_t pc_saved_native_generation;unsigned pc_save_settle;
 const char *bridge,*bag_donor[8],*joint_receipts;char work[64];bool api_release_latch,visual_route,johto_three,johto_start,checkpoint,sealed,seamless,resume_proof,pair_proof,mixed_proof,hns_mixed,ee_mixed,ub_mixed,od_mixed,pair_bag,pair_joint,trainer_joint,held_joint,object_warp,inside_warp,exiting;unsigned exit_frames;unsigned warp_frames,pending_dest,pending_source;uint64_t pending_generation;uint8_t checkpoint_sha[32];uint8_t *warp_audio;FILE *warp_pcm;size_t warp_samples;};

/* The CLI and in-process visual pilot share one exact identity table. */
static const char *visual_identity(unsigned id,bool flash){
 if(id>7)return NULL;
 if(!flash){switch(id){case 1:return VIS_FR_ROM;case 2:return VIS_EE_ROM;case 3:return VIS_GG_ROM;case 4:return VIS_UB_ROM;case 5:return VIS_OD_ROM;case 7:return VIS_HNS_ROM;default:return NULL;}}
 switch(id){case 1:return JOHTO_START_FR_SEED;case 2:return "c93b15a5c0935fc32edc86c3cd6bb002755dbb4892964849ba78edea9803cb88";case 3:return VIS_GG_SEED;case 4:return "6dcb8fd89a20019d8b0acd9663664902e219c4e380840c99a1fee29dc66d91e4";case 5:return "6fc6a53a79759904ef66f2262f325f0abe3568fe5bad1c77946ba358a4915efb";case 7:return profiles[7].flash;default:return NULL;}
}
#ifdef XGBA_VISUAL_API
static _Thread_local jmp_buf *visual_trap;
static _Thread_local char *visual_error;
static _Thread_local size_t visual_error_cap;
#endif
static void fail(const char *why){
#ifdef XGBA_VISUAL_API
 if(visual_trap){if(visual_error&&visual_error_cap)snprintf(visual_error,visual_error_cap,"%s",why);longjmp(*visual_trap,1);}
#endif
 fprintf(stderr,"TARDIS: %s\n",why);exit(2);
}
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
 struct mCore *c=w->core;need(w->lcd&&c,"cannot allocate native core");
 need(c->init(c),"cannot initialise native core");w->initialized=true;
 mCoreInitConfig(c,NULL);c->setVideoBuffer(c,w->lcd,W);
 struct VFile *rom=VFileFromConstMemory(w->rom,profiles[id].size);
 struct VFile *save=VFileMemChunk(w->flash,w->flash_size); /* Never a file-backed VFile. */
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
  w->gated=(s->bridge||s->visual_route)&&id==4&&(!strcmp(h,UB_GATE_ROM)||!strcmp(h,UB_GATE_AVATAR_ROM)||!strcmp(h,UB_GATE_BATTLE_AVATAR_ROM)||!strcmp(h,UB_WARP_ROM)||!strcmp(h,UB_WALK_ROM)||!strcmp(h,VIS_UB_ROM));
  if(s->visual_route)need(visual_identity(id,false)&&!strcmp(h,visual_identity(id,false)),"visual resident exact cartridges required");
  else if(s->johto_three)need((id==7&&(!strcmp(h,THREE_HNS_ROM)||!strcmp(h,THREE_HNS_FRAMED_ROM)||!strcmp(h,THREE_HNS_FOLLOWER_ROM)||!strcmp(h,THREE_HNS_POLISHED_ROM)||!strcmp(h,THREE_HNS_COMBINED_VISUAL_ROM)))||(id==1&&!strcmp(h,JOHTO_START_FR_ROM))||(id==3&&(!strcmp(h,THREE_GG_ROM)||!strcmp(h,THREE_GG_SQUIRTLE_ROM)||!strcmp(h,THREE_GG_FRAMED_ROM)||!strcmp(h,THREE_GG_COMBINED_VISUAL_ROM))),"opening three exact ROM");
  else if(s->johto_start)need((id==7&&(!strcmp(h,JOHTO_START_HNS_ROM)||!strcmp(h,JOHTO_START_HNS_REVISED_ROM)||!strcmp(h,THREE_HNS_POLISHED_ROM)||!strcmp(h,THREE_HNS_COMBINED_VISUAL_ROM)))||(id==1&&!strcmp(h,JOHTO_START_FR_ROM)),"Johto opening exact native cartridges required");
  else if(s->held_joint)need((id==3&&!strcmp(h,JOINT_GG_ROM))||(id==6&&!strcmp(h,HELD_RR_ROM)),"held joint exact native cartridges required");
  else if(s->trainer_joint)need((id==3&&!strcmp(h,JOINT_GG_ROM))||(id==6&&!strcmp(h,JOINT_RR_SCOPED_ROM)),"trainer joint exact native cartridges required");
  else if(s->pair_joint)need((id==3&&!strcmp(h,JOINT_GG_ROM))||(id==6&&(!strcmp(h,PAIR_RR_ROM)||!strcmp(h,JOINT_RR_SCOPED_ROM))),"joint pair exact native cartridge required");
  else if(s->pair_proof)need((id==3&&!strcmp(h,PAIR_GG_ROM))||(id==6&&!strcmp(h,PAIR_RR_ROM))||(s->mixed_proof&&id==1&&!strcmp(h,MIXED_FR_ROM))||(s->hns_mixed&&id==7&&!strcmp(h,HNS_WALK_ROM))||(s->ee_mixed&&id==2&&!strcmp(h,EE_WALK_AVATAR_ROM))||(s->ub_mixed&&id==4&&!strcmp(h,UB_WALK_ROM))||(s->od_mixed&&id==5&&!strcmp(h,MIXED_OD_ROM)),"pair proof exact native cartridge required");
  else if(strcmp(h,p->rom)&&!(s->bridge&&id==2&&(!strcmp(h,EE_WALK_ROM)||!strcmp(h,EE_WALK_AVATAR_ROM)))&&!(s->bridge&&id==5&&(!strcmp(h,"0817decd6f7c8d2876643c47443edc453c1d8365f8e0e556ff0252324db0dfca")||!strcmp(h,"7e7ac97dec9dd0743ee52c396b2bd2be0fdbd8af15c4370ce2a273925fff65f6")))&&!(s->bridge&&id==7&&(!strcmp(h,"b70356d779c12404b18e35e2a8614117094fadcd1dfb3568bda7084fcc8e9d45")||!strcmp(h,HNS_D_WARP_ROM)||!strcmp(h,HNS_D_WARP_REVISED_ROM)||!strcmp(h,HNS_WALK_ROM)))&&!w->gated&&!(s->bridge&&id==1&&(!strcmp(h,"0251e560d500708d4e52a298dfbd69abc7074053799eb40be2b2f7ee7977018f")||!strcmp(h,"c8d8f859ac6a8b8541a4f409950f47245b50daab839fd80fedfd201235b61b6b")||!strcmp(h,FR_WALK_ROM)))){fprintf(stderr,"TARDIS: %s ROM does not match its reviewed build\n",p->name);exit(2);}
  for(unsigned i=1;i<=N;i++)if(s->configured&(1u<<i))
   need(memcmp(w->digest,s->world[i].digest,32)!=0,"duplicate executable fingerprint");
  uint8_t digest[32];w->flash=input(flash,FLASH);w->flash_size=FLASH;XgbaProviderSha256(w->flash,FLASH,digest);hex(digest,h);
  if(s->visual_route)need(visual_identity(id,true)&&!strcmp(h,visual_identity(id,true)),"visual resident exact original local native saves required");
  else if(s->johto_three)need((id==7&&!strcmp(h,p->flash))||(id==1&&!strcmp(h,JOHTO_START_FR_SEED))||(id==3&&!strcmp(h,THREE_GG_SEED)),"opening three exact native saves");
  else if(s->johto_start)need((id==7&&!strcmp(h,p->flash))||(id==1&&!strcmp(h,JOHTO_START_FR_SEED)),"Johto opening exact normal native saves required");
  else if(s->held_joint)need((id==3&&!strcmp(h,HELD_GG_SEED))||(id==6&&!strcmp(h,TRAINER_RR_SEED)),"held joint exact fixture seeds required");
  else if(s->trainer_joint)need((id==3&&!strcmp(h,TRAINER_GG_SEED))||(id==6&&!strcmp(h,TRAINER_RR_SEED)),"trainer joint exact ordinary native seeds required");
  else if(s->pair_joint)need((id==3&&!strcmp(h,JOINT_GG_SEED))||(id==6&&!strcmp(h,JOINT_RR_SEED)),"joint exact native active and dormant saves required");
  else if(s->pair_proof)need((id==3&&!strcmp(h,PAIR_GG_ACTIVE))||(id==6&&!strcmp(h,PAIR_RR_BOOT))||(s->mixed_proof&&id==1&&!strcmp(h,MIXED_FR_SEED))||(s->hns_mixed&&id==7&&!strcmp(h,MIXED_HNS_SEED))||(s->ee_mixed&&id==2&&!strcmp(h,MIXED_EE_SEED))||(s->ub_mixed&&id==4&&!strcmp(h,MIXED_UB_SEED))||(s->od_mixed&&id==5&&!strcmp(h,MIXED_OD_SEED)),"pair proof exact native active and dormant saves required");
  else if(s->resume_proof){
   const char *expected=id==7?HNS_WALK_SAVE:id==1?"d36d6dddf77b09ba2d95424a37d552a3bfa9b37748461572ae833102c5efec71":id==5?"a733ec20fcdf5e21415d932273a41968a8312f61288f003933bb7603eb1237b4":NULL;
   need(expected&&!strcmp(h,expected),"resume proof requires exact reviewed native Flash");
  }else if((w->gated&&strcmp(h,UB_GATE_FRESH)&&strcmp(h,UB_GATE_TOWN_DIAGNOSTIC)&&strcmp(h,UB_WALK_SAVE))||(!w->gated&&strcmp(h,p->flash)&&!(s->bridge&&id==2&&!strcmp(h,EE_WALK_SAVE))&&!(s->bridge&&id==1&&!strcmp(h,FR_WALK_SAVE))&&!(s->bridge&&id==5&&(!strcmp(h,"421e7cbf525e939b3e60873c120f9322e633aa6cf1f135971c2c06e873a6e32e")||!strcmp(h,"b0ad102bc4ed84439cce8c7c027809928ea4983cf25c8a54c4317e42d427fefd")||!strcmp(h,"6fc6a53a79759904ef66f2262f325f0abe3568fe5bad1c77946ba358a4915efb")))&&!(s->bridge&&id==4&&!strcmp(h,"c527a95666d007101d58628d40c22cb1d885267a5e51494277b68a922a134132"))&&!(s->bridge&&id==4&&!strcmp(h,"99c6039c4a88a082933ddbba9eb93bbb8f4820d564d919cd5fa2adfe43050180"))&&!(s->bridge&&id==2&&(!strcmp(h,"edb0ccd646d237af5136efae0be619777858d34136a42a918c7c8a86888411c9")||!strcmp(h,"58c3261e1d3e6299f963519e0f636086ec63f143914ef17ee420a26637a20907")))&&!(s->bridge&&id==7&&(!strcmp(h,HNS_WALK_SAVE)||!strcmp(h,"e09260da28d0e0a02a9a816ade29cddcf8c0ed72ac3b38e789a031c4af620012")||!strcmp(h,"f0a378fbfc6d480e1b7035473e7517c6dc53b271b6e488db5b6e294428159f02")))&&!(s->bridge&&id==7&&(!strcmp(h,"e949afdc6097c6cd745693072a78941c2905179ca98c370694b50b3268f66e02")||!strcmp(h,"ad5118ae4ad3a88a4de1525fe1ace0773352840e014eab33564e3a4b8158b4e8")))&&!(s->bridge&&id==7&&(!strcmp(h,"a309ea47ad1a35b2eb828c3080f14630f9d57be32c99690d96e4fc8733cecbe9")||(!strcmp(h,"275009e954e1ee7e3233e0ff15777842e8b808e167b688dbf0063b73d362f099")||!strcmp(h,"3f13b4a100a7d90578e4ec0d9e208da4c951a1c9b9b06aff5caafe2a9c84a8ca"))))&&!(id==4&&!strcmp(h,"a11ffbee1b188a5130d27e71572f0a3272f6606d0e3f69b8c101421a1f95b74d"))&&!(id==6&&!strcmp(h,"ee9c25a84497248673ac87586e47746ca06f5dda333e0fe281893a996d32d43d")))){fprintf(stderr,"TARDIS: %s Flash does not match its reviewed arrival save\n",p->name);exit(2);}
  s->configured|=1u<<id;
 }
 need(status==0&&!fclose(f)&&s->configured!=0,"invalid manifest or no configured campaigns");
}
static uint32_t ready(const struct Session *s){
 uint32_t mask=s->configured&~(1u<<s->active);
 /* Pilot only; never advertise an unreviewed invisible-boot route. */
 if(s->visual_route){
  static const unsigned itinerary[]={7,1,3,2,4,5,3};
  if(!s->generation||s->generation>=sizeof itinerary/sizeof *itinerary||
     s->active!=itinerary[s->generation-1])return 0;
  mask&=1u<<itinerary[s->generation];
  if(!s->world[itinerary[s->generation]].warmed)return 0;
 }
 else if(s->johto_three){
  static const unsigned itinerary[]={7,1,3,7};
  if(!s->generation||s->generation>=sizeof itinerary/sizeof *itinerary||s->active!=itinerary[s->generation-1])return 0;
  mask&=1u<<itinerary[s->generation];if(!s->world[itinerary[s->generation]].warmed&&!s->world[itinerary[s->generation]].entered)return 0;
 }
 else if(s->mixed_proof){
  if(s->active==3)mask&=1u<<6;
  else if(s->active==1)mask&=(1u<<6)|(s->hns_mixed&&s->world[7].warmed?(1u<<7):0)|(s->od_mixed&&s->world[5].warmed?(1u<<5):0);
  else if(s->active==7)mask&=(1u<<6)|(s->world[1].warmed?(1u<<1):0)|(s->ee_mixed&&s->world[2].warmed?(1u<<2):0)|(s->ub_mixed&&s->world[4].warmed?(1u<<4):0)|(s->od_mixed&&s->world[5].warmed?(1u<<5):0);
  else if(s->active==2)mask&=(1u<<6)|(s->world[7].warmed?(1u<<7):0)|(s->ub_mixed&&s->world[4].warmed?(1u<<4):0)|(s->od_mixed&&s->world[5].warmed?(1u<<5):0);
  else if(s->active==4)mask&=(1u<<6)|(s->world[7].warmed?(1u<<7):0)|(s->world[2].warmed?(1u<<2):0)|(s->od_mixed&&s->world[5].warmed?(1u<<5):0);
  else if(s->active==5)mask&=(1u<<6)|(s->world[7].warmed?(1u<<7):0)|(s->world[2].warmed?(1u<<2):0)|(s->world[4].warmed?(1u<<4):0)|(s->world[1].warmed?(1u<<1):0);
  else mask&=(s->world[3].entered?(1u<<3):0)|(s->world[1].warmed?(1u<<1):0)|(s->hns_mixed&&s->world[7].warmed?(1u<<7):0)|(s->ee_mixed&&s->world[2].warmed?(1u<<2):0)|(s->ub_mixed&&s->world[4].warmed?(1u<<4):0)|(s->od_mixed&&s->world[5].warmed?(1u<<5):0);
 }
 else if(s->pair_proof)mask&=(s->world[3].warmed||s->world[3].entered?(1u<<3):0)|(s->world[6].warmed||s->world[6].entered?(1u<<6):0);
 else if(s->pc_portal){for(unsigned id=3;id<=6;id+=3)if(!s->world[id].warmed||!s->world[id].device.tardis_inside)mask&=~(1u<<id);}
 else if(s->seamless)mask&=(s->world[7].entered||!s->resume_proof?(1u<<7):0)|(s->world[4].warmed?(1u<<4):0)|(s->world[1].warmed?(1u<<1):0)|(s->world[2].warmed?(1u<<2):0)|(s->world[5].warmed?(1u<<5):0);
 return s->sealed||(s->pc_owned&&(!s->pc_portal||!s->pc_saved||s->pc_cold))||s->pc.event.state==XGBA_PC_PORTAL_READY||s->pc.event.state==XGBA_PC_READY||s->pc.event.state==XGBA_PC_REFUSED||s->pc.event.state==XGBA_PC_SAVE_READY||s->pc.event.state==XGBA_PC_RECOVERY_READY?0:mask;
}
static void activate(struct Session *s,unsigned id){
 s->active=id;struct World *w=s->world+id;++s->generation;memset(&s->pc,0,sizeof(s->pc));s->pc.event.route=id;s->pc.event.generation=s->generation;
 if(ready(s))need(XgbaTardisArm(&w->device,w->digest,ready(s),s->generation),"failed to arm ready routes");
 else XgbaTardisDisarm(&w->device);
 printf("ACTIVE %s %s generation=%"PRIu64" ready=0x%02"PRIx32"\n",profiles[id].name,w->entered?"resumed":"cold",s->generation,ready(s));
 w->entered=true;
}
/* Saved checkpoints are explicit in this headless proof. The native game's
 * live state is NOT serialized into a cross-game record. No stale cached
 * ownership can be resumed: each shared destination mounts a new native core. */
static uint8_t *clone_flash(struct World *w){
 if(!w->entered){uint8_t *p=malloc(FLASH);if(p)memcpy(p,w->resident_baseline?w->resident_baseline:w->flash,FLASH);return p;}
 void *p=NULL;size_t n=w->core->savedataClone(w->core,&p);
 if(n!=FLASH){free(p);return NULL;}return p;
}
/* Native RTC metadata is a 16-byte trailer on the save VFile, outside
 * the emulated Flash. Never regenerate it or let cold remount silently drop it. */
static int rtc_snapshot(struct World *w,uint8_t rtc[16]){
 struct GBA *gba=w->core->board;struct VFile *vf=gba->memory.savedata.vf;
 if(!vf)return 0;
 ssize_t size=vf->size(vf);if(size==FLASH)return 0;if(size!=FLASH+16)return -1;
 off_t old=vf->seek(vf,0,SEEK_CUR);if(old<0)return -1;
 bool ok=vf->seek(vf,FLASH,SEEK_SET)==FLASH&&vf->read(vf,rtc,16)==16;
 if(vf->seek(vf,old,SEEK_SET)!=old)return -1;
 return ok?16:-1;
}
static uint8_t *complete_flash(struct World *w,size_t *length){
 uint8_t *raw=clone_flash(w),rtc[16];int n=rtc_snapshot(w,rtc);
 if(!raw||n<0){free(raw);return NULL;}
 if(n){uint8_t *p=realloc(raw,FLASH+16);if(!p){free(raw);return NULL;}raw=p;memcpy(raw+FLASH,rtc,16);}
 *length=FLASH+n;return raw;
}
static void childpath(struct Session *s,const char *name,char path[128]){
 need(snprintf(path,128,"%s/%s",s->work,name)<128,"private transaction path");
}
static void cleanup_pending(struct Session *s){
 const char *names[]={"source.flash","target.flash","projected.flash","candidate.json","source.snapshot","target.snapshot","candidate.plan","joint-source.flash","joint-source.plan"};
 for(unsigned i=0;i<sizeof(names)/sizeof(*names);i++){char p[128];childpath(s,names[i],p);unlink(p);}
}
static bool private_bytes(const char *path,const uint8_t *bytes,size_t len){
 FILE *f=fopen(path,"wbx");if(!f)return false;
 bool ok=fwrite(bytes,1,len,f)==len&&!fflush(f)&&!fsync(fileno(f));
 return !fclose(f)&&ok;
}
/* Native Unbound v2.1.1.1 callback, ordinary field object and save
 * geometry are pinned by the exact prepared guest ROM. Title/menu frames
 * render into the candidate's private LCD; never the visible world buffer. */
#define UB_CB1 0x030030f0u
#define UB_CB2 0x030030f4u
#define UB_LIVE_PLAYER 0x02036e38u
#define UB_FIELD_CB1 0x08056535u
#define UB_FIELD_CB2 0x080565b5u
static uint32_t rd32(const uint8_t *b){return (uint32_t)b[0]|(uint32_t)b[1]<<8|(uint32_t)b[2]<<16|(uint32_t)b[3]<<24;}
static unsigned rd16(const uint8_t *b){return b[0]|(unsigned)b[1]<<8;}
static const uint8_t *native_section(const uint8_t *raw,unsigned id,uint32_t signature){
 const uint8_t *best=NULL;uint32_t gen=0;
 for(unsigned i=0;i<28;i++){const uint8_t *b=raw+i*0x1000;
  if(rd16(b+0xff4)!=id||rd32(b+0xff8)!=signature)continue;
  if(!best||rd32(b+0xffc)>gen){best=b;gen=rd32(b+0xffc);}
 }
 return best;
}
static bool ub_field_ready(struct World *w,const uint8_t *saved){
 struct mCore *c=w->core;
 if(c->busRead32(c,UB_CB1)!=UB_FIELD_CB1||c->busRead32(c,UB_CB2)!=UB_FIELD_CB2)return false;
 const uint8_t *p=saved+0x6a0;
 /* Ordinary active local player, native map ID/group/GFX and current
  * coordinates including border offset, no forced warp or script writes. */
 for(unsigned i=5;i<=10;i++)if(c->busRead8(c,UB_LIVE_PLAYER+i)!=p[i])return false;
 for(unsigned i=16;i<=19;i++)if(c->busRead8(c,UB_LIVE_PLAYER+i)!=p[i])return false;
 unsigned colors=0;for(unsigned i=1;i<W*H;i++)if(w->lcd[i]!=w->lcd[0]){if(++colors>100)return true;}
 return false;
}
static void hidden_frames(struct World *w,unsigned key,unsigned count){
 for(unsigned i=0;i<count;i++){w->core->setKeys(w->core,key);w->core->runFrame(w->core);}
 w->core->setKeys(w->core,0);
}
static bool seamless_unbound(struct World *w){
 const uint8_t *sb1=native_section(w->flash,1,0x01121999u),*sb2=native_section(w->flash,0,0x01121999u);
 if(!w->gated||!sb1||!sb2||sb2[8]>1||sb1[0x6a0+5]!=7*sb2[8])return false;
 /* Initial true native Shadow Base checkpoint only until more arrival
  * profiles are verified. No progression flags are ever changed here. */
 const uint8_t *row=sb1+0x6a0;
 if(row[8]!=0xff||row[9]!=10||row[10]!=4||rd16(row+16)!=10||rd16(row+18)!=11)return false;
 struct mCore *c=w->core;
 hidden_frames(w,0,1000);
 uint32_t title=c->busRead32(c,UB_CB2);
 if(title!=0x08078b9du){printf("UB prewarm title %08x\n",title);return false;}
 hidden_frames(w,1u<<3,1);hidden_frames(w,0,90);
 uint32_t menu=c->busRead32(c,UB_CB2);if(menu!=0x08078b9du){printf("UB prewarm menu %08x\n",menu);return false;}
 hidden_frames(w,1u,1);hidden_frames(w,0,180);
 uint32_t cont=c->busRead32(c,UB_CB2);if(cont!=0x0800c2d5u){printf("UB prewarm continue %08x\n",cont);return false;}
 hidden_frames(w,1u,1);hidden_frames(w,0,180);
 unsigned stable=0;
 for(unsigned i=0;i<360;i++){hidden_frames(w,0,1);if(ub_field_ready(w,sb1)){if(++stable==12)break;}else stable=0;}
 if(stable!=12){const char *dbg=getenv("XGBA_PREWARM_DEBUG_LCD");if(dbg){FILE *fp=fopen(dbg,"wbx");if(fp){fwrite(w->lcd,sizeof(mColor),W*H,fp);fclose(fp);}}printf("UB prewarm stable=%u callbacks=%08x/%08x fieldPos=%u,%u\n",stable,c->busRead32(c,UB_CB1),c->busRead32(c,UB_CB2),c->busRead16(c,UB_LIVE_PLAYER+16),c->busRead16(c,UB_LIVE_PLAYER+18));return false;}
 void *actual=NULL;size_t n=c->savedataClone(c,&actual);
 bool unchanged=actual&&n==FLASH&&!memcmp(actual,w->flash,FLASH);free(actual);
 if(!unchanged){puts("UB prewarm Flash changed");return false;}
 printf("RESIDENT PREWARM UB hidden title=%08x menu=%08x continue=%08x; stable field callbacks=%08x/%08x map=%u,%u position=%u,%u gfx=%u; projected Flash exact\n",title,menu,cont,UB_FIELD_CB1,UB_FIELD_CB2,row[10],row[9],rd16(row+16)-7,rd16(row+18)-7,row[5]);
 return true;
}
/* Exact stock FireRed prepared native Pallet checkpoint. Both FR and
 * UB use the same field callback/player ABI but stock title/Continue
 * requires an additional native A at startup. */
static bool seamless_firered(struct World *w){
 const uint8_t *sb1=native_section(w->flash,1,0x08012025u),*sb2=native_section(w->flash,0,0x08012025u);
 if(!sb1||!sb2||sb2[8]>1||sb1[0x6a5]!=7*sb2[8])return false;
 const uint8_t *row=sb1+0x6a0;
 char hash[65];hex(w->digest,hash);bool boarded=!strcmp(hash,FR_WALK_ROM)||!strcmp(hash,JOHTO_START_FR_ROM)||!strcmp(hash,VIS_FR_ROM);
 if(row[8]!=0xff||row[9]!=0||row[10]!=3||rd16(row+16)!=(boarded?27:13)||rd16(row+18)!=(boarded?21:15))return false;
 struct mCore *c=w->core;hidden_frames(w,0,1000);
 uint32_t title=c->busRead32(c,UB_CB2);if(title!=0x080ec9d5u)return false;
 hidden_frames(w,1u<<3,1);hidden_frames(w,0,90);
 if(c->busRead32(c,UB_CB2)!=0x08078b9du)return false;
 hidden_frames(w,1u,1);hidden_frames(w,0,180);
 if(c->busRead32(c,UB_CB2)!=0x08078b9du)return false;
 hidden_frames(w,1u,1);hidden_frames(w,0,360);
 if(c->busRead32(c,UB_CB2)!=0x0800c2d5u)return false;
 hidden_frames(w,1u,1);hidden_frames(w,0,400);
 unsigned stable=0;
 for(unsigned i=0;i<360;i++){hidden_frames(w,0,1);if(ub_field_ready(w,sb1)){if(++stable==12)break;}else stable=0;}
 if(stable!=12){
  /* Exact progressed Pallet checkpoint may restore its older cached player
   * coordinates at cold startup. Move by ordinary native controller only,
   * before activating the proof. Never patch position or inject route input. */
  uint8_t sha[32];char h[65];XgbaProviderSha256(w->flash,FLASH,sha);hex(sha,h);
  if(strcmp(h,"d36d6dddf77b09ba2d95424a37d552a3bfa9b37748461572ae833102c5efec71")||c->busRead32(c,UB_CB1)!=UB_FIELD_CB1||c->busRead32(c,UB_CB2)!=UB_FIELD_CB2||c->busRead16(c,UB_LIVE_PLAYER+16)!=24||c->busRead16(c,UB_LIVE_PLAYER+18)!=21)return false;
  for(unsigned j=0;j<3&&c->busRead16(c,UB_LIVE_PLAYER+16)<27;j++){hidden_frames(w,1u<<4,16);hidden_frames(w,0,30);}
  if(!ub_field_ready(w,sb1)){printf("FR resume ordinary native move failed x=%u y=%u\n",c->busRead16(c,UB_LIVE_PLAYER+16),c->busRead16(c,UB_LIVE_PLAYER+18));return false;}
  hidden_frames(w,1u<<6,1);hidden_frames(w,0,30);
 }
 void *actual=NULL;size_t n=c->savedataClone(c,&actual);bool exact=actual&&n==FLASH&&!memcmp(actual,w->flash,FLASH);free(actual);
 if(exact)puts("RESIDENT PREWARM FR native Pallet field callback and exact projected Flash; startup only");else printf("FR native Flash clone mismatch n=%zu\n",n);
 return exact;
}
/* Exact natural Odyssey Talrega native field. Initial local pair is held
 * in a prewarmed private context; no canonical commitment or public gameplay
 * starts there until the actual TARDIS projection is validated. */
static bool seamless_odyssey(struct World *w){
 const uint8_t *sb1=native_section(w->flash,1,0x08012025u),*sb2=native_section(w->flash,0,0x08012025u);
 if(!sb1||!sb2||sb2[8]!=0||rd16(sb1)!=14||rd16(sb1+2)!=15||sb1[4]!=3||sb1[5]!=7)return false;
 const uint8_t *row=sb1+0x6a0;
 if(row[5]!=0||row[8]!=0xff||(row[9]!=19&&row[9]!=7)||row[10]!=3||rd16(row+16)!=21||rd16(row+18)!=22)return false;
 struct mCore *c=w->core;hidden_frames(w,0,1000);
 if(c->busRead32(c,UB_CB2)!=0x08078b9du)return false;
 hidden_frames(w,1u<<3,1);hidden_frames(w,0,90);
 if(c->busRead32(c,UB_CB2)!=0x08078b9du)return false;
 hidden_frames(w,1u,1);hidden_frames(w,0,180);
 if(c->busRead32(c,UB_CB2)!=0x08c05ef5u)return false;
 hidden_frames(w,1u,1);hidden_frames(w,0,360);
 unsigned stable=0;
 for(unsigned i=0;i<360;i++){
  hidden_frames(w,0,1);
  bool field=ub_field_ready(w,sb1)&&c->busRead32(c,0x02036dfcu)==0x087bb25cu;
  if(field){if(++stable==12)break;}else stable=0;
 }
 if(stable!=12)return false;
 void *actual=NULL;size_t n=c->savedataClone(c,&actual);bool exact=actual&&n==FLASH&&!memcmp(actual,w->flash,FLASH);free(actual);
 if(exact)puts("RESIDENT PREWARM OD native Talrega field, exact natural local records; startup only");
 return exact;
}
/* Exact native EE source ELF symbol and map validation, separate ABI. */
#define EE_MAIN 0x030066d0u
#define EE_SB1_PTR 0x030051d4u
#define EE_PLAYER_AVATAR 0x020015c4u
#define EE_OBJECTS 0x020015f4u
#define EE_PARTIES 0x02031b64u
#define EE_PARTY_COUNT 0x02031b54u
static bool seamless_ee(struct World *w){
 const uint8_t *sb1=native_section(w->flash,1,0x08012025u),*sb2=native_section(w->flash,0,0x08012025u);
 if(!sb1||!sb2||rd16(sb1)!=2||rd16(sb1+2)!=17||sb1[4]!=0||sb1[5]!=9||sb2[8]>1)return false;
 struct mCore *c=w->core;hidden_frames(w,0,1000);
 if(c->busRead32(c,EE_MAIN+4)!=0x0815f711u)return false;
 hidden_frames(w,1u<<3,8);hidden_frames(w,0,80);
 if(c->busRead32(c,EE_MAIN+4)!=0x08211b61u)return false;
 hidden_frames(w,1u<<3,8);hidden_frames(w,0,80);
 hidden_frames(w,1u,8);hidden_frames(w,0,120);
 if(c->busRead32(c,EE_MAIN+4)!=0x0817a3a9u)return false;
 hidden_frames(w,1u,1);hidden_frames(w,0,150);hidden_frames(w,0,120);
 if(c->busRead32(c,EE_MAIN)!=0x08191119u||c->busRead32(c,EE_MAIN+4)!=0x08193c89u)return false;
 uint32_t a=c->busRead8(c,EE_PLAYER_AVATAR+5);if(a>=16)return false;uint32_t p=EE_OBJECTS+36*a;
 if(c->busRead8(c,p+8)!=0xff||c->busRead8(c,p+9)!=9||c->busRead8(c,p+10)!=0||c->busRead16(c,p+16)!=9||c->busRead16(c,p+18)!=24||c->busRead8(c,EE_PLAYER_AVATAR+7)!=sb2[8])return false;
 if(c->busRead32(c,0x02001b0cu)!=0x08df23f8u)return false;
 void *actual=NULL;size_t n=c->savedataClone(c,&actual);
 bool exact=actual&&n==FLASH&&!memcmp(actual,w->flash,FLASH);free(actual);
 if(exact)puts("RESIDENT PREWARM EE exact native Littleroot field, native callbacks and projected Flash; startup only");
 return exact;
}
/* Bounded live H&S party patch. Exact native live addresses independently
 * identified on genuine one- and five-member cold game states, including
 * dynamic saveblock pointer and fixed live party/count. Native party bytes
 * and native saveblock mirror must both agree with suspended saved bytes.
 * R25 independently proved consumption of Repel, Oran Berry and TM35.
 * Those three native pocket decreases are now independently reconciled;
 * all other changes are refused, including unreviewed bags and PC. */
struct LiveByte {uint32_t addr;uint8_t before,after;};
struct LivePlan {struct LiveByte bytes[1600];size_t n;};
static bool append_change(struct mCore *c,struct LivePlan *plan,uint32_t addr,uint8_t old,uint8_t new){
 if(c->busRead8(c,addr)!=old)return false;
 if(old!=new){if(plan->n>=sizeof(plan->bytes)/sizeof(*plan->bytes))return false;plan->bytes[plan->n++]=(struct LiveByte){addr,old,new};}
 return true;
}
#define PAIR_SNAPSHOT_HEAD 84u
#define PAIR_SNAPSHOT_RAM 0x40000u
#define PAIR_SNAPSHOT_SIZE (PAIR_SNAPSHOT_HEAD+PAIR_SNAPSHOT_RAM)
static void put32le(uint8_t*p,uint32_t n){for(unsigned i=0;i<4;i++)p[i]=(uint8_t)(n>>(8*i));}
static uint8_t* pair_native_snapshot(struct World*w,const uint8_t*flash){
 struct mCore*c=w->core;uint8_t*p=malloc(PAIR_SNAPSHOT_SIZE);if(!p)return NULL;
 memcpy(p,"XGBS",4);memcpy(p+4,w->digest,32);XgbaProviderSha256(flash,FLASH,p+36);
 static const unsigned ptr[]={0x03005008u,0x0300500cu,0x030030f0u,0x030030f4u};
 for(unsigned i=0;i<4;i++)put32le(p+68+i*4,c->busRead32(c,ptr[i]));
 uint32_t sb1=rd32(p+68),sb2=rd32(p+72);if(sb1<0x02000000u||sb1>0x02040000u-0x3d68u||sb2<0x02000000u||sb2>0x02040000u-0xf24u||((sb1|sb2)&3u)){free(p);return NULL;}
 for(unsigned i=0;i<PAIR_SNAPSHOT_RAM;i++)p[PAIR_SNAPSHOT_HEAD+i]=c->busRead8(c,0x02000000u+i);
 return p;
}
static bool pair_snapshot_current(struct World*w,const uint8_t*flash,const uint8_t*expected){
 void*actual=NULL;size_t n=w->core->savedataClone(w->core,&actual);
 if(!actual||n!=FLASH||memcmp(actual,flash,FLASH)){free(actual);return false;}free(actual);
 uint8_t *p=pair_native_snapshot(w,flash);bool ok=p&&!memcmp(p,expected,PAIR_SNAPSHOT_SIZE);free(p);return ok;
}
static bool in_span(uint32_t a,uint32_t base,uint32_t span){return a>=base&&a-base<span;}
static bool paired_bag_address(unsigned route,uint32_t addr,uint32_t sb1){
 if(in_span(addr,sb1+0x38u,200u)||in_span(addr,0x02024284u,200u))return true;
 if(route==3)return in_span(addr,sb1+0x430u,13u*4);
 return route==6&&(in_span(addr,0x0203bb20u,450u*4)||in_span(addr,0x0203c354u,50u*4));
}
/* Independent C Flash allowlist; Python also verifies all native checksums,
 * semantic pocket rows, old/new owner and exact extension reconstruction. */
static bool paired_bag_flash_bounds(unsigned route,const uint8_t*old,const uint8_t*next){
 if(route!=3&&route!=6)return false;
 const uint8_t *a=native_section(old,1,0x08012025u),*b=native_section(next,1,0x08012025u);
 if(!a||!b||a-old!=b-next||rd32(a+0x34)!=2||rd32(b+0x34)!=2)return false;
 size_t p=a-old;
 size_t start[5]={0},end[5]={0},ext[5]={0},off=0;
 if(route==6){
  static const unsigned ids[]={0,4,13},lo[]={0xf24,0xd98,0x450};
  for(unsigned j=0;j<3;j++){
   const uint8_t*u=native_section(old,ids[j],0x08012025u),*v=native_section(next,ids[j],0x08012025u);
   if(!u||!v||u-old!=v-next)return false;
   start[j]=u-old+lo[j];end[j]=u-old+0xff0;ext[j]=off;off+=end[j]-start[j];
  }
  for(unsigned j=3;j<5;j++){start[j]=(30+j-3)*4096;end[j]=start[j]+0xff0;ext[j]=off;off+=0xff0;}
  if(off!=0x2ea4)return false;
 }
 for(size_t i=0;i<FLASH;i++)if(old[i]!=next[i]){
  bool allowed=(i>=p+0x38&&i<p+0x100)||(i>=p+0xff6&&i<p+0xff8);
  if(route==3)allowed|=i>=p+0x430&&i<p+0x430+13*4;
  else for(unsigned j=0;j<5;j++)if(i>=start[j]&&i<end[j]){
   size_t k=ext[j]+i-start[j];
   allowed|=(k>=0x9ac&&k<0x9ac+450*4)||(k>=0x11e0&&k<0x11e0+50*4);
  }
  if(!allowed)return false;
 }
 return true;
}
static bool paired_bag_plan(struct World*w,unsigned route,const uint8_t*old,const uint8_t*next,const uint8_t*captured,const char*path,struct LivePlan*plan){
 struct stat st;if(lstat(path,&st)||!S_ISREG(st.st_mode)||st.st_size<104||st.st_size>104+8*1600||((st.st_size-104)&7))return false;
 uint8_t*raw=input(path,st.st_size);uint32_t n=rd32(raw+100);bool ok=false;
 if(memcmp(raw,"XGBP",4)||n>1600||104+8*n!=(uint32_t)st.st_size||!pair_snapshot_current(w,old,captured)||!paired_bag_flash_bounds(route,old,next))goto done;
 uint8_t hash[32];XgbaProviderSha256(old,FLASH,hash);if(memcmp(hash,raw+4,32))goto done;
 XgbaProviderSha256(next,FLASH,hash);if(memcmp(hash,raw+36,32))goto done;
 XgbaProviderSha256(captured,PAIR_SNAPSHOT_SIZE,hash);if(memcmp(hash,raw+68,32))goto done;
 uint32_t sb1=rd32(captured+68);struct LivePlan p={0};
 for(unsigned i=0;i<n;i++){
  const uint8_t*r=raw+104+8*i;uint32_t a=rd32(r);
  if(!paired_bag_address(route,a,sb1)||r[4]==r[5]||r[6]||r[7]||!append_change(w->core,&p,a,r[4],r[5]))goto done;
  for(unsigned j=0;j<i;j++)if(a==p.bytes[j].addr)goto done;
 }
 *plan=p;ok=true;
done:free(raw);return ok;
}
static const struct HnsBagField {unsigned offset,slots,id;} hns_fields[]={
 {0x564,236,114},{0xaa0,160,616},{0xd20,66,520}
};
static bool hns_bag_byte(size_t i){
 for(unsigned j=0;j<sizeof(hns_fields)/sizeof(*hns_fields);j++){
  const struct HnsBagField *f=hns_fields+j;if(i>=f->offset&&i<f->offset+4*f->slots)return true;
 }
 return false;
}
static bool hns_bag_plan(struct mCore *c,struct LivePlan *plan,uint32_t sb1,const uint8_t *a,const uint8_t *b,const uint8_t *a0){
 /* Exact shipped H&S v2.0.6 native cold field probe located SB2 at
  * gSaveBlock2Ptr 0x030041d4. Verify trainer identity and all decoded
  * live pocket bytes against the authenticated suspended Flash before
  * accepting any mutation. The key is never written. */
 uint32_t sb2=c->busRead32(c,0x030041d4u);
 if(sb2<0x02000000u||sb2+0x100u>=0x02040000u)return false;
 for(unsigned i=0;i<14;i++)if(c->busRead8(c,sb2+i)!=a0[i])return false;
 unsigned sk=rd16(a0+0xac),lk=c->busRead16(c,sb2+0xac);
 for(unsigned j=0;j<sizeof(hns_fields)/sizeof(*hns_fields);j++){
  const struct HnsBagField *f=hns_fields+j;unsigned start=f->offset;
  if(!hns_bag_decrease(a+start,b+start,f->slots,sk,f->id))return false;
  for(unsigned i=0;i<f->slots;i++){
   unsigned o=start+4*i,ai=rd16(a+o),bi=rd16(b+o),aq=rd16(a+o+2)^sk^lk,bq=rd16(b+o+2)^sk^lk;
   if(!append_change(c,plan,sb1+o,(uint8_t)ai,(uint8_t)bi)||!append_change(c,plan,sb1+o+1,(uint8_t)(ai>>8),(uint8_t)(bi>>8))||
      !append_change(c,plan,sb1+o+2,(uint8_t)aq,(uint8_t)bq)||!append_change(c,plan,sb1+o+3,(uint8_t)(aq>>8),(uint8_t)(bq>>8)))return false;
  }
 }
 return true;
}
static bool hns_party_plan(struct World *w,const uint8_t *old,const uint8_t *next,struct LivePlan *plan){
 const uint8_t *a=native_section(old,1,0x08012025u),*b=native_section(next,1,0x08012025u),*a2=native_section(old,2,0x08012025u),*b2=native_section(next,2,0x08012025u);
 if(!a||!b||!a2||!b2||a-old!=b-next||a2-old!=b2-next||a[0x238]>6||b[0x238]>6)return false;
 size_t off=a-old,off2=a2-old,flag=0x1a9e - 3968;
 bool bag=false;
 for(size_t i=0;i<FLASH;i++)if(old[i]!=next[i]){
  bool item=i>=off&&hns_bag_byte(i-off);bag|=item;
  bool approved=item||i==off+0x238||(i>=off+0x23c&&i<off+0x23c+600)||i==off2+flag||(i>=off+0xff6&&i<off+0xff8)||(i>=off2+0xff6&&i<off2+0xff8);
  if(!approved)return false;
 }
 if(a2[flag]!=b2[flag]&&((a2[flag]^b2[flag])!=1||(b2[flag]&1)==0))return false;
 struct mCore *c=w->core;uint32_t sb1=c->busRead32(c,0x030041d8u);
 if(sb1<0x02000000u||sb1+0x3d00u>=0x02040000u)return false;
 if(!append_change(c,plan,sb1+0x238,a[0x238],b[0x238])||!append_change(c,plan,0x020342a4u,a[0x238],b[0x238]))return false;
 for(unsigned i=0;i<600;i++)if(!append_change(c,plan,sb1+0x23c+i,a[0x23c+i],b[0x23c+i])||!append_change(c,plan,0x02034764u+i,a[0x23c+i],b[0x23c+i]))return false;
 if(!append_change(c,plan,sb1+0x1a9e,a2[flag],b2[flag]))return false;
 if(bag){
  const uint8_t *a0=native_section(old,0,0x08012025u),*b0=native_section(next,0,0x08012025u);
  if(!a0||!b0||a0-old!=b0-next||memcmp(a0,b0,0x1000)||!hns_bag_plan(c,plan,sb1,a,b,a0))return false;
 }
 return plan->n>0;
}
/* EE live party plan: reviewed 100-byte modern records, exact mirror and
 * flag in actual source-built ABI. Verify each unchanged byte, not just diffs. */
static bool ee_party_plan(struct World *w,const uint8_t *old,const uint8_t *next,struct LivePlan *plan){
 const uint8_t *a=native_section(old,1,0x08012025u),*b=native_section(next,1,0x08012025u),*a2=native_section(old,2,0x08012025u),*b2=native_section(next,2,0x08012025u);
 if(!a||!b||!a2||!b2||a-old!=b-next||a2-old!=b2-next||a[0x234]>6||b[0x234]>6)return false;
 size_t off=a-old,off2=a2-old,flag=0x137c-3968;
 for(size_t i=0;i<FLASH;i++)if(old[i]!=next[i]){
  bool approved=i==off+0x234||(i>=off+0x238&&i<off+0x238+600)||i==off2+flag||(i>=off+0xff6&&i<off+0xff8)||(i>=off2+0xff6&&i<off2+0xff8);
  if(!approved)return false;
 }
 if(a2[flag]!=b2[flag]&&((a2[flag]^b2[flag])!=1||(b2[flag]&1)==0))return false;
 struct mCore *c=w->core;uint32_t sb1=c->busRead32(c,EE_SB1_PTR);
 if(sb1<0x02000000u||sb1+0x3d00u>=0x02040000u)return false;
 if(!append_change(c,plan,sb1+0x234,a[0x234],b[0x234])||!append_change(c,plan,EE_PARTY_COUNT,a[0x234],b[0x234]))return false;
 for(unsigned i=0;i<600;i++)if(!append_change(c,plan,sb1+0x238+i,a[0x238+i],b[0x238+i])||!append_change(c,plan,EE_PARTIES+i,a[0x238+i],b[0x238+i]))return false;
 if(!append_change(c,plan,sb1+0x137c,a2[flag],b2[flag]))return false;
 return plan->n>0;
}
/* Exact Unbound 2.1.1.1 native party ABI independently cold-verified.
 * Whole Flash difference whitelist excludes extension sectors, other flags,
 * story, identity, bags and PC. Both live party and SB1 mirror must match. */
static bool ub_party_plan(struct World *w,const uint8_t *old,const uint8_t *next,struct LivePlan *plan){
 const uint8_t *a=native_section(old,1,0x01121999u),*b=native_section(next,1,0x01121999u);
 if(!a||!b||a-old!=b-next||rd32(a+0x34)>6||rd32(b+0x34)>6)return false;
 size_t off=a-old,flag=0xfe5;
 for(size_t i=0;i<FLASH;i++)if(old[i]!=next[i]){
  bool approved=(i>=off+0x34&&i<off+0x38)||(i>=off+0x38&&i<off+0x38+600)||i==off+flag||(i>=off+0xff6&&i<off+0xff8);
  if(!approved)return false;
 }
 if(a[flag]!=b[flag]&&((a[flag]^b[flag])!=1||(b[flag]&1)==0))return false;
 struct mCore *c=w->core;uint32_t sb1=c->busRead32(c,0x03005008u);
 if(sb1<0x02000000u||sb1+0x3d00u>=0x02040000u)return false;
 for(unsigned i=0;i<4;i++)if(!append_change(c,plan,sb1+0x34+i,a[0x34+i],b[0x34+i]))return false;
 if(!append_change(c,plan,0x02024029u,a[0x34],b[0x34]))return false;
 for(unsigned i=0;i<600;i++)if(!append_change(c,plan,sb1+0x38+i,a[0x38+i],b[0x38+i])||!append_change(c,plan,0x02024284u+i,a[0x38+i],b[0x38+i]))return false;
 if(!append_change(c,plan,sb1+flag,a[flag],b[flag]))return false;
 return plan->n>0;
}
/* Stock FR party and the reviewed R25 native bag pockets. Whole Flash
 * candidate is constrained; all live pocket bytes must match old Flash after
 * applying the live engine's existing quantity key. */
static bool fr_live_name(const uint8_t *name){
 for(unsigned i=0;i<8;i++){
  if(name[i]==255)return i!=0;
  if(name[i]&& (name[i]<0xbb||name[i]>=0xef))return false;
 }
 return false;
}
static bool fr_party_bag_plan(struct World *w,const uint8_t *old,const uint8_t *next,struct LivePlan *plan){
 const uint8_t *a=native_section(old,1,0x08012025u),*b=native_section(next,1,0x08012025u),*a0=native_section(old,0,0x08012025u),*b0=native_section(next,0,0x08012025u),*a2=native_section(old,2,0x08012025u),*b2=native_section(next,2,0x08012025u);
 if(!a||!b||!a0||!b0||!a2||!b2||a-old!=b-next||a0-old!=b0-next||a2-old!=b2-next||rd32(a+0x34)>6||rd32(b+0x34)>6)return false;
 const unsigned flag=0xee0+0x847/8,rel=flag-3968;
 const unsigned starter=0xee0+0x828/8,startrel=starter-3968;
 size_t off=a-old,off0=a0-old,off2=a2-old;bool bag=false;
 bool identity=memcmp(a0,b0,0x1000)!=0,startflag=a2[startrel]!=b2[startrel];
 bool first=identity||startflag;
 /* Permit identity only for an unentered, same-avatar first arrival
  * whose reviewed bridge imports a real party and unlocks its menu.
  * No gender/graphics/template or already-owned party rewrite here. */
 if(first&&(w->entered||rd32(a+0x34)!=0||rd32(b+0x34)==0||
            a0[8]>1||a0[8]!=b0[8]||!fr_live_name(a0)||!fr_live_name(b0)||(a2[startrel]&1)||
            (a2[startrel]^b2[startrel])!=1||!(b2[startrel]&1)))return false;
 for(size_t i=0;i<FLASH;i++)if(old[i]!=next[i]){
  bool pocket=false;
  for(unsigned k=0;k<sizeof(fr_fields)/sizeof(*fr_fields);k++){
   const struct FrBagField *f=fr_fields+k;
   pocket|=i>=off+f->off&&i<off+f->off+4*f->slots;
  }
  bool flagbyte=i==off2+rel;bag|=pocket||flagbyte;
  bool who=identity&&((i>=off0&&i<off0+8)||(i>=off0+10&&i<off0+14)||(i>=off0+0xff6&&i<off0+0xff8));
  bool approved=who||(startflag&&i==off2+startrel)||pocket||flagbyte||(i>=off+0x34&&i<off+0x38+600)||(i>=off+0xff6&&i<off+0xff8)||(i>=off2+0xff6&&i<off2+0xff8);
  if(!approved)return false;
 }
 struct mCore *c=w->core;uint32_t sb1=c->busRead32(c,0x03005008u),sb2=c->busRead32(c,0x0300500cu);
 if(sb1<0x02000000u||sb1>0x02040000u-0x3d01u||sb2<0x02000000u||sb2>0x02040000u-0xf23u)return false;
 for(unsigned i=0;i<4;i++)if(!append_change(c,plan,sb1+0x34+i,a[0x34+i],b[0x34+i]))return false;
 if(!append_change(c,plan,0x02024029u,a[0x34],b[0x34]))return false;
 for(unsigned i=0;i<600;i++)if(!append_change(c,plan,sb1+0x38+i,a[0x38+i],b[0x38+i])||!append_change(c,plan,0x02024284u+i,a[0x38+i],b[0x38+i]))return false;
 {
  unsigned sk=rd16(a0+0xf20),lk=c->busRead16(c,sb2+0xf20);
  for(unsigned i=0;i<14;i++)if(!append_change(c,plan,sb2+i,a0[i],b0[i]))return false;
  if(first&&!append_change(c,plan,sb1+starter,a2[startrel],b2[startrel]))return false;
  if((bag&&!fr_bag_projection(a,b,sk,a2[rel],b2[rel]))||!append_change(c,plan,sb1+flag,a2[rel],b2[rel]))return false;
  for(unsigned k=0;k<sizeof(fr_fields)/sizeof(*fr_fields);k++){
   const struct FrBagField *f=fr_fields+k;
   for(unsigned i=0;i<f->slots;i++){
    unsigned o=f->off+4*i,ai=rd16(a+o),bi=rd16(b+o),aq=rd16(a+o+2)^sk^lk,bq=rd16(b+o+2)^sk^lk;
    if(!append_change(c,plan,sb1+o,(uint8_t)ai,(uint8_t)bi)||!append_change(c,plan,sb1+o+1,(uint8_t)(ai>>8),(uint8_t)(bi>>8))||
       !append_change(c,plan,sb1+o+2,(uint8_t)aq,(uint8_t)bq)||!append_change(c,plan,sb1+o+3,(uint8_t)(aq>>8),(uint8_t)(bq>>8)))return false;
   }
  }
 }
 return plan->n>0;
}
#include "xgba_tardis_odyssey_live.h"
/* Pair bridge uses the same native transaction publication path as the
 * existing pilot. Exact R67/R69 builds only, both aliases checked, no PC or
 * bag mutation. Route/UI prewarm gates remain separately required. */
static bool three_ghost_party_plan(struct World*w,const uint8_t*old,const uint8_t*next,struct LivePlan*plan){
 char h[65];hex(w->digest,h);if(strcmp(h,THREE_GG_ROM)&&strcmp(h,THREE_GG_SQUIRTLE_ROM)&&strcmp(h,THREE_GG_FRAMED_ROM)&&strcmp(h,THREE_GG_COMBINED_VISUAL_ROM))return false;
 const uint8_t*a=native_section(old,1,0x08012025u),*b=native_section(next,1,0x08012025u);
 if(!a||!b||a-old!=b-next||rd32(a+0x34)!=0||rd32(b+0x34)!=1)return false;
 size_t off=a-old;
 for(size_t i=0;i<FLASH;i++)if(old[i]!=next[i]&&!(i>=off+0x34&&i<off+0x38+100)&&!(i>=off+0xff6&&i<off+0xff8))return false;
 struct mCore*c=w->core;uint32_t sb=c->busRead32(c,0x03005008u);
 if(sb<0x02000000u||sb+0x38+600>=0x02040000u||c->busRead32(c,sb+0x34)!=0||c->busRead8(c,0x02024029u)!=0)return false;
 for(unsigned i=0;i<4;i++)if(!append_change(c,plan,sb+0x34+i,a[0x34+i],b[0x34+i]))return false;
 if(!append_change(c,plan,0x02024029u,a[0x34],b[0x34]))return false;
 for(unsigned i=0;i<600;i++)if(!append_change(c,plan,sb+0x38+i,a[0x38+i],b[0x38+i])||!append_change(c,plan,0x02024284u+i,a[0x38+i],b[0x38+i]))return false;
 return plan->n>0;
}
static bool pair_party_plan(struct World *w,unsigned route_id,const uint8_t *old,const uint8_t *next,struct LivePlan *plan){
 char h[65];hex(w->digest,h);
 bool gg=route_id==3&&(!strcmp(h,"d927cc661dfe1aae8f2a0831b7d632797700e9ad4a6be2177d25056cbf01f4a5")||!strcmp(h,"c630efd2e8e26f60c3cbd3a131ec996b1046ac28586c9d4e52df42f18cc2404e"));
 bool fr=route_id==1&&!strcmp(h,MIXED_FR_ROM);
 bool rr=route_id==6&&!strcmp(h,"26f4427e209f754ff235b6918b0e99177549374c254954594f796169ed4d8140");
 if(!gg&&!rr&&!fr)return false;
 unsigned count=fr?1:2;
 const uint8_t *a=native_section(old,1,0x08012025u),*b=native_section(next,1,0x08012025u);
 if(!a||!b||a-old!=b-next||rd32(a+0x34)!=count||rd32(b+0x34)!=count)return false;
 if(fr&&memcmp(old,next,FLASH))return false;
 size_t off=a-old;
 for(size_t i=0;i<FLASH;i++)if(old[i]!=next[i]&&
   !((i>=off+0x38&&i<off+0x100)||(i>=off+0xff6&&i<off+0xff8)))return false;
 struct mCore*c=w->core;uint32_t sb1=c->busRead32(c,0x03005008u);
 if(sb1<0x02000000u||sb1>0x02040000u-0x38u-600u)return false;
 if(c->busRead32(c,sb1+0x34u)!=count||(fr&&c->busRead8(c,0x02024029u)!=count))return false;
 struct LivePlan candidate={0};
 for(unsigned i=0;i<600;i++)if(!append_change(c,&candidate,sb1+0x38+i,a[0x38+i],b[0x38+i])||
  !append_change(c,&candidate,0x02024284u+i,a[0x38+i],b[0x38+i]))return false;
 *plan=candidate;return true;
}
static bool mixed_hns_exact_plan(struct World*w,const uint8_t*old,const uint8_t*next,struct LivePlan*plan){
 char h[65];hex(w->digest,h);if(strcmp(h,HNS_WALK_ROM)||memcmp(old,next,FLASH))return false;
 const uint8_t *a=native_section(old,1,0x08012025u),*a2=native_section(old,2,0x08012025u);
 if(!a||!a2||a[0x238]!=1||!(a2[0x1a9e - 3968]&1))return false;
 struct mCore*c=w->core;uint32_t sb1=c->busRead32(c,0x030041d8u);
 if(sb1<0x02000000u||sb1+0x3d00u>=0x02040000u||c->busRead8(c,sb1+0x238)!=1||c->busRead8(c,0x020342a4u)!=1)return false;
 if(c->busRead8(c,sb1+0x1a9e)!=a2[0x1a9e - 3968])return false;
 struct LivePlan candidate={0};
 for(unsigned i=0;i<600;i++)if(!append_change(c,&candidate,sb1+0x23c+i,a[0x23c+i],a[0x23c+i])||
 !append_change(c,&candidate,0x02034764u+i,a[0x23c+i],a[0x23c+i]))return false;
 *plan=candidate;return true;
}
static bool mixed_ee_exact_plan(struct World*w,const uint8_t*old,const uint8_t*next,struct LivePlan*plan){
 char h[65];hex(w->digest,h);if(strcmp(h,EE_WALK_AVATAR_ROM)||memcmp(old,next,FLASH))return false;
 const uint8_t *a=native_section(old,1,0x08012025u),*a2=native_section(old,2,0x08012025u);
 if(!a||!a2||a[0x234]!=1||!(a2[0x137c - 3968]&1))return false;
 struct mCore*c=w->core;uint32_t sb1=c->busRead32(c,EE_SB1_PTR);
 if(sb1<0x02000000u||sb1+0x3d00u>=0x02040000u||c->busRead8(c,sb1+0x234)!=1||c->busRead8(c,EE_PARTY_COUNT)!=1)return false;
 if(c->busRead8(c,sb1+0x137c)!=a2[0x137c - 3968])return false;
 struct LivePlan candidate={0};
 for(unsigned i=0;i<600;i++)if(!append_change(c,&candidate,sb1+0x238+i,a[0x238+i],a[0x238+i])||
 !append_change(c,&candidate,EE_PARTIES+i,a[0x238+i],a[0x238+i]))return false;
 *plan=candidate;return true;
}
/* Unbound initial native party has a distinct CFRU save and party format.
 * Only byte-identical checked native aliases; no escape flag edits. */
static bool mixed_ub_exact_plan(struct World*w,const uint8_t *old,const uint8_t *next,struct LivePlan *plan){
 char h[65];hex(w->digest,h);if(strcmp(h,UB_WALK_ROM)||memcmp(old,next,FLASH))return false;
 const uint8_t *a=native_section(old,1,0x01121999u),*a2=native_section(old,2,0x01121999u);
 if(!a||!a2||rd32(a+0x34)!=1||!(a[0xfe5]&1)||(a2[0xf]&2)||rd16(a)!=3||rd16(a+2)!=4||a[4]!=4||a[5]!=10)return false;
 struct mCore*c=w->core;uint32_t sb1=c->busRead32(c,0x03005008u);
 if(sb1<0x02000000u||sb1+0x3d00u>=0x02040000u||c->busRead32(c,sb1+0x34)!=1||c->busRead8(c,0x02024029u)!=1)return false;
 if(c->busRead8(c,sb1+0xfe5)!=a[0xfe5]||(c->busRead8(c,sb1+0xfff)&2))return false;
 struct LivePlan candidate={0};
 for(unsigned i=0;i<600;i++)if(!append_change(c,&candidate,sb1+0x38+i,a[0x38+i],a[0x38+i])||
 !append_change(c,&candidate,0x02024284u+i,a[0x38+i],a[0x38+i]))return false;
 *plan=candidate;return true;
}
/* Exact three-member Odyssey local/native pair and compatible imported card.
 * Unlike earlier generic Odyssey plan, this checks already-staged aliases;
 * it never applies any new writes or changes original local starters. */
static bool mixed_od_exact_plan(struct World*w,const uint8_t*old,const uint8_t*next,struct LivePlan*plan){
 char h[65];hex(w->digest,h);if(strcmp(h,MIXED_OD_ROM)||memcmp(old,next,FLASH))return false;
 size_t sec[14];unsigned gen=0;if(!od_live_bank(old,sec,&gen))return false;
 const uint8_t *a=old+sec[1],*z=old+sec[0];
 if(z[8]!=0||rd32(a+0x34)!=3||rd16(a)!=14||rd16(a+2)!=15||a[4]!=3||a[5]!=7||rd16(a+0x38+32)!=353||rd16(a+0x38+132)!=354||rd16(a+0x38+232)!=155)return false;
 struct mCore*c=w->core;uint32_t sb1=c->busRead32(c,0x03005008u);
 if(sb1<0x02000000u||sb1+0x3d00u>=0x02040000u||c->busRead32(c,sb1+0x34)!=3||c->busRead8(c,0x02024029u)!=3)return false;
 struct LivePlan candidate={0};
 for(unsigned i=0;i<600;i++)if(!append_change(c,&candidate,sb1+0x38+i,a[0x38+i],a[0x38+i])||
 !append_change(c,&candidate,0x02024284u+i,a[0x38+i],a[0x38+i]))return false;
 *plan=candidate;return true;
}
static bool apply_plan(struct mCore *c,const struct LivePlan *p,bool forward){
 for(size_t i=0;i<p->n;i++)c->busWrite8(c,p->bytes[i].addr,forward?p->bytes[i].after:p->bytes[i].before);
 for(size_t i=0;i<p->n;i++)if(c->busRead8(c,p->bytes[i].addr)!=(forward?p->bytes[i].after:p->bytes[i].before))return false;
 return true;
}
#include "xgba_tardis_resident_transaction.h"
#include "xgba_tardis_joint_resident.h"
/* Prepare a resident destination context once, BEFORE session activation.
 * Canonical document is not committed: the first real route must recompute
 * projection from the actual source Save and compare exact resident Flash.
 * This initial pilot refuses changed shared bytes rather than incorrectly
 * restoring a resident RAM/cache image with stale ownership. */
static bool prewarm_resident(struct Session *s,unsigned dest){
struct World *old=s->world+dest;
 char src[128],tar[128],out[128],state[128],candidate[128];
 childpath(s,"source.flash",src);childpath(s,"target.flash",tar);childpath(s,"projected.flash",out);childpath(s,"state.json",state);childpath(s,"candidate.json",candidate);
 if(dest==5){
  /* Natural Odyssey arrival has two original local starter records and
   * cannot be pre-projected from an empty H&S party. Keep exact native
   * arrival privately dormant, then project the actual acknowledged party
   * and reserved PC custody only at the real route transaction. */
  char rh[65],fh[65];uint8_t fsha[32];hex(old->digest,rh);XgbaProviderSha256(old->flash,FLASH,fsha);hex(fsha,fh);
  if(strcmp(rh,"7e7ac97dec9dd0743ee52c396b2bd2be0fdbd8af15c4370ce2a273925fff65f6")||(strcmp(fh,"b0ad102bc4ed84439cce8c7c027809928ea4983cf25c8a54c4317e42d427fefd")&&strcmp(fh,"6fc6a53a79759904ef66f2262f325f0abe3568fe5bad1c77946ba358a4915efb"))||!private_bytes(out,old->flash,FLASH))return false;
 }else{
  if(!private_bytes(src,s->world[7].flash,FLASH)||!private_bytes(tar,old->flash,FLASH))return false;
  pid_t pid=fork();if(pid<0)return false;
  if(!pid){if(dest==4)execlp("python3","python3",s->bridge,state,"heart-soul","unbound","1",src,tar,out,candidate,"--ub-story-gate",(char*)NULL);else execlp("python3","python3",s->bridge,state,"heart-soul",profiles[dest].name,"1",src,tar,out,candidate,(char*)NULL);_exit(127);}
  int st;pid_t got;do{got=waitpid(pid,&st,0);}while(got<0&&errno==EINTR);
  if(got!=pid||!WIFEXITED(st)||WEXITSTATUS(st))return false;
 }
 struct World next={0};next.rom=old->rom;next.gated=old->gated;memcpy(next.digest,old->digest,32);next.flash=input(out,FLASH);next.flash_size=FLASH;
 uint8_t orig_rtc[16],now_rtc[16];int rtc=rtc_snapshot(old,orig_rtc);
 if(rtc<0){free(next.flash);return false;}
 if(rtc==16){uint8_t *p=realloc(next.flash,FLASH+16);if(!p){free(next.flash);return false;}next.flash=p;memcpy(p+FLASH,orig_rtc,16);next.flash_size=FLASH+16;}
 mount(&next,dest);
 bool ok=(dest==4?seamless_unbound(&next):dest==2?seamless_ee(&next):dest==5?seamless_odyssey(&next):seamless_firered(&next))&&rtc_snapshot(&next,now_rtc)==rtc&&(!rtc||!memcmp(orig_rtc,now_rtc,16));
 if(ok&&s->inside_warp){
  next.device.tardis_walk_enabled=1;next.device.tardis_walk_phase=1;
  if(dest==1){hidden_frames(&next,1u<<1,1);hidden_frames(&next,0,180);hidden_frames(&next,1u<<6,1);hidden_frames(&next,0,30);}
  hidden_frames(&next,1,1);
  for(unsigned i=0;i<180&&!next.device.tardis_inside;i++)hidden_frames(&next,0,1);
  ok=next.device.tardis_inside;
  if(!ok){printf("RESIDENT PREWARM boarding not acknowledged world=%u position=%u,%u field=%08x\n",dest,next.core->busRead16(next.core,UB_LIVE_PLAYER+16),next.core->busRead16(next.core,UB_LIVE_PLAYER+18),next.core->busRead32(next.core,UB_CB2));const char *p=getenv("XGBA_PREWARM_DEBUG_LCD");if(p){FILE *f=fopen(p,"wbx");if(f){fwrite(next.lcd,sizeof(mColor),W*H,f);fclose(f);}}}
  if(ok)puts("RESIDENT PREWARM native destination boarded and hidden");
 }
 if(!ok){((struct GBA*)next.core->board)->xgbaDevice=NULL;mCoreConfigDeinit(&next.core->config);next.core->deinit(next.core);free(next.flash);free(next.lcd);return false;}
 ((struct GBA*)old->core->board)->xgbaDevice=NULL;mCoreConfigDeinit(&old->core->config);old->core->deinit(old->core);free(old->lcd);
 next.resident_baseline=old->flash;next.warmed=true;*old=next;((struct GBA*)old->core->board)->xgbaDevice=&old->device;
 cleanup_pending(s);puts("RESIDENT PREWARM COMPLETE before session activation; no canonical ownership commit, native field suspended");
 return true;
}
/* Exact owner/checkpoint acceptance replay only, not a generic save import.
 * Earlier resident process stopped; this creates new resident contexts once,
 * before activation. During actual travel the normal transaction runs unchanged.
 * No arbitrary sidecar or Flash is accepted by this diagnostic option. */
static bool resume_proof_warm(struct Session *s,unsigned id){
 struct World *w=s->world+id;bool ok=false;
 if(id==5)ok=seamless_odyssey(w);
 else if(id==1)ok=seamless_firered(w);
 else if(id==7){
  hidden_frames(w,0,1500);hidden_frames(w,1u<<3,8);hidden_frames(w,0,90);hidden_frames(w,1,8);hidden_frames(w,0,180);
  void *actual=NULL;size_t n=w->core->savedataClone(w->core,&actual);
  ok=actual&&n==FLASH&&!memcmp(actual,w->flash,FLASH);free(actual);
 }
 if(!ok){printf("RESUME PROOF prewarm field failed world=%u CB=%08x/%08x\n",id,w->core->busRead32(w->core,UB_CB1),w->core->busRead32(w->core,UB_CB2));return false;}
 w->device.tardis_walk_enabled=1;
 if(id!=5){
  w->device.tardis_walk_phase=1;
  for(unsigned k=0;k<8&&!w->device.tardis_inside;k++){hidden_frames(w,1,1);hidden_frames(w,0,100);}
  if(!w->device.tardis_inside){printf("RESUME PROOF prewarm boarding failed world=%u\n",id);return false;}
 }
 w->warmed=true;
 /* clone_flash must use live native Flash after the prewarm, not a newly
  * written game file. Exact startup Flash was verified above. */
 w->entered=true;
 printf("RESUME PROOF PREWARM world=%s boarded=%u native saved Flash exact\n",profiles[id].name,(unsigned)w->device.tardis_inside);
 return true;
}
static bool joint_trip(struct Session*s,unsigned dest){
 struct World*a=s->world+s->active,*b=s->world+dest;
 size_t an=0,bn=0;uint8_t *old_a=complete_flash(a,&an),*old_b=complete_flash(b,&bn),*sa=NULL,*sb=NULL,*new_a=NULL,*new_b=NULL;bool ok=false;
 struct JointTransaction x={0};uint8_t hash[32];
 char src[128],tar[128],as[128],bs[128],out_a[128],out_b[128],ap[128],bp[128],state[128],gen[32],pa[16],pb[16];
 if(!old_a||!old_b||an<FLASH||bn<FLASH||!s->checkpoint||!a->device.tardis_inside||!b->device.tardis_inside)goto done;
 XgbaProviderSha256(old_a,an,hash);if(memcmp(hash,s->checkpoint_sha,32))goto done;
 cleanup_pending(s);
 childpath(s,"source.flash",src);childpath(s,"target.flash",tar);childpath(s,"source.snapshot",as);childpath(s,"target.snapshot",bs);childpath(s,"joint-source.flash",out_a);childpath(s,"projected.flash",out_b);childpath(s,"joint-source.plan",ap);childpath(s,"candidate.plan",bp);childpath(s,"state.json",state);
 sa=pair_native_snapshot(a,old_a);sb=pair_native_snapshot(b,old_b);
 uint32_t pca=a->core->busRead32(a->core,0x03005010u),pcb=b->core->busRead32(b->core,0x03005010u);
 snprintf(pa,sizeof pa,"%08x",pca);snprintf(pb,sizeof pb,"%08x",pcb);snprintf(gen,sizeof gen,"%"PRIu64,s->generation);
 if(!sa||!sb||!private_bytes(src,old_a,FLASH)||!private_bytes(tar,old_b,FLASH)||!private_bytes(as,sa,PAIR_SNAPSHOT_SIZE)||!private_bytes(bs,sb,PAIR_SNAPSHOT_SIZE))goto done;
 pid_t pid=fork();if(pid<0)goto done;
 if(!pid){execlp("python3","python3",s->bridge,"--joint-stage",profiles[s->active].name,profiles[dest].name,gen,s->joint_receipts,s->bag_donor[3],s->bag_donor[6],state,src,tar,as,bs,pa,pb,out_a,out_b,ap,bp,(char*)NULL);_exit(127);}
 int status;pid_t got;do{got=waitpid(pid,&status,0);}while(got<0&&errno==EINTR);
 if(got!=pid||!WIFEXITED(status)||WEXITSTATUS(status))goto done;
 new_a=input(out_a,FLASH);new_b=input(out_b,FLASH);
 if(!joint_plan(x.peer,a,s->active,old_a,new_a,sa,ap,pca,true,s->trainer_joint,s->held_joint)||!joint_plan(x.peer+1,b,dest,old_b,new_b,sb,bp,pcb,false,s->trainer_joint,s->held_joint)){puts("RESIDENT JOINT REFUSED native plan mismatch");goto done;}
 enum R43Commit result=joint_native_commit(s->work,&x);
 if(result==R43_ROLLBACK_FAILED)fail("joint resident rollback could not be verified; fatal stop");
 if(result==R43_PUBLISHED_UNSYNCED)fail("joint ledger published but directory durability uncertain; fatal stop");
 if(result!=R43_COMMITTED){puts(result==R43_PRECHECK_FAILED?"RESIDENT JOINT REFUSED stale transaction; no mutation":"RESIDENT JOINT REFUSED transaction; both peers restored");goto done;}
 printf("RESIDENT JOINT COMMIT %s -> %s; complete peer Flash, EWRAM and RTC verified; source live writes=%zu target live writes=%zu; boot/reset/input injection=0\n",profiles[s->active].name,profiles[dest].name,x.peer[0].plan.n,x.peer[1].plan.n);
 ok=true;
done:
 free(old_a);free(old_b);free(sa);free(sb);free(new_a);free(new_b);free(x.peer[0].after);free(x.peer[1].after);cleanup_pending(s);
 return ok;
}
static bool shared_trip(struct Session *s,unsigned dest){
 if(s->pair_joint)return joint_trip(s,dest);
 size_t from_len=0,to_len=0;uint8_t *from=complete_flash(s->world+s->active,&from_len),*to=complete_flash(s->world+dest,&to_len),sha[32];
 bool ok=false;uint8_t *source_snapshot=NULL,*target_snapshot=NULL;char src[128],tar[128],out[128],state[128],candidate[128],gen[32],ss[128],ts[128],bp[128];
 childpath(s,"source.flash",src);childpath(s,"target.flash",tar);childpath(s,"projected.flash",out);
 childpath(s,"state.json",state);childpath(s,"candidate.json",candidate);
 snprintf(gen,sizeof(gen),"%"PRIu64,s->generation);
 if(!from||!to||!s->checkpoint)goto done;
 XgbaProviderSha256(from,from_len,sha);if(memcmp(sha,s->checkpoint_sha,32))goto done;
 if(s->pair_proof){struct LivePlan source_plan={0};
  if(!(s->od_mixed&&s->active==5?mixed_od_exact_plan(s->world+5,from,from,&source_plan):s->ub_mixed&&s->active==4?mixed_ub_exact_plan(s->world+4,from,from,&source_plan):s->ee_mixed&&s->active==2?mixed_ee_exact_plan(s->world+2,from,from,&source_plan):s->hns_mixed&&s->active==7?mixed_hns_exact_plan(s->world+7,from,from,&source_plan):pair_party_plan(s->world+s->active,s->active,from,from,&source_plan))||source_plan.n){
   puts("RESIDENT PAIR REFUSED active source party differs from saved native aliases");goto done;
  }
 }
 cleanup_pending(s);
 if(!private_bytes(src,from,FLASH)||!private_bytes(tar,to,FLASH))goto done;
 if(s->pair_bag){
  childpath(s,"source.snapshot",ss);childpath(s,"target.snapshot",ts);childpath(s,"candidate.plan",bp);
  struct World *srcw=s->world+s->active,*dstw=s->world+dest;
  if(!srcw->device.tardis_inside||!dstw->device.tardis_inside)goto done;
  source_snapshot=pair_native_snapshot(srcw,from);target_snapshot=pair_native_snapshot(dstw,to);
  if(!source_snapshot||!target_snapshot||!private_bytes(ss,source_snapshot,PAIR_SNAPSHOT_SIZE)||!private_bytes(ts,target_snapshot,PAIR_SNAPSHOT_SIZE))goto done;
  printf("PAIR BAG SNAPSHOT source %u,%u map=%u,%u target %u,%u map=%u,%u\n",rd16(source_snapshot+PAIR_SNAPSHOT_HEAD+rd32(source_snapshot+68)-0x02000000u),rd16(source_snapshot+PAIR_SNAPSHOT_HEAD+rd32(source_snapshot+68)-0x02000000u+2),source_snapshot[PAIR_SNAPSHOT_HEAD+rd32(source_snapshot+68)-0x02000000u+4],source_snapshot[PAIR_SNAPSHOT_HEAD+rd32(source_snapshot+68)-0x02000000u+5],rd16(target_snapshot+PAIR_SNAPSHOT_HEAD+rd32(target_snapshot+68)-0x02000000u),rd16(target_snapshot+PAIR_SNAPSHOT_HEAD+rd32(target_snapshot+68)-0x02000000u+2),target_snapshot[PAIR_SNAPSHOT_HEAD+rd32(target_snapshot+68)-0x02000000u+4],target_snapshot[PAIR_SNAPSHOT_HEAD+rd32(target_snapshot+68)-0x02000000u+5]);
 }
 pid_t pid=fork();if(pid<0)goto done;
 if(!pid){
  if(s->pair_bag)execlp("python3","python3",s->bridge,"--pair-bag-stage",profiles[s->active].name,profiles[dest].name,gen,state,src,tar,s->bag_donor[s->active],s->bag_donor[dest],ss,ts,out,candidate,bp,(char*)NULL);
  else if(s->world[s->active].gated||s->world[dest].gated)
   execlp("python3","python3",s->bridge,state,profiles[s->active].name,profiles[dest].name,gen,src,tar,out,candidate,"--ub-story-gate",(char*)NULL);
  else execlp("python3","python3",s->bridge,state,profiles[s->active].name,profiles[dest].name,gen,src,tar,out,candidate,(char*)NULL);
  _exit(127);
 }
 int status;pid_t got;do{got=waitpid(pid,&status,0);}while(got<0&&errno==EINTR);
 if(got!=pid||!WIFEXITED(status)||WEXITSTATUS(status))goto done;
 if(s->seamless){
  /* Keep native contexts resident: no mount/reset/boot or controller
   * injection. Only exact allow-listed live RAM/Flash projection. */
  struct World *resident=s->world+dest;
  uint8_t *projected=input(out,FLASH);void *live=NULL;size_t n=resident->core->savedataClone(resident->core,&live);
  uint8_t actual_rtc[16];int rtc=rtc_snapshot(resident,actual_rtc);
  bool metadata=live&&n==FLASH&&rtc==(int)(to_len-FLASH)&&(!rtc||rtc==16&&!memcmp(actual_rtc,to+FLASH,16));
  bool exact=metadata&&!memcmp(live,projected,FLASH);struct LivePlan plan={0};
  bool approved=exact;
  if((!exact||s->pair_proof)&&metadata){
   /* Exactly one destination adapter is selected; no partially rejected plan
    * can fall through into a second adapter. */
   switch(dest){
    case 7:approved=s->hns_mixed?mixed_hns_exact_plan(resident,live,projected,&plan):hns_party_plan(resident,live,projected,&plan);break;
    case 2:approved=s->ee_mixed?mixed_ee_exact_plan(resident,live,projected,&plan):ee_party_plan(resident,live,projected,&plan);break;
    case 4:approved=s->ub_mixed?mixed_ub_exact_plan(resident,live,projected,&plan):ub_party_plan(resident,live,projected,&plan);break;
    case 1:approved=s->mixed_proof?pair_party_plan(resident,1,live,projected,&plan):fr_party_bag_plan(resident,live,projected,&plan);break;
    case 5:approved=s->od_mixed?mixed_od_exact_plan(resident,live,projected,&plan):od_party_plan(resident,live,projected,&plan);break;
    case 3:case 6:approved=s->johto_three&&dest==3?three_ghost_party_plan(resident,live,projected,&plan):s->pair_bag?pair_snapshot_current(s->world+s->active,from,source_snapshot)&&paired_bag_plan(resident,dest,live,projected,target_snapshot,bp,&plan):pair_party_plan(resident,dest,live,projected,&plan);break;
   }
  }
  if(!approved){free(projected);free(live);puts("RESIDENT REFUSED changed shared native bytes; live RAM/cache reconciliation not approved");goto done;}
  /* The same tested transaction now backs the actual resident CLI, including
   * even a zero-byte projection. The durable ledger is published only after
   * native Flash, live-write values and RTC have all been verified. */
  enum R43Commit result=r43_native_commit(s->work,"candidate.json","state.json",resident,live,projected,&plan);
  if(result==R43_ROLLBACK_FAILED)fail("resident rollback could not be verified; fatal stop");
  if(result==R43_PUBLISHED_UNSYNCED)fail("resident ledger published but directory durability uncertain; fatal stop");
  if(result!=R43_COMMITTED){free(projected);free(live);puts(result==R43_PRECHECK_FAILED?"RESIDENT REFUSED stale transaction; no mutation":"RESIDENT REFUSED transaction; verified native rollback");goto done;}
  printf("RESIDENT COMMIT %s existing native context; %s; live RAM byte writes=%zu; boot/reset/input injection=0\n",profiles[dest].name,exact?"exact projected Flash and RTC":s->pair_bag?"verified paired party and bag aliases and Flash":s->pair_proof?"verified paired party aliases and Flash":"verified native party, mirror, count, flag/Bag and Flash",plan.n);
  free(projected);free(live);ok=true;goto done;
 }
 /* Both projected Flash and proposed canonical owner are prepared before any
  * mutation of a mounted core. Original ROM/Flash files are never writes. */
 struct stat st;if(stat(out,&st)||st.st_size!=FLASH||stat(candidate,&st)||st.st_size<1)goto done;
 struct World *old=s->world+dest;struct World next={0};
 next.rom=old->rom;next.gated=old->gated;memcpy(next.digest,old->digest,32);next.flash=input(out,FLASH);next.flash_size=FLASH;
 if(to_len==FLASH+16){uint8_t *p=realloc(next.flash,to_len);need(p!=NULL,"preserve native RTC trailer");next.flash=p;memcpy(next.flash+FLASH,to+FLASH,16);next.flash_size=to_len;}
 mount(&next,dest);
 uint8_t verified_rtc[16];int verified=rtc_snapshot(&next,verified_rtc);
 if(verified!=(int)(to_len-FLASH)||(verified&&memcmp(verified_rtc,to+FLASH,16))){
  ((struct GBA*)next.core->board)->xgbaDevice=NULL;mCoreConfigDeinit(&next.core->config);next.core->deinit(next.core);free(next.flash);free(next.lcd);goto done;
 }
 if(verified)puts("SHARED RTC preserved exact native 16-byte trailer");
 /* Commit local canonical state only after the prepared native core mounts. */
 if(rename(candidate,state)){
  ((struct GBA*)next.core->board)->xgbaDevice=NULL;mCoreConfigDeinit(&next.core->config);next.core->deinit(next.core);free(next.flash);free(next.lcd);goto done;
 }
 ((struct GBA*)old->core->board)->xgbaDevice=NULL;mCoreConfigDeinit(&old->core->config);old->core->deinit(old->core);
 free(old->flash);free(old->lcd);*old=next;((struct GBA*)old->core->board)->xgbaDevice=&old->device;
 ok=true;
done:
 free(from);free(to);free(source_snapshot);free(target_snapshot);cleanup_pending(s);s->checkpoint=false;return ok;
}
static void checkpoint(struct Session *s){
 size_t n=0;uint8_t *raw=complete_flash(s->world+s->active,&n);
 if(!raw||s->sealed){free(raw);puts("ERROR no unsealed native Flash checkpoint");return;}
 XgbaProviderSha256(raw,n,s->checkpoint_sha);free(raw);s->checkpoint=true;
 puts("CHECKPOINT saved Flash only; unsaved gameplay is not part of shared travel");
}
extern bool XgbaSoftwareHideOam(struct GBAVideoRenderer*, int);
static int native_tardis_oam(struct World *w,unsigned world){
 size_t desc=0;
 if(world==7)desc=0x50416c;
 else if(world==2){
  char pin[65];hex(w->digest,pin);
  desc=!strcmp(pin,"5dff3c78f16bb2784029fb7f623592f343f24b38197bc0b8998b77b4ef1143c3")?0x48fac0:0x48fbf8;
 }
 else if(world==4){uint32_t p=rd32(w->rom+0x8110e0+234*4);if(p<0x08000000u||p>=0x0a000000u)return -1;desc=p-0x08000000u;}
 else if(world==5)desc=0x1fda83c;
 else if(world==3||world==6){
  uint32_t table=world==3?rd32(w->rom+0x5f2f4):0x08eb1000u;
  unsigned slot=world==3?152:239;
  if(table<0x08000000u||table>0x0a000000u-slot*4-4)return -1;
  uint32_t p=rd32(w->rom+table-0x08000000u+slot*4);
  if(p<0x08000000u||p>0x0a000000u-36)return -1;desc=p-0x08000000u;
 }
 else if(world==1){uint32_t t=rd32(w->rom+0x5f2f4);if(t<0x08000000u||t>0x08ffffffu-152*4-4)return -1;uint32_t p=rd32(w->rom+t-0x08000000u+152*4);if(p<0x08000000u||p>0x08ffffffu-36)return -1;desc=p-0x08000000u;}
 else return -1;
 if(rd16(w->rom+desc+6)!=2048||rd16(w->rom+desc+8)!=64||rd16(w->rom+desc+10)!=64)return -1;
 uint32_t table=rd32(w->rom+desc+28);if(table<0x08000000u||table>=0x0a000000u)return -1;
 uint32_t art=rd32(w->rom+table-0x08000000u);if(art<0x08000000u||art>0x0a000000u-2048)return -1;
 struct mCore *c=w->core;if(!(c->busRead16(c,0x04000000u)&0x40))return -1;
 int found=-1;
 for(int i=0;i<128;i++){
  uint32_t off=0x07000000u+8*i;unsigned a=c->busRead16(c,off),b=c->busRead16(c,off+2),t=c->busRead16(c,off+4);
  if((a&0x2300)||a>>14||b>>14!=3)continue; /* active, regular, 4bpp square64 */
  unsigned tile=t&1023;if(tile>1024-64)continue;
  const uint8_t *want=w->rom+art-0x08000000u;unsigned j;
  for(j=0;j<2048;j++)if(c->busRead8(c,0x06010000u+tile*32+j)!=want[j])break;
  if(j==2048){if(found>=0)return -1;found=i;}
 }
 return found;
}
/* Optional headless PCM sink: exact user-approved local cue. The sink
 * receives only actual transition frames, not a separately rendered soundtrack.
 * A frontend can consume the same 22050Hz mono PCM stream; this CLI is silent. */
static void warp_audio_frame(struct Session *s,unsigned elapsed){
 if(!s->warp_audio||!s->warp_pcm)return;
 size_t start=(uint64_t)elapsed*220500000u/597275u;
 size_t end=(uint64_t)(elapsed+1)*220500000u/597275u;
 if(start>228012u)start=228012u;if(end>228012u)end=228012u;
 need(start==s->warp_samples,"warp audio timeline discontinuity");
 need(fwrite(s->warp_audio+44+2*start,2,end-start,s->warp_pcm)==end-start,"warp PCM sink write");
 s->warp_samples=end;
}
static bool pc_departure_freeze(struct Session*s);
static bool warp_frame(struct Session *s){
 unsigned elapsed=WARP_TOTAL-s->warp_frames;
 warp_audio_frame(s,elapsed);
 if(elapsed==WARP_SWITCH){
  if(s->pc_owned&&s->pc_portal)need(pc_departure_freeze(s),"authenticated source departure freeze failed; recover owner");
  printf("TRANSFER %s %s generation=%"PRIu64" released_input=1\n",profiles[s->pending_source].name,profiles[s->pending_dest].name,s->pending_generation);
  activate(s,s->pending_dest);puts("RESIDENT WARP destination existing context activated at black midpoint; boot/reset/input injection=0");
 }
 struct World *w=s->world+s->active;struct GBA *g=w->core->board;
 bool hide=elapsed<WARP_SWITCH?((elapsed>=WARP_OUT-20)||(elapsed/20)%2==1):((elapsed<WARP_IN)||((elapsed-WARP_IN)/20)%2==1);
 if(elapsed>=WARP_TOTAL-20)hide=false;
 int idx=native_tardis_oam(w,s->active);
 if(idx<0||!XgbaSoftwareHideOam(g->video.renderer,hide?idx:-1)){
  /* Never hide another sprite; native art mismatch disables effect safely. */
  XgbaSoftwareHideOam(g->video.renderer,-1);hide=false;
 }
 hidden_frames(w,0,1);
 XgbaSoftwareHideOam(g->video.renderer,-1);
 if(elapsed%20==0||elapsed==WARP_SWITCH||elapsed==WARP_IN)printf("RESIDENT WARP frame=%u world=%s OAM=%d hidden=%u\n",elapsed,profiles[s->active].name,idx,(unsigned)hide);
 if(elapsed%123==0&&elapsed<615)printf("RESIDENT WARP AUDIO_CUE pulse=%u frame=%u sample=%u\n",elapsed/123+1,elapsed,(unsigned)((uint64_t)elapsed*220500000u/597275u));
 s->warp_frames--;
 if(!s->warp_frames){s->pending_dest=0;
  if(s->warp_pcm){need(s->warp_samples==228012u&&!fflush(s->warp_pcm),"warp PCM timeline length");puts("RESIDENT WARP PCM exact cue emitted, 228012 native-clock samples");}
  if(s->inside_warp){w->device.tardis_walk_phase=2;s->exiting=true;s->exit_frames=0;puts("RESIDENT WARP reveal complete; native exit unlocked");}
  else puts("RESIDENT WARP complete; input unlocked");
 }
 return true;
}
/* Shared PC request observer runs at the same released-input frame boundary
 * as native TARDIS requests; it never opens a new core or writes RAM/Flash.
 * Profile 1/2 retain the reviewed selectors; 3 is direct native origin-only. */
/* The production profile pin remains the original exact selector. A scoped
 * native acceptance translation unit may define the independently reviewed
 * common-runtime pin, without broadening the production allowlist. */
#ifndef XGBA_RR_PORTAL_PROFILE_SHA
#define XGBA_RR_PORTAL_PROFILE_SHA "05f36bcaa317cd32ec8eba5294f45ae000400a717ab690466999a9a858c06a1a"
#endif
#ifndef XGBA_GG_PORTAL_PROFILE_SHA
#define XGBA_GG_PORTAL_PROFILE_SHA "0ebb42a3e0b24bfe70a8d3ecbbdcd12c96f7db98c26d77b9c0ba33ac2577b2be"
#endif
static const struct PcProfile {unsigned route;const char *rom,*field,*panel;uint8_t coords[6];} pc_profiles[]={
 {6,XGBA_RR_PORTAL_PROFILE_SHA,"8abc47bef9823e378a19c4e76bfce871a193480731a394e17c5a5fb9cf70ad71","612ec22064dc52eb0c34534766f05f39b1414bf37bff8965161fcedd7dd3e8d5",{11,0,2,0,5,4}},
 {3,XGBA_GG_PORTAL_PROFILE_SHA,"3a8c90eb72cfeb46a9086ce78f229c35e0e6836605942ca6e47b355d460c7b76","0f1eebb11d3815d54c111426295824aeb8d171cd2575bf1b40c443b783446195",{15,0,11,0,5,4}},
 {3,"e5e3f303356d606374a723f75e67e4d112ed01f21ea99f9fd7f81ad6b56a1daf","9f0a2cb33cd89eb9f0626fc059af4e31e7125bfd305e85cd66719f5ae1170458","7393e64a4a69d7f62ace139bda3d5cfeb76c48e7062cee5f210e9ff506844cb7",{15,0,11,0,5,4}}
};
static void rgb(mColor value,unsigned char c[3]);
static bool pc_blocked(const struct Session*s){
 return s->pc.event.state==XGBA_PC_PORTAL_READY||s->pc.event.state==XGBA_PC_READY||s->pc.event.state==XGBA_PC_REFUSED||s->pc.event.state==XGBA_PC_SAVE_READY||s->pc.event.state==XGBA_PC_RECOVERY_READY;
}
static unsigned pc_profile(const struct Session*s){
 char digest[65];hex(s->world[s->active].digest,digest);
 for(unsigned i=0;i<sizeof pc_profiles/sizeof*pc_profiles;i++)
  if(pc_profiles[i].route==s->active&&!strcmp(digest,pc_profiles[i].rom))return i+1;
 return 0;
}
static bool pc_field(struct World*w,const struct PcProfile*p){
 static const uint8_t cb[]={0x35,0x65,0x05,0x08,0xb5,0x65,0x05,0x08};
 struct mCore*c=w->core;
 for(unsigned i=0;i<8;i++)if(c->busRead8(c,0x030030f0+i)!=cb[i])return false;
 uint32_t sb=c->busRead32(c,0x03005008);
 if(sb<0x02000000||sb>0x0203fffa)return false;
 for(unsigned i=0;i<6;i++)if(c->busRead8(c,sb+i)!=p->coords[i])return false;
 return true;
}
static bool pc_lcd(struct World*w,unsigned width,unsigned height,const char*expected){
 uint8_t pixels[W*H*3],hash[32];char h[65];size_t n=0;
 for(unsigned y=0;y<height;y++)for(unsigned x=0;x<width;x++){rgb(w->lcd[y*W+x],pixels+n);n+=3;}
 XgbaProviderSha256(pixels,n,hash);hex(hash,h);return !strcmp(h,expected);
}
/* Track complete native Flash, not isolated sector writes. Only the exact
 * idle field with a closed selector can acknowledge a normal game Save.
 * The canonical owner still validates all native party/PC aliases. */
/* Portal witnesses are distinct from the fixed PC-facing LCD witness.
 * Match previously reviewed Pallet route coordinates, native callback
 * pair, valid native Flash bank, zero PC token and actual boarding/OAM.
 * Closed title/menu or guessed coordinates alone are never sufficient. */
static bool pc_portal_field_selected(struct World*w,unsigned profile,bool boarded,unsigned selected){
 if(!w||!w->core||(profile!=1&&profile!=2))return false;
 unsigned route=profile==1?6:3,x=profile==1?20:25;char hash[65];hex(w->digest,hash);
 if(strcmp(hash,pc_profiles[profile-1].rom))return false;
 struct mCore*c=w->core;uint32_t sb=c->busRead32(c,0x03005008);
 if(sb<0x02000000u||sb>0x02040000u-0x3d68u||(sb&3)||
    c->busRead32(c,UB_CB1)!=UB_FIELD_CB1||c->busRead32(c,UB_CB2)!=UB_FIELD_CB2||
    c->busRead16(c,sb)!=x||
    c->busRead16(c,sb+2)!=(boarded?13:14)||c->busRead8(c,sb+4)!=3||c->busRead8(c,sb+5)!=0||
    (!!w->device.tardis_inside)!=boarded||native_tardis_oam(w,route)<0)return false;
 /* The original verified guest boarding script uses VAR_8000/8001
  * (the selector scratch words) for the Pallet x/y and selected route.
  * Accept only those exact native values while boarded; never a PC token. */
 uint32_t scratch=c->busRead32(c,0x020370b8);
 if(scratch&&(!boarded||(scratch!=(14u<<16|x)&&
     (!(selected==3||selected==6)||selected==route||scratch!=(14u<<16|selected)))))return false;
 size_t fn=0;const uint8_t*fl=c->getMemoryBlock(c,15,&fn);unsigned slots[14];uint32_t gen;
 if(!fl||fn!=FLASH||!xpg_bank(fl,profile==1?xpg_rr:xpg_gg,slots,&gen))return false;
 const uint8_t*saved=fl+slots[1];unsigned sx=xpg16(saved);
 return (sx==x||(profile==1&&boarded&&sx==x+1))&&xpg16(saved+2)==14&&saved[4]==3&&!saved[5];
}
static bool pc_portal_field(struct World*w,unsigned profile,bool boarded){return pc_portal_field_selected(w,profile,boarded,0);}
static bool pc_copy_snapshot(struct World*w,uint8_t*out,size_t n){
 if(!w||!w->core||!out||n!=XGBA_PC_SNAPSHOT_BYTES)return false;
 struct mCore*c=w->core;size_t en=0,in=0,fn=0;
 const uint8_t*ew=c->getMemoryBlock(c,2,&en),*iw=c->getMemoryBlock(c,3,&in),*fl=c->getMemoryBlock(c,15,&fn);
 if(!ew||!iw||!fl||en!=XGBA_PC_EW||in!=XGBA_PC_IW||fn!=FLASH)return false;
 memcpy(out,ew,en);out+=en;memcpy(out,iw,in);out+=in;memcpy(out,fl,fn);out+=fn;
 for(unsigned i=0;i<W*H;i++)rgb(w->lcd[i],out+3*i);
 return true;
}
/* Active cold Continue is independent of the dormant peer's strict Pallet
 * boarding admission. This is a read-only witness, not a warp or travel gate. */
static bool pc_portal_cold_active(struct World*w,unsigned profile){
 if(!w||!w->core||(profile!=1&&profile!=2)||w->device.tardis_inside||!w->flash||w->flash_size!=FLASH)return false;
 char hash[65];hex(w->digest,hash);if(strcmp(hash,pc_profiles[profile-1].rom))return false;
 uint8_t*raw=malloc(XGBA_PC_SNAPSHOT_BYTES);if(!raw)return false;
 bool ok=pc_copy_snapshot(w,raw,XGBA_PC_SNAPSHOT_BYTES)&&
         xgba_pc_joint_guard_cold_field(profile,raw,XGBA_PC_SNAPSHOT_BYTES)&&
         !memcmp(raw+XGBA_PC_FLASH_AT,w->flash,FLASH);
 free(raw);return ok;
}
/* The cold target has no prior departure stamp. Once a real published
 * route is activated, a complete snapshot of the old source is frozen at
 * the black midpoint. A subsequent return must match that exact dormant
 * snapshot and the immediately previous route/generation, even if its
 * scratch happens to look like cold boarding coordinates. */
static bool pc_departure_hash(struct World*w,uint8_t*flash_sha,uint8_t*frozen_sha,uint32_t*scratch){
 uint8_t*raw=malloc(XGBA_PC_SNAPSHOT_BYTES);if(!raw)return false;
 bool ok=pc_copy_snapshot(w,raw,XGBA_PC_SNAPSHOT_BYTES);
 if(ok){XgbaProviderSha256(raw+XGBA_PC_FLASH_AT,FLASH,flash_sha);
  XgbaProviderSha256(raw,XGBA_PC_SNAPSHOT_BYTES,frozen_sha);*scratch=xpg32(raw+0x370b8);}
 free(raw);return ok;
}
static bool pc_departure_freeze(struct Session*s){
 unsigned world=s->pending_source,peer=s->pending_dest;uint8_t flash[32],raw[32];uint32_t scratch;
 if(!xj_pair_routes(world,peer)||s->active!=world||s->generation!=s->pending_generation||
    !pc_portal_field_selected(s->world+world,world==6?1:2,true,peer)||
    !pc_departure_hash(s->world+world,flash,raw,&scratch))return false;
 bool ok=xj_departure_freeze(&s->departure,world,peer,s->generation,scratch,flash,raw);
 if(ok)printf("SHARED PC OWNER prior native departure frozen route=%u peer=%u host_generation=%"PRIu64"\n",world,peer,s->generation);
 return ok;
}
static bool pc_departure_admit(struct Session*s,unsigned target,unsigned*selected){
 *selected=0;
 if(s->departure.state==XJ_DEPARTURE_EMPTY)return true;
 uint8_t flash[32],raw[32];uint32_t scratch;
 if(!pc_departure_hash(s->world+target,flash,raw,&scratch)||
    !xj_departure_matches(&s->departure,target,s->active,s->generation,scratch,flash,raw))return false;
 *selected=s->active;return true;
}
static bool pc_portal_event_ready(struct Session*s,const struct XgbaTardisRequest*r){
 if(!s||!r||!s->pc_owned||!s->pc_portal||!s->pc_saved||s->pc_cold||s->sealed||s->pc.staged||
    s->pc.event.state==XGBA_PC_ARMED||pc_blocked(s)||r->target==s->active||
    (r->target!=3&&r->target!=6)||(s->active!=3&&s->active!=6)||
    !(ready(s)&(1u<<r->target))||r->generation!=s->generation||
    memcmp(r->source_sha256,s->world[s->active].digest,32))return false;
 unsigned src=s->active==6?1:2,dst=r->target==6?1:2;
 unsigned previous=0;
 if(!pc_departure_admit(s,r->target,&previous)||
    !pc_portal_field_selected(s->world+s->active,src,true,r->target)||
    !pc_portal_field_selected(s->world+r->target,dst,true,previous))return false;
 size_t n=0;const uint8_t*fl=s->world[s->active].core->getMemoryBlock(s->world[s->active].core,15,&n);uint8_t sha[32];
 if(!fl||n!=FLASH)return false;
 XgbaProviderSha256(fl,n,sha);if(memcmp(sha,s->pc_saved_sha,32))return false;
 s->pc.portal_previous=previous;
 s->pc.event=(struct XgbaPcEvent){XGBA_PC_PORTAL_READY,s->active,src,s->generation,(uint16_t)r->target,0};
 XgbaTardisDisarm(&s->world[s->active].device);return true;
}
static bool pc_flash_generation(unsigned profile,const uint8_t*flash,uint32_t *generation){
 unsigned slots[14];
 return (profile==1||profile==2)&&flash&&xpg_bank(flash,profile==1?xpg_rr:xpg_gg,slots,generation);
}
/* Normal Save observation in the explicitly paired portal owner lane.
 * No page write is authorized by this witness. Unlike the PC selector,
 * the user may save in any native field. Demand the exact stable new
 * native bank, live saved location, all native mirrors, and no boarded
 * portal/selector token. The old PC-only gate remains fixed to its LCD.
 * The no-op joint guard independently checks party, PC and bag aliases. */
static bool pc_portal_save_snapshot(struct Session*s,struct World*w,unsigned profile,uint8_t*raw,size_t n){
 if(!s->pc_owned||!s->pc_portal||s->pc_cold||!s->pc_saved||
    (profile!=1&&profile!=2)||w->device.tardis_inside||
    !pc_copy_snapshot(w,raw,n))return false;
 if(!xgba_pc_joint_guard_portal_save(profile,raw,n))return false;
 unsigned sections[14],sb;uint32_t gen;
 const uint8_t*flash=raw+XGBA_PC_FLASH_AT;
 if(!xpg_bank(flash,profile==1?xpg_rr:xpg_gg,sections,&gen)||
    gen<=s->pc_saved_native_generation||
    !xj_span(xpg32(raw+XGBA_PC_EW+0x5008),0x3d68,&sb))return false;
 const uint8_t*saved=flash+sections[1];
 if(xpg16(saved)>=0x8000u||xpg16(saved+2)>=0x8000u||saved[4]==0xff||saved[5]==0xff||
    memcmp(raw+sb,saved,6))return false;
 /* No unexplained Flash change between the settled observation and copy. */
 uint8_t sha[32];XgbaProviderSha256(flash,FLASH,sha);
 return !memcmp(sha,s->pc_save_seen_sha,32)&&memcmp(sha,s->pc_saved_sha,32);
}
static void pc_observe_save(struct Session*s,struct World*w,unsigned profile){
 size_t n=0;const uint8_t*flash=w->core->getMemoryBlock(w->core,15,&n);uint8_t sha[32];uint32_t gen;
 if(!s->pc_owned||!s->pc_saved||!flash||n!=FLASH)return;
 XgbaProviderSha256(flash,n,sha);
 if(!memcmp(sha,s->pc_saved_sha,32)){s->pc_save_settle=0;return;}
 if(memcmp(sha,s->pc_save_seen_sha,32)){memcpy(s->pc_save_seen_sha,sha,32);s->pc_save_settle=1;return;}
 if(++s->pc_save_settle<4)return;
 bool newer=pc_flash_generation(profile,flash,&gen)&&gen>s->pc_saved_native_generation;
 if(s->pc_portal){
  /* A multi-sector Save may pause between writes. In portal mode wait
   * for a complete bank and live mirrors, with a bounded 120 settled
   * field frames (reset on every changed Flash or open callback/token).
   * Never approve a partial bank or silently ignore a stuck valid bank. */
  bool valid=false;
  if(newer){
   uint8_t*raw=malloc(XGBA_PC_SNAPSHOT_BYTES);
   valid=raw&&pc_portal_save_snapshot(s,w,profile,raw,XGBA_PC_SNAPSHOT_BYTES);
   free(raw);
  }
  if(!valid&&s->pc_save_settle<120)return;
  s->pc.event.state=valid?XGBA_PC_SAVE_READY:XGBA_PC_REFUSED;
 }else s->pc.event.state=newer?XGBA_PC_SAVE_READY:XGBA_PC_REFUSED;
 s->pc_save_settle=0;
}
static void pc_observe(struct Session*s){
 struct PcLatch*l=&s->pc;unsigned profile=pc_profile(s);
 if(!profile){memset(l,0,sizeof(*l));l->event.route=s->active;l->event.generation=s->generation;return;}
 if(pc_blocked(s))return;
 struct World*w=s->world+s->active;const struct PcProfile*p=pc_profiles+profile-1;
 if(l->event.state!=XGBA_PC_ARMED){
  l->event=(struct XgbaPcEvent){XGBA_PC_IDLE,s->active,profile,s->generation,0,0};
  l->age=l->zero=0;
 }else if(l->event.route!=s->active||l->event.generation!=s->generation||l->event.profile!=profile||++l->age>3600){
  l->event.state=XGBA_PC_REFUSED;return;
 }
 bool field=pc_field(w,p);
 uint16_t token=w->core->busRead16(w->core,0x020370b8),magic=w->core->busRead16(w->core,0x020370ba);
 if(l->event.state==XGBA_PC_IDLE){
  if(!token&&!magic&&field&&pc_lcd(w,96,86,p->panel)){l->event.state=XGBA_PC_ARMED;s->pc_save_settle=0;}
  else if(s->pc_owned&&(!token&&!magic||(s->pc_portal&&xj_portal_idle_scratch(profile,(uint32_t)token|((uint32_t)magic<<16))))&&
          ((field&&pc_lcd(w,W,H,p->field))||
           (s->pc_portal&&!s->pc_cold&&!w->device.tardis_inside&&
            w->core->busRead32(w->core,UB_CB1)==UB_FIELD_CB1&&w->core->busRead32(w->core,UB_CB2)==UB_FIELD_CB2)))
   pc_observe_save(s,w,profile);
  else s->pc_save_settle=0;
  return;
 }
 if(!field){l->zero=0;s->pc_save_settle=0;return;}
 if(!pc_lcd(w,W,H,p->field)){l->zero=0;return;}
 /* Native decimal choices briefly close the field with partial token.
  * Final magic is written only after Yes; cancel needs stable zero. */
 if(!magic){
  if(token){l->zero=0;return;}
  if(++l->zero>=4)l->event.state=XGBA_PC_CANCELLED;
  return;
 }
 l->event.token=token;l->event.magic=magic;
 l->event.state=magic==0xc105&&((token>=0xb001&&token<=0xb3e8)||token==0xbe01||token==0xbe02)?XGBA_PC_READY:XGBA_PC_REFUSED;
}
/* Immutable copies for the trusted canonical owner; no writable guest pointer.
 * A valid event binds all native state to the paused active world+generation.
 * The API deliberately cannot apply or clear it in this revision. */
static bool pc_snapshot(struct Session*s,const struct XgbaPcEvent*expected,uint8_t*out,size_t n){
 if(!s||!expected||!out||n!=XGBA_PC_SNAPSHOT_BYTES||s->sealed)return false;
 const struct XgbaPcEvent *e=&s->pc.event;
 if((e->state!=XGBA_PC_READY&&e->state!=XGBA_PC_SAVE_READY)||expected->state!=e->state||expected->route!=e->route||
    expected->profile!=e->profile||expected->generation!=e->generation||
    expected->token!=e->token||expected->magic!=e->magic||
    e->route!=s->active||e->generation!=s->generation||e->profile!=pc_profile(s))return false;
 struct World*w=s->world+s->active;const struct PcProfile*p=pc_profiles+e->profile-1;struct mCore*c=w->core;
 if(e->state==XGBA_PC_SAVE_READY&&s->pc_portal)
  return !e->token&&!e->magic&&pc_portal_save_snapshot(s,w,e->profile,out,n);
 if(!pc_field(w,p)||!pc_lcd(w,W,H,p->field)||c->busRead16(c,0x020370b8)!=e->token||c->busRead16(c,0x020370ba)!=e->magic)return false;
 size_t en=0,in=0,fn=0;const uint8_t *ew=c->getMemoryBlock(c,2,&en),*iw=c->getMemoryBlock(c,3,&in),*fl=c->getMemoryBlock(c,15,&fn);
 if(!ew||!iw||!fl||en!=0x40000||in!=0x8000||fn!=FLASH)return false;
 memcpy(out,ew,en);out+=en;memcpy(out,iw,in);out+=in;memcpy(out,fl,fn);out+=fn;
 for(unsigned i=0;i<W*H;i++)rgb(w->lcd[i],out+3*i);
 return true;
}
static void advance(struct Session *s,unsigned keys,unsigned frames){
 if(pc_blocked(s))return;
 if(s->warp_frames&&s->object_warp&&s->pending_dest){
  for(unsigned i=0;i<frames&&s->warp_frames;i++)warp_frame(s);return;
 }
 if(s->warp_frames){
  unsigned spent=frames<s->warp_frames?frames:s->warp_frames;
  s->warp_frames-=spent;
  /* Deliberately consume the entire input packet. No held user key
   * crosses the runtime transition, even when the overlay expires. */
  if(!s->warp_frames)puts("SEAMLESS REVEAL native field control ready; transition input discarded");
  return;
 }
 struct World *w=s->world+s->active;
 if(s->exiting){
  for(unsigned i=0;i<frames&&w->device.tardis_inside;i++){hidden_frames(w,0,1);need(++s->exit_frames<180,"native walk-out timed out");}
  if(!w->device.tardis_inside){s->exiting=false;puts("RESIDENT WARP native walk-out complete; input unlocked");}
  return;
 }
 for(unsigned i=0;i<frames;i++){
  w->core->setKeys(w->core,keys);w->core->runFrame(w->core);w->core->setKeys(w->core,0);
  pc_observe(s);
  struct XgbaTardisRequest request={0};
  bool route_request=XgbaTardisTake(&w->device,&request);
  if(pc_blocked(s)){
   if(route_request){s->pc.event.state=XGBA_PC_REFUSED;s->sealed=true;}
   puts("RESIDENT PC HANDOFF paused; canonical owner transaction required; no native writes");return;
  }
  if(route_request&&s->pc.event.state==XGBA_PC_ARMED){s->pc.event.state=XGBA_PC_REFUSED;s->sealed=true;puts("RESIDENT PC HANDOFF conflicting travel refused");return;}
  if(!route_request)continue;
  if(s->pc_owned){
   struct XgbaTardisRequest duplicate={0};
   if(XgbaTardisTake(&w->device,&duplicate)||!pc_portal_event_ready(s,&request)){
    s->sealed=true;puts("SHARED PC OWNER portal request refused; no native writes");
   }else puts("SHARED PC OWNER portal request frozen; paired canonical stage required");
   return;
  }
  need(request.target>0&&request.target<=N&&(ready(s)&(1u<<request.target))&&
       request.generation==s->generation&&!memcmp(request.source_sha256,w->digest,32),"native route request did not match active session");
  struct XgbaTardisRequest duplicate={0};
  need(!XgbaTardisTake(&w->device,&duplicate),"unexpected duplicate request");
  XgbaTardisDisarm(&w->device);
  if(s->inside_warp)need(w->device.tardis_inside&&s->world[request.target].device.tardis_inside,"native boarding acknowledgement missing");
  if(s->object_warp&&(native_tardis_oam(w,s->active)<0||native_tardis_oam(s->world+request.target,request.target)<0)){
   s->sealed=true;if(s->inside_warp){w->device.tardis_walk_phase=2;s->exiting=true;s->exit_frames=0;}puts("RESIDENT WARP REFUSED exact native TARDIS OAM not found; source unchanged");return;
  }
  if(s->visual_route){
   struct World *peer=s->world+request.target;
   void *a=NULL,*b=NULL;size_t an=w->core->savedataClone(w->core,&a),bn=peer->core->savedataClone(peer->core,&b);
   bool exact=a&&b&&an==FLASH&&bn==FLASH&&!memcmp(a,w->flash,FLASH)&&!memcmp(b,peer->flash,FLASH);
   free(a);free(b);
   need(exact,"visual route local native Flash changed; no shared ownership permitted");
   puts("VISUAL COMMIT local native Flash exact, no shared writes");
  }
  if(s->bridge&&!shared_trip(s,request.target)){s->sealed=true;if(s->inside_warp){w->device.tardis_walk_phase=2;s->exiting=true;s->exit_frames=0;}puts("SHARED REFUSED; current native world unchanged, routes sealed until restart");return;}
  if(s->object_warp){
   if(s->inside_warp)w->device.tardis_walk_phase=1;
   s->warp_samples=0;
   s->pending_source=s->active;s->pending_dest=request.target;s->pending_generation=request.generation;s->warp_frames=WARP_TOTAL;
   puts("RESIDENT WARP begin exact native object flicker; user input locked; audio cue 90e6ae958c4499fe00c1b647f292885109c0510fac73125902ed242192aeeba9 22050Hz mono 228012 samples; headless silent");return;
  }
  printf("TRANSFER %s %s generation=%"PRIu64" released_input=1\n",profiles[s->active].name,profiles[request.target].name,request.generation);
  activate(s,request.target);
  if(s->seamless)s->warp_frames=24;
  if(s->bridge)puts(s->seamless?"SHARED COMMIT seamless native destination ready; canonical owner advanced":"SHARED COMMIT cold native destination mounted; canonical owner advanced");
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
/* This is the runtime-visible LCD boundary, not a recorded-video edit.
 * While native input is locked, fade in the already verified destination
 * from a dark indigo tint. Hidden native boot LCD is never returned. */
static void display_rgb(const struct Session *s,unsigned i,unsigned char color[3]){
 rgb(s->world[s->active].lcd[i],color);
 if(s->warp_frames&&s->object_warp&&s->pending_dest){
  unsigned e=WARP_TOTAL-s->warp_frames;
  unsigned a=e<WARP_OUT?256:e<=WARP_SWITCH?(WARP_SWITCH-e)*256/(WARP_SWITCH-WARP_OUT):e<WARP_IN?(e-WARP_SWITCH)*256/(WARP_IN-WARP_SWITCH):256;
  for(unsigned j=0;j<3;j++)color[j]=(color[j]*a)/256;
 }else if(s->warp_frames){
  unsigned a=24-s->warp_frames;
  color[0]=(color[0]*a+16*(24-a))/24;
  color[1]=(color[1]*a+13*(24-a))/24;
  color[2]=(color[2]*a+36*(24-a))/24;
 }
}
static bool shot(const struct Session *s,const char *path){
 FILE *f=fopen(path,"wbx");if(!f)return false;
 fprintf(f,"P6\n%d %d\n255\n",W,H);
 for(unsigned i=0;i<W*H;i++){unsigned char color[3];display_rgb(s,i,color);if(fwrite(color,1,3,f)!=3)break;}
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
 puts("Commands: status | pc-status | step KEY FRAMES | shot PATH | digest CAMPAIGN | help | quit");
 puts("Keys: A B Select Start Right Left Up Down R L or - (no key); frames: 1 to 10000.");
}
static void commands(struct Session *s){
 char line[L];int result;
 while((result=line_from(stdin,line))!=0){
  if(result<0){if(ferror(stdin))fail("command input failed");puts("ERROR invalid command line");continue;}
  char *rest=NULL,*cmd=strtok_r(line," \t",&rest);if(!cmd||cmd[0]=='#')continue;
  if(s->bridge&&(!strcmp(cmd,"flash")||!strcmp(cmd,"fullflash"))){
   while(rest&&(*rest==' '||*rest=='\t'))rest++;
   size_t n=FLASH;uint8_t *raw=!strcmp(cmd,"fullflash")?complete_flash(s->world+s->active,&n):clone_flash(s->world+s->active);
   puts(rest&&*rest&&raw&&private_bytes(rest,raw,n)?"FLASH CAPTURED private active world":"ERROR cannot capture private Flash");free(raw);continue;
  }
  if(!strcmp(cmd,"lcdhex")){
   static const char digits[]="0123456789abcdef";
   char line[W*H*6+1];size_t n=0;
   for(unsigned i=0;i<W*H;i++){unsigned char c[3];display_rgb(s,i,c);for(unsigned j=0;j<3;j++){line[n++]=digits[c[j]>>4];line[n++]=digits[c[j]&15];}}
   line[n]=0;puts(line);continue;
  }
  if(!strcmp(cmd,"shot")){
   while(rest&&(*rest==' '||*rest=='\t'))rest++;
   puts(rest&&*rest&&shot(s,rest)?"CAPTURED":"ERROR cannot create screenshot (target must not exist)");
   continue;
  }
  char *arg=strtok_r(NULL," \t",&rest),*val=strtok_r(NULL," \t",&rest),*extra=strtok_r(NULL," \t",&rest);
  if(!arg&&!strcmp(cmd,"quit"))break;
  if(!arg&&!strcmp(cmd,"checkpoint")&&s->bridge){if(pc_blocked(s))puts("PC HANDOFF: save checkpoint unavailable while pending");else checkpoint(s);continue;}
  if(!arg&&!strcmp(cmd,"pc-status")){struct XgbaPcEvent*e=&s->pc.event;printf("PC HANDOFF state=%u route=%u profile=%u generation=%"PRIu64" token=%04x magic=%04x\n",e->state,e->route,e->profile,e->generation,e->token,e->magic);continue;}
  if(!arg&&!strcmp(cmd,"help")){help();if(s->bridge)puts("Shared witness: checkpoint | flash PRIVATE_OUTPUT_PATH (active world only)");continue;}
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
/* Reviewable paired bootstrap, not a generic load-anything path. The
 * source starts at the actual native progressed checkpoint; the original
 * normal Ghost snapshot is used only to seed canonical provenance. */
/* Exact owner-private actual natural native portal saves. Both startup
 * contexts prewarm before active display; destination boards in native field.
 * The joint ledger starts from Ghost's single party + boxed origin and ten
 * native balls, not an item-only or synthetic initial acquisition. */
static bool joint_prewarm(struct Session*s){
 struct World*g=s->world+3,*r=s->world+6;
 g->core->rtc.override=r->core->rtc.override=RTC_FIXED;g->core->rtc.value=r->core->rtc.value=1797991200000LL;
 hidden_frames(r,0,900);hidden_frames(r,8,15);hidden_frames(r,0,60);
 hidden_frames(r,1,8);hidden_frames(r,0,140);hidden_frames(r,1,12);hidden_frames(r,0,75);
 hidden_frames(r,1,10);hidden_frames(r,0,155);hidden_frames(r,1,10);hidden_frames(r,0,395);
 hidden_frames(g,0,300);hidden_frames(g,8,1);hidden_frames(g,0,30);hidden_frames(g,1,1);hidden_frames(g,0,24);hidden_frames(g,0,180);
 for(unsigned j=0;j<8;j++){hidden_frames(g,1,1);hidden_frames(g,0,24);}hidden_frames(g,0,600);
 for(unsigned j=0;j<12;j++){hidden_frames(g,1,1);hidden_frames(g,0,24);}hidden_frames(g,0,600);
 for(unsigned j=0;j<6;j++){hidden_frames(g,2,1);hidden_frames(g,0,24);}hidden_frames(g,0,100);
 for(unsigned i=3;i<=6;i+=3){struct World*w=s->world+i;struct mCore*c=w->core;
  uint32_t sb=c->busRead32(c,0x03005008u);if(sb<0x02000000u||sb>0x0203f000u||c->busRead16(c,sb)!=(i==3?25:20)||c->busRead16(c,sb+2)!=14||c->busRead8(c,sb+4)!=3||c->busRead8(c,sb+5)!=0||c->busRead32(c,UB_CB1)!=UB_FIELD_CB1||c->busRead32(c,UB_CB2)!=UB_FIELD_CB2){printf("JOINT native prewarm field %u pos %u,%u CB %08x/%08x\n",i,c->busRead16(c,sb),c->busRead16(c,sb+2),c->busRead32(c,UB_CB1),c->busRead32(c,UB_CB2));return false;}
  void*current=NULL;size_t n=c->savedataClone(c,&current);bool exact=current&&n==FLASH&&!memcmp(current,w->flash,FLASH);free(current);if(!exact)return false;
  w->device.tardis_walk_enabled=1;
 }
 s->object_warp=s->inside_warp=true;
 r->device.tardis_walk_phase=1;hidden_frames(r,64,8);hidden_frames(r,0,30);for(unsigned i=0;i<6&&!r->device.tardis_inside;i++){hidden_frames(r,1,1);hidden_frames(r,0,120);}
 if(!r->device.tardis_inside||native_tardis_oam(r,6)<0||native_tardis_oam(g,3)<0)return false;
 char src[128],tar[128],state[128];childpath(s,"source.flash",src);childpath(s,"target.flash",tar);childpath(s,"state.json",state);
 if(!private_bytes(src,g->flash,FLASH)||!private_bytes(tar,r->flash,FLASH))return false;
 pid_t pid=fork();if(pid<0)return false;
 if(!pid){execlp("python3","python3",s->bridge,"--joint-initialize",s->joint_receipts,s->bag_donor[3],s->bag_donor[6],src,tar,state,(char*)NULL);_exit(127);}
 int status;pid_t got;do{got=waitpid(pid,&status,0);}while(got<0&&errno==EINTR);cleanup_pending(s);
 if(got!=pid||!WIFEXITED(status)||WEXITSTATUS(status))return false;
 r->warmed=true;puts(s->trainer_joint?"RESIDENT TRAINER JOINT PREWARM same-player ordinary Ghost starter, empty RR destination dormant":"RESIDENT JOINT PREWARM reviewed native Pallet portals; boxed Ghost source, RR destination dormant");return true;
}
/* Route-only showcase has local, untouched native Flash for all worlds.
 * All native contexts are mounted once before the first visible frame.
 * No shared ownership or progression transfer is attempted. */
static bool visual_prewarm(struct Session*s){
 s->inside_warp=s->object_warp=true;
 s->world[7].device.tardis_walk_enabled=1;
 for(unsigned id=1;id<=5;id++){
  struct World*w=s->world+id;struct mCore*c=w->core;
  if(id!=4){c->rtc.override=RTC_FIXED;c->rtc.value=1797991200000LL;}
  bool native=false;
  if(id==3){
   const uint8_t*sb1=native_section(w->flash,1,0x08012025u);
   if(!sb1)return false;
   hidden_frames(w,0,300);hidden_frames(w,8,1);hidden_frames(w,0,90);
   for(unsigned j=0;j<25;j++){
    if(ub_field_ready(w,sb1)){native=true;break;}
    hidden_frames(w,1,1);hidden_frames(w,0,120);
   }
   if(!native){printf("VISUAL GG field callbacks=%08x/%08x player=%u,%u\n",c->busRead32(c,UB_CB1),c->busRead32(c,UB_CB2),c->busRead16(c,UB_LIVE_PLAYER+16),c->busRead16(c,UB_LIVE_PLAYER+18));}
  }else native=id==1?seamless_firered(w):id==2?seamless_ee(w):id==4?seamless_unbound(w):seamless_odyssey(w);
  if(!native){printf("VISUAL PREWARM native field refused world=%u\n",id);return false;}
  void*actual=NULL;size_t n=c->savedataClone(c,&actual);
  bool exact=actual&&n==FLASH&&!memcmp(actual,w->flash,FLASH);free(actual);
  if(!exact){printf("VISUAL PREWARM native Flash changed world=%u\n",id);return false;}
  w->device.tardis_walk_enabled=1;w->device.tardis_walk_phase=1;
  if(id==1){hidden_frames(w,2,1);hidden_frames(w,0,180);hidden_frames(w,64,1);hidden_frames(w,0,30);}
  else if(id!=4){hidden_frames(w,64,8);hidden_frames(w,0,30);}
  for(unsigned j=0;j<6&&!w->device.tardis_inside;j++){hidden_frames(w,1,1);hidden_frames(w,0,120);}
  if(!w->device.tardis_inside||native_tardis_oam(w,id)<0){printf("VISUAL PREWARM native boarding refused world=%u\n",id);return false;}
  w->warmed=true;printf("VISUAL PREWARM world=%s ordinary native context boarded, local Flash untouched\n",profiles[id].name);
 }
 return true;
}
static bool three_ghost_prewarm(struct Session*s){
 struct World*w=s->world+3;struct mCore*c=w->core;c->rtc.override=RTC_FIXED;c->rtc.value=1797991200000LL;
 hidden_frames(w,0,300);hidden_frames(w,8,1);hidden_frames(w,0,30);
 hidden_frames(w,1,1);hidden_frames(w,0,24);hidden_frames(w,0,180);
 for(unsigned j=0;j<8;j++){hidden_frames(w,1,1);hidden_frames(w,0,24);}hidden_frames(w,0,600);
 for(unsigned j=0;j<12;j++){hidden_frames(w,1,1);hidden_frames(w,0,24);}hidden_frames(w,0,600);
 for(unsigned j=0;j<6;j++){hidden_frames(w,2,1);hidden_frames(w,0,24);}hidden_frames(w,0,100);
 uint32_t sb=c->busRead32(c,0x03005008u);
 if(sb<0x02000000u||sb>0x0203f000u||c->busRead16(c,sb)!=25||c->busRead16(c,sb+2)!=14||c->busRead8(c,sb+4)!=3||c->busRead8(c,sb+5)!=0||c->busRead32(c,UB_CB1)!=UB_FIELD_CB1||c->busRead32(c,UB_CB2)!=UB_FIELD_CB2){printf("OPENING GG warm refused pos %u,%u CB=%08x/%08x\n",c->busRead16(c,sb),c->busRead16(c,sb+2),c->busRead32(c,UB_CB1),c->busRead32(c,UB_CB2));return false;}
 void*actual=NULL;size_t n=c->savedataClone(c,&actual);bool exact=actual&&n==FLASH&&!memcmp(actual,w->flash,FLASH);free(actual);if(!exact)return false;
 w->device.tardis_walk_enabled=1;w->device.tardis_walk_phase=1;hidden_frames(w,64,8);hidden_frames(w,0,30);
 for(unsigned j=0;j<6&&!w->device.tardis_inside;j++){hidden_frames(w,1,1);hidden_frames(w,0,120);}
 if(!w->device.tardis_inside||native_tardis_oam(w,3)<0)return false;
 w->warmed=true;puts("OPENING GG prewarmed empty native Pallet; no local starter acquired");return true;
}
static bool pair_prewarm(struct Session*s,const char*boot,const char*fr_boot,const char*hns_boot,const char*ee_boot,const char*ub_boot,const char*od_boot){
 char h[65],state[128],dst[128];uint8_t sha[32];
 uint8_t*original=input(boot,FLASH);XgbaProviderSha256(original,FLASH,sha);hex(sha,h);free(original);
 if(strcmp(h,PAIR_GG_BOOT))return false;
 childpath(s,"state.json",state);childpath(s,"target.flash",dst);
 if(!private_bytes(dst,s->world[6].flash,FLASH))return false;
 pid_t pid=fork();if(pid<0)return false;
 if(!pid){
  if(s->pair_bag){
   char active[128];childpath(s,"source.flash",active);if(!private_bytes(active,s->world[3].flash,FLASH))_exit(126);
   execlp("python3","python3",s->bridge,"--pair-bag-initialize",boot,dst,active,s->bag_donor[3],s->bag_donor[6],"1",state,(char*)NULL);
  }else if(s->mixed_proof){
   char active[128],projected[128];childpath(s,"source.flash",active);childpath(s,"projected.flash",projected);
   if(!private_bytes(active,s->world[3].flash,FLASH)||!private_bytes(projected,s->world[1].flash,FLASH))_exit(126);
   if(s->hns_mixed){
    char hns[128];childpath(s,"hns.flash",hns);if(!private_bytes(hns,s->world[7].flash,FLASH))_exit(126);
    if(s->ee_mixed){
     char ee[128];childpath(s,"ee.flash",ee);if(!private_bytes(ee,s->world[2].flash,FLASH))_exit(126);
     if(s->ub_mixed){char ub[128];childpath(s,"ub.flash",ub);if(!private_bytes(ub,s->world[4].flash,FLASH))_exit(126);
      if(s->od_mixed){char od[128];childpath(s,"od.flash",od);if(!private_bytes(od,s->world[5].flash,FLASH))_exit(126);
       execlp("python3","python3",s->bridge,"--mixed-od-initialize",boot,dst,fr_boot,hns_boot,ee_boot,ub_boot,od_boot,active,projected,hns,ee,ub,od,"1",state,(char*)NULL);
      }else execlp("python3","python3",s->bridge,"--mixed-ub-initialize",boot,dst,fr_boot,hns_boot,ee_boot,ub_boot,active,projected,hns,ee,ub,"1",state,(char*)NULL);
     }else execlp("python3","python3",s->bridge,"--mixed-ee-initialize",boot,dst,fr_boot,hns_boot,ee_boot,active,projected,hns,ee,"1",state,(char*)NULL);
    }else execlp("python3","python3",s->bridge,"--mixed-hns-initialize",boot,dst,fr_boot,hns_boot,active,projected,hns,"1",state,(char*)NULL);
   }else execlp("python3","python3",s->bridge,"--mixed-initialize",boot,dst,fr_boot,active,projected,"1",state,(char*)NULL);
  }else execlp("python3","python3",s->bridge,"--pair-initialize",boot,dst,"ghost-grey","1",state,(char*)NULL);
  _exit(127);
 }
 int st;pid_t got;do{got=waitpid(pid,&st,0);}while(got<0&&errno==EINTR);
 if(s->hns_mixed){char hns[128];childpath(s,"hns.flash",hns);unlink(hns);}
 if(s->ee_mixed){char ee[128];childpath(s,"ee.flash",ee);unlink(ee);}
 if(s->ub_mixed){char ub[128];childpath(s,"ub.flash",ub);unlink(ub);}
 if(s->od_mixed){char od[128];childpath(s,"od.flash",od);unlink(od);}
 if(got!=pid||!WIFEXITED(st)||WEXITSTATUS(st))return false;
 cleanup_pending(s);
 if(s->od_mixed){
  struct World*w=s->world+5;
  struct LivePlan p={0};
  if(!seamless_odyssey(w)){puts("MIXED OD native normal seed refused");return false;}
  if(!mixed_od_exact_plan(w,w->flash,w->flash,&p)||p.n){printf("MIXED OD native aliases refused plan=%zu\n",p.n);return false;}
  w->device.tardis_walk_enabled=1;w->device.tardis_walk_phase=1;
  hidden_frames(w,64,8);hidden_frames(w,0,30);
  for(unsigned i=0;i<6&&!w->device.tardis_inside;i++){hidden_frames(w,1,1);hidden_frames(w,0,120);}
  if(!w->device.tardis_inside||native_tardis_oam(w,5)<0){printf("MIXED OD boarding %u OAM %d\n",w->device.tardis_inside,native_tardis_oam(w,5));return false;}
  w->warmed=true;puts("RESIDENT MIXED OD PREWARM native Talrega boarded; Gold, original Plusle and Minun, compatible Cyndaquil");
 }
 if(s->ub_mixed){
  struct World*w=s->world+4; /* Native UB checks the RTC; do not rewind it before the natural save. */
  struct LivePlan p={0};
  if(!seamless_unbound(w)){puts("MIXED UB native normal seed refused");return false;}
  if(!mixed_ub_exact_plan(w,w->flash,w->flash,&p)||p.n){printf("MIXED UB native aliases refused plan=%zu\n",p.n);return false;}
  w->device.tardis_walk_enabled=1;w->device.tardis_walk_phase=1;
  hidden_frames(w,1,1);hidden_frames(w,0,180);
  if(!w->device.tardis_inside||native_tardis_oam(w,4)<0){printf("MIXED UB boarding %u OAM %d\n",w->device.tardis_inside,native_tardis_oam(w,4));return false;}
  w->warmed=true;puts("RESIDENT MIXED UB PREWARM native Shadow Base boarded; unescaped gate, Gold, compatible Cyndaquil");
 }
 struct World*g=s->world+3,*r=s->world+6;struct mCore*c=r->core;
 g->core->rtc.override=r->core->rtc.override=RTC_FIXED;
 g->core->rtc.value=r->core->rtc.value=1797991200000LL;
 hidden_frames(r,0,900);hidden_frames(r,8,15);hidden_frames(r,0,60);
 hidden_frames(r,1,8);hidden_frames(r,0,140);hidden_frames(r,1,12);hidden_frames(r,0,75);
 hidden_frames(r,1,10);hidden_frames(r,0,155);hidden_frames(r,1,10);hidden_frames(r,0,395);
 uint32_t sb=c->busRead32(c,0x03005008u);
 if(sb<0x02000000u||sb>0x0203f000u||c->busRead16(c,sb)!=21||c->busRead16(c,sb+2)!=14)return false;
 hidden_frames(r,32,80);hidden_frames(r,0,30);hidden_frames(r,64,24);hidden_frames(r,0,160);
 hidden_frames(r,128,24);hidden_frames(r,0,160);hidden_frames(r,16,64);hidden_frames(r,0,120);
 sb=c->busRead32(c,0x03005008u);
 if(sb<0x02000000u||sb>0x0203f000u||c->busRead32(c,0x02036dfc)!=0x082dd4c0u||c->busRead16(c,sb)!=20||c->busRead16(c,sb+2)!=14)return false;
 struct LivePlan p={0};void*current=NULL;size_t n=c->savedataClone(c,&current);
 bool verified=current&&n==FLASH&&!memcmp(current,r->flash,FLASH)&&pair_party_plan(r,6,r->flash,r->flash,&p)&&!p.n;
 free(current);if(!verified)return false;
 s->object_warp=s->inside_warp=true;
 g->device.tardis_walk_enabled=r->device.tardis_walk_enabled=1;
 r->device.tardis_walk_phase=1;
 hidden_frames(r,64,8);hidden_frames(r,0,20);hidden_frames(r,1,8);hidden_frames(r,0,100);
 if(!r->device.tardis_inside||native_tardis_oam(r,6)<0)return false;
 r->warmed=true;puts("RESIDENT PAIR PREWARM exact native RR boarded, canonical origin ledger seeded");
 if(s->mixed_proof){
  struct World*f=s->world+1;struct mCore*c=f->core;c->rtc.override=RTC_FIXED;c->rtc.value=1797991200000LL;
  const uint8_t*sb1=native_section(f->flash,1,0x08012025u);
  if(!sb1||rd16(sb1)!=20||rd16(sb1+2)!=14)return false;
  hidden_frames(f,0,1000);if(c->busRead32(c,UB_CB2)!=0x080ec9d5u){printf("MIXED FR title callback %08x\n",c->busRead32(c,UB_CB2));return false;}
  hidden_frames(f,8,1);hidden_frames(f,0,90);
  if(c->busRead32(c,UB_CB2)!=0x08078b9du){printf("MIXED FR menu callback %08x\n",c->busRead32(c,UB_CB2));return false;}
  hidden_frames(f,1,1);hidden_frames(f,0,180);
  if(c->busRead32(c,UB_CB2)!=0x08078b9du){printf("MIXED FR menu callback %08x\n",c->busRead32(c,UB_CB2));return false;}
  hidden_frames(f,1,1);hidden_frames(f,0,360);
  if(c->busRead32(c,UB_CB2)!=0x0800c2d5u){printf("MIXED FR Continue callback %08x\n",c->busRead32(c,UB_CB2));return false;}
  hidden_frames(f,1,1);hidden_frames(f,0,400);
  unsigned stable=0;
  for(unsigned i=0;i<360;i++){hidden_frames(f,0,1);if(ub_field_ready(f,sb1)){if(++stable==12)break;}else stable=0;}
  if(stable!=12){printf("MIXED FR field callbacks %08x %08x pos %u,%u\n",c->busRead32(c,UB_CB1),c->busRead32(c,UB_CB2),c->busRead16(c,UB_LIVE_PLAYER+16),c->busRead16(c,UB_LIVE_PLAYER+18));return false;}
  struct LivePlan p={0};void*actual=NULL;size_t n=c->savedataClone(c,&actual);
  bool verified=actual&&n==FLASH&&!memcmp(actual,f->flash,FLASH)&&pair_party_plan(f,1,f->flash,f->flash,&p)&&!p.n;free(actual);
  if(!verified){printf("MIXED FR stale aliases/Flash n=%zu\n",n);return false;}
  f->device.tardis_walk_enabled=1;f->device.tardis_walk_phase=1;
  hidden_frames(f,64,8);hidden_frames(f,0,20);hidden_frames(f,1,8);hidden_frames(f,0,100);
  if(!f->device.tardis_inside){hidden_frames(f,1,8);hidden_frames(f,0,180);}
  if(!f->device.tardis_inside||native_tardis_oam(f,1)<0){printf("MIXED FR boarding %u OAM %d pos %u,%u callbacks %08x %08x\n",f->device.tardis_inside,native_tardis_oam(f,1),c->busRead16(c,UB_LIVE_PLAYER+16),c->busRead16(c,UB_LIVE_PLAYER+18),c->busRead32(c,UB_CB1),c->busRead32(c,UB_CB2));return false;}
  f->warmed=true;puts("RESIDENT MIXED PREWARM native stock FireRed boarded; only Cyndaquil compatible, Rowlet stays explicitly in canonical custody on FR trips");
 }
 if(s->hns_mixed){
  struct World*w=s->world+7;struct mCore*c=w->core;c->rtc.override=RTC_FIXED;c->rtc.value=1797991200000LL;
  hidden_frames(w,0,1500);hidden_frames(w,8,8);hidden_frames(w,0,90);hidden_frames(w,1,8);hidden_frames(w,0,180);
  void*actual=NULL;size_t n=c->savedataClone(c,&actual);struct LivePlan p={0};
  bool verified=actual&&n==FLASH&&!memcmp(actual,w->flash,FLASH)&&mixed_hns_exact_plan(w,w->flash,w->flash,&p)&&!p.n;free(actual);
  uint32_t sb=c->busRead32(c,0x030041d8u);
  if(!verified||sb<0x02000000u||sb+0x3d00u>=0x02040000u||c->busRead16(c,sb+4)!=20||c->busRead16(c,sb+6)!=12){printf("MIXED HNS native seed aliases/position %d sb=%08x pos=%u,%u\n",verified,sb,c->busRead16(c,sb+4),c->busRead16(c,sb+6));return false;}
  // Native home entry/exit refreshes the previously unmodified map templates.
  hidden_frames(w,64,12);hidden_frames(w,0,100);hidden_frames(w,128,14);hidden_frames(w,0,180);
  // The exact D introduction carries the player to the box. Stop as soon
  // as the native one-time variable is set; never advance unrelated dialogue.
  bool introduced=false;
  for(unsigned i=0;i<80;i++){
   sb=c->busRead32(c,0x030041d8u);
   if(sb<0x02000000u||sb+0x3d00u>=0x02040000u)return false;
   unsigned v=c->busRead16(c,sb+0x1abc+2*0xf7);
   if(v==1){introduced=true;break;}
   if(v!=2)return false;
   hidden_frames(w,1,1);hidden_frames(w,0,180);
  }
  hidden_frames(w,0,90);sb=c->busRead32(c,0x030041d8u);
  if(sb<0x02000000u||sb+0x3d00u>=0x02040000u)return false;
  if(!introduced||c->busRead16(c,sb+4)!=23||c->busRead16(c,sb+6)!=12||c->busRead16(c,sb+0x1abc+2*0x75)!=2||native_tardis_oam(w,7)<0){printf("MIXED HNS intro gate pos %u,%u var %u story %u\n",c->busRead16(c,sb+4),c->busRead16(c,sb+6),c->busRead16(c,sb+0x1abc+2*0xf7),c->busRead16(c,sb+0x1abc+2*0x75));return false;}
  w->device.tardis_walk_enabled=1;w->device.tardis_walk_phase=1;
  for(unsigned i=0;i<5&&!w->device.tardis_inside;i++){hidden_frames(w,1,1);hidden_frames(w,0,120);}
  if(!w->device.tardis_inside||native_tardis_oam(w,7)<0){printf("MIXED HNS boarding %u OAM %d pos %u,%u\n",w->device.tardis_inside,native_tardis_oam(w,7),c->busRead16(c,sb+4),c->busRead16(c,sb+6));return false;}
  w->warmed=true;puts("RESIDENT MIXED HNS PREWARM native New Bark boarded; Cyndaquil projected and other record explicitly held");
 }
 if(s->ee_mixed){
  struct World*w=s->world+2;struct mCore*c=w->core;c->rtc.override=RTC_FIXED;c->rtc.value=1797991200000LL;
  struct LivePlan p={0};
  if(!seamless_ee(w)||!mixed_ee_exact_plan(w,w->flash,w->flash,&p)||p.n){puts("MIXED EE native normal seed or aliases refused");return false;}
  w->device.tardis_walk_enabled=1;w->device.tardis_walk_phase=1;
  hidden_frames(w,64,8);hidden_frames(w,0,30);
  for(unsigned i=0;i<6&&!w->device.tardis_inside;i++){hidden_frames(w,1,1);hidden_frames(w,0,120);}
  if(!w->device.tardis_inside||native_tardis_oam(w,2)<0){printf("MIXED EE boarding %u OAM %d\n",w->device.tardis_inside,native_tardis_oam(w,2));return false;}
  w->warmed=true;puts("RESIDENT MIXED EE PREWARM native Littleroot boarded; reviewed avatar, native map, compatible Cyndaquil");
 }

 return true;
}
#ifndef XGBA_VISUAL_API
int main(int argc,char **argv){
 setvbuf(stdout,NULL,_IOLBF,0);
 if(argc==2&&!strcmp(argv[1],"--profiles")){
  for(unsigned i=1;i<=N;i++)printf("%s\t%s\t%s\n",profiles[i].name,profiles[i].rom?profiles[i].rom:"not-reviewed",profiles[i].flash?profiles[i].flash:"not-reviewed");
  return 0;
 }
 bool od_mixed=argc==11&&!strcmp(argv[1],"--shared-mixed-od-resident");
 bool ub_mixed=od_mixed||(argc==10&&!strcmp(argv[1],"--shared-mixed-ub-resident"));
 bool ee_mixed=ub_mixed||(argc==9&&!strcmp(argv[1],"--shared-mixed-ee-resident"));
 bool hns_mixed=ee_mixed||(argc==8&&!strcmp(argv[1],"--shared-mixed-hns-resident"));
 bool mixed=hns_mixed||(argc==7&&!strcmp(argv[1],"--shared-mixed-resident"));
 bool held_joint=argc==8&&!strcmp(argv[1],"--shared-pair-held-resident");
 bool trainer_joint=held_joint||(argc==8&&!strcmp(argv[1],"--shared-pair-trainer-resident"));
 bool pair_joint=trainer_joint||(argc==8&&!strcmp(argv[1],"--shared-pair-joint-resident"));
 bool pair_bag=argc==8&&!strcmp(argv[1],"--shared-pair-bag-resident");
 bool pair=mixed||pair_bag||pair_joint||(argc==6&&!strcmp(argv[1],"--shared-pair-resident"));
 bool resume=argc==6&&!strcmp(argv[1],"--shared-resume-proof");
 bool visual_route=argc==4&&!strcmp(argv[1],"--visual-resident");
 bool johto_three=argc==5&&!strcmp(argv[1],"--shared-johto-three-resident");
 bool johto_start=johto_three||(argc==5&&!strcmp(argv[1],"--shared-johto-opening-resident"));
 bool seamless=visual_route||pair||resume||johto_start||(argc==5&&!strcmp(argv[1],"--shared-resident"));
 bool shared=(seamless&&!visual_route)||(argc==5&&!strcmp(argv[1],"--shared-saved"));
 if(!shared&&!visual_route&&(argc!=4||strcmp(argv[1],"--local-only"))){
  fprintf(stderr,"Usage: %s --local-only manifest.tsv start-campaign\nUse --profiles for reviewed identities. Optional --shared-saved manifest.tsv heart-soul bridge.py is a local saved-checkpoint proof (H&S/EE/FR/UB/Odyssey only). --shared-pair-resident manifest.tsv ghost-grey bridge.py original-ghost-save selects the exact reviewed pair continuation. --shared-johto-opening-resident manifest.tsv heart-soul bridge.py selects the exact D opening and stock Kanto. All session changes are temporary.\n",argv[0]);return 2;
 }
 struct Session *s=calloc(1,sizeof(*s));need(s!=NULL,"out of memory");
 s->visual_route=visual_route;s->johto_three=johto_three;s->johto_start=johto_start;s->seamless=seamless;s->resume_proof=resume;s->pair_proof=pair;s->mixed_proof=mixed;s->hns_mixed=hns_mixed;s->ee_mixed=ee_mixed;s->ub_mixed=ub_mixed;s->od_mixed=od_mixed;s->pair_bag=pair_bag;s->pair_joint=pair_joint;s->trainer_joint=trainer_joint;s->held_joint=held_joint;
 if(pair_joint)s->joint_receipts=argv[5];
 if(pair_bag||pair_joint){s->bag_donor[3]=argv[6];s->bag_donor[6]=argv[7];}
 const char *audio=getenv("XGBA_WARP_AUDIO"),*pcm=getenv("XGBA_WARP_PCM_CAPTURE");
 if(audio||pcm){
  need(audio&&pcm&&seamless,"warp audio requires local resident input and capture");
  s->warp_audio=input(audio,456068);uint8_t sha[32];char h[65];
  XgbaProviderSha256(s->warp_audio,456068,sha);hex(sha,h);
  need(!strcmp(h,"90e6ae958c4499fe00c1b647f292885109c0510fac73125902ed242192aeeba9"),"wrong approved warp audio");
  s->warp_pcm=fopen(pcm,"wbx");need(s->warp_pcm!=NULL,"create warp PCM capture");
 }
 if(shared){s->bridge=argv[4];strcpy(s->work,"/tmp/xgba-shared-XXXXXX");need(mkdtemp(s->work)!=NULL,"create private transaction directory");}
 manifest(s,argv[2]);unsigned start=route(argv[3]);need(start&&(s->configured&(1u<<start)),"start campaign is not configured");
 if(visual_route)need(start==7&&s->configured==((1u<<7)|(1u<<1)|(1u<<3)|(1u<<2)|(1u<<4)|(1u<<5)),"visual resident exact six-world route required");
 else if(johto_three)need(start==7&&s->configured==((1u<<7)|(1u<<1)|(1u<<3)),"reviewed opening three itinerary");
 else if(johto_start)need(start==7&&s->configured==((1u<<7)|(1u<<1)),"Johto opening requires only the exact Johto and Kanto pair");
 else if(pair)need(start==3&&s->configured==((1u<<3)|(1u<<6)|(mixed?(1u<<1):0)|(hns_mixed?(1u<<7):0)|(ee_mixed?(1u<<2):0)|(ub_mixed?(1u<<4):0)|(od_mixed?(1u<<5):0)),"pair proof requires only exact reviewed topology");
 else if(shared)need((resume?start==5:start==7)&&!(s->configured&~((1u<<7)|(1u<<2)|(1u<<1)|(1u<<4)|(1u<<5)))&&s->configured!=(1u<<7),"shared checkpoint mode requires reviewed Johto plus Hoenn/Kanto/Borrius/Talrega");
 if(seamless&&!pair&&!visual_route&&!johto_three)need((resume?start==5:start==7)&&!(s->configured&~((1u<<7)|(1u<<4)|(1u<<2)|(1u<<1)|(1u<<5)))&&(!(s->configured&(1u<<4))||s->world[4].gated),"resident pilot requires reviewed H&S and exact native destination builds");
 if(resume){
  need(s->configured==((1u<<7)|(1u<<1)|(1u<<5)),"resume proof requires exact Johto/Kanto/Talrega routes");
  uint8_t *raw=input(argv[5],344342),sha[32];char hash[65],path[128];XgbaProviderSha256(raw,344342,sha);hex(sha,hash);
  need(!strcmp(hash,"2f106dc15fc73b8d282fb9d038bbba262b3669135bbf0bc8afadecfef3c3b43b"),"resume proof owner checkpoint mismatch");
  childpath(s,"state.json",path);need(private_bytes(path,raw,344342),"private owner checkpoint copy");free(raw);s->generation=5;
 }
 mLogSetDefaultLogger(&logger);
 for(unsigned i=1;i<=N;i++)if(s->configured&(1u<<i))mount(s->world+i,i);
 if(visual_route){need(visual_prewarm(s),"visual resident native prewarm refused");}
 else if(pair_joint){need(joint_prewarm(s),"joint native portal prewarm refused");}
 else if(pair){
  need(pair_prewarm(s,argv[5],mixed?argv[6]:NULL,hns_mixed?argv[7]:NULL,ee_mixed?argv[8]:NULL,ub_mixed?argv[9]:NULL,od_mixed?argv[10]:NULL),"pair proof native destination prewarm refused");
 }else if(seamless){
  char h[65],u[65],f[65],e[65],o[65];hex(s->world[7].digest,h);hex(s->world[4].digest,u);hex(s->world[1].digest,f);hex(s->world[2].digest,e);hex(s->world[5].digest,o);
  s->inside_warp=(!strcmp(h,HNS_WALK_ROM)||(johto_start&&(!strcmp(h,JOHTO_START_HNS_ROM)||!strcmp(h,JOHTO_START_HNS_REVISED_ROM)||!strcmp(h,THREE_HNS_POLISHED_ROM)||!strcmp(h,THREE_HNS_COMBINED_VISUAL_ROM)))||(johto_three&&(!strcmp(h,THREE_HNS_ROM)||!strcmp(h,THREE_HNS_FRAMED_ROM)||!strcmp(h,THREE_HNS_FOLLOWER_ROM)||!strcmp(h,THREE_HNS_POLISHED_ROM)||!strcmp(h,THREE_HNS_COMBINED_VISUAL_ROM))))&&(!(s->configured&(1u<<4))||!strcmp(u,UB_WALK_ROM))&&(!(s->configured&(1u<<1))||!strcmp(f,FR_WALK_ROM)||(johto_start&&!strcmp(f,JOHTO_START_FR_ROM)))&&(!(s->configured&(1u<<2))||!strcmp(e,EE_WALK_ROM)||!strcmp(e,EE_WALK_AVATAR_ROM))&&(!(s->configured&(1u<<5))||!strcmp(o,"7e7ac97dec9dd0743ee52c396b2bd2be0fdbd8af15c4370ce2a273925fff65f6"));
  if(johto_start||(s->configured&((1u<<2)|(1u<<5)))||s->configured==((1u<<7)|(1u<<4)|(1u<<1)))need(s->inside_warp,"multi-world resident pilot requires exact independent boarding builds");
  s->object_warp=s->inside_warp||((!strcmp(h,HNS_D_WARP_ROM)||!strcmp(h,HNS_D_WARP_REVISED_ROM))&&!strcmp(u,UB_WARP_ROM));
  if(s->inside_warp)s->world[7].device.tardis_walk_enabled=1;
  if(resume){need(s->inside_warp,"resume proof requires exact boarding builds");for(unsigned i=1;i<=N;i++)if(s->configured&(1u<<i))need(resume_proof_warm(s,i),"resume saved native prewarm failed; no session started");}
  else for(unsigned i=1;i<7;i++)if(s->configured&(1u<<i))need(johto_three&&i==3?three_ghost_prewarm(s):prewarm_resident(s,i),"resident destination prewarm failed; no session started");
 }
 if(visual_route)puts("LOCAL VISUAL RESIDENT: exact six-world native itinerary; each native region uses its own original local Save; no shared party, bag, or progress transfer.");
 else if(held_joint)puts("LOCAL HELD JOINT RESIDENT: exact origin-tagged Kinder Egg, same-player GG/RR transaction.");
 else if(trainer_joint)puts("LOCAL TRAINER JOINT RESIDENT: sealed same-player native GG/RR first-visit transaction.");
 else if(pair_joint)puts("LOCAL JOINT RESIDENT: exact reviewed GG/RR native party, PC and regional bag transaction.");
 else if(johto_start)puts("LOCAL JOHTO OPENING RESIDENT: native D intro and exact Kanto; normal Save plus checkpoint for shared travel.");
 else if(pair_bag)puts("LOCAL PAIR BAG RESIDENT: exact GG/RR canonical party and reviewed regional bag.");
 else if(od_mixed)puts("LOCAL MIXED SEVEN DIAGNOSTIC: GG/RR/FR/H&S/Hoenn/Unbound/Odyssey; explicit native custody and reviewed compatible records only.");
 else if(ub_mixed)puts("LOCAL MIXED UB DIAGNOSTIC: GG/RR/FR/H&S/Hoenn/Unbound; Ghost Rowlet explicit custody in FR/H&S/EE/UB.");
 else if(ee_mixed)puts("LOCAL MIXED EE DIAGNOSTIC: GG/RR/FR/H&S/Hoenn; Ghost Rowlet explicit custody in FR/H&S/EE.");
 else if(hns_mixed)puts("LOCAL MIXED HNS DIAGNOSTIC: RR/FR/Ghost/H&S; Ghost Rowlet non-playable canonical custody in FR or H&S.");
 else if(mixed)puts("LOCAL MIXED DIAGNOSTIC: RR/FR/Ghost; Ghost Rowlet non-playable canonical custody in stock FR.");
 else if(pair)puts("LOCAL PAIR RESIDENT: exact reviewed two-card checkpoint; native local PC/bag unchanged.");
 else puts(shared?"LOCAL SHARED SAVED CHECKPOINT: native Save then checkpoint before each trip; only saved state transfers. H&S/EE/FR/UB/Odyssey, reviewed records and pockets.":"LOCAL ONLY: no shared items/party; originals read-only; quitting discards session changes.");
 activate(s,start);help();commands(s);
 for(unsigned i=1;i<=N;i++)if(s->configured&(1u<<i)){
  struct World *w=s->world+i;((struct GBA*)w->core->board)->xgbaDevice=NULL;
  mCoreConfigDeinit(&w->core->config);w->core->deinit(w->core);free(w->rom);free(w->flash);free(w->resident_baseline);free(w->lcd);
 }
 if(shared){char state[128];childpath(s,"state.json",state);unlink(state);cleanup_pending(s);rmdir(s->work);}
 if(s->warp_pcm)need(!fclose(s->warp_pcm),"PCM capture close");free(s->warp_audio);free(s);puts("CLOSED local session (no save files written)");return 0;
}


#else
/* Exact six-world visual pilot only. All mutable saves stay in RAM. No
 * manifest, subprocess, shared transaction, boot shortcut or file writes. */
static atomic_flag api_busy=ATOMIC_FLAG_INIT;
static const unsigned api_worlds[]={7,1,2,3,4,5};
static struct Session *api_session;
size_t xgba_visual_input_size(unsigned index,bool save){
 return index<6?(save?FLASH:profiles[api_worlds[index]].size):0;
}
static uint8_t *visual_verified(unsigned index,bool save,const char *path,uint8_t sha[32]){
 if(index>=6||!path||!*path)return NULL;
 size_t n=xgba_visual_input_size(index,save);
 int fd=open(path,O_RDONLY|O_CLOEXEC|O_NOFOLLOW|O_NONBLOCK);if(fd<0)return NULL;
 struct stat st;if(fstat(fd,&st)||!S_ISREG(st.st_mode)||st.st_size<0||(uintmax_t)st.st_size!=n){close(fd);return NULL;}
 FILE*f=fdopen(fd,"rb");if(!f){close(fd);return NULL;}
 uint8_t*b=malloc(n);bool ok=b&&fread(b,1,n,f)==n&&fgetc(f)==EOF&&!ferror(f);
 if(fclose(f))ok=false;
 if(ok){char hash[65];XgbaProviderSha256(b,n,sha);hex(sha,hash);ok=!strcmp(hash,visual_identity(api_worlds[index],save));}
 if(!ok){free(b);return NULL;}return b;
}
bool xgba_visual_verify_input(unsigned index,bool save,const char *path){
 uint8_t digest[32];uint8_t*b=visual_verified(index,save,path,digest);bool ok=b!=NULL;free(b);return ok;
}
static void visual_dispose(struct Session*s){
 for(unsigned i=1;i<=N;i++){struct World*w=s->world+i;
  if(w->initialized){((struct GBA*)w->core->board)->xgbaDevice=NULL;mCoreConfigDeinit(&w->core->config);w->core->deinit(w->core);}
  else free(w->core);
  free(w->rom);free(w->flash);free(w->resident_baseline);free(w->lcd);
 }free(s);api_session=NULL;atomic_flag_clear(&api_busy);
}
struct XgbaVisual *xgba_visual_open(const char *const roms[6],const char *const saves[6],char *error,size_t cap){
 if(error&&cap)*error=0;if(!roms||!saves||atomic_flag_test_and_set(&api_busy))return NULL;
 struct Session*s=calloc(1,sizeof(*s));if(!s){atomic_flag_clear(&api_busy);return NULL;}
 s->visual_route=s->seamless=true;
 jmp_buf trap;visual_error=error;visual_error_cap=cap;visual_trap=&trap;
 if(setjmp(trap)){visual_trap=NULL;visual_dispose(s);return NULL;}
 for(unsigned i=0;i<6;i++){unsigned id=api_worlds[i];struct World*w=s->world+id;
  w->rom=visual_verified(i,false,roms[i],w->digest);need(w->rom!=NULL,"exact visual ROM refused");
  uint8_t save_sha[32];w->flash=visual_verified(i,true,saves[i],save_sha);need(w->flash!=NULL,"exact visual Flash refused");
  w->flash_size=FLASH;w->gated=id==4;s->configured|=1u<<id;
 }
 mLogSetDefaultLogger(&logger);
 for(unsigned i=1;i<=N;i++)if(s->configured&(1u<<i))mount(s->world+i,i);
 need(visual_prewarm(s),"native visual prewarm refused");
 activate(s,7);visual_trap=NULL;api_session=s;return (struct XgbaVisual*)s;
}
int xgba_visual_step(struct XgbaVisual*session,unsigned keys,unsigned frames,uint32_t*out,char*error,size_t cap){
 struct Session*s=(struct Session*)session;
 if(error&&cap)*error=0;if(!s||s!=api_session||!out||!frames||frames>3600||keys>0x3ff||s->sealed)return -1;
 jmp_buf trap;visual_trap=&trap;visual_error=error;visual_error_cap=cap;
 if(setjmp(trap)){visual_trap=NULL;s->sealed=true;return -1;}
 /* Never carry physical held buttons through a travel cutscene.
  * A neutral frame is required once native walk-out has finished. */
 if(s->warp_frames||s->exiting)s->api_release_latch=true;
 else if(s->api_release_latch&&!keys)s->api_release_latch=false;
 advance(s,s->api_release_latch?0:keys,frames);
 if(s->warp_frames||s->exiting)s->api_release_latch=true;
 if(s->sealed){visual_trap=NULL;if(error&&cap)snprintf(error,cap,"native visual route sealed");return -1;}
 for(unsigned i=0;i<W*H;i++){unsigned char c[3];display_rgb(s,i,c);out[i]=0xff000000u|((uint32_t)c[0]<<16)|((uint32_t)c[1]<<8)|c[2];}
 visual_trap=NULL;return (int)s->active;
}
bool xgba_visual_pc_event(struct XgbaVisual*session,struct XgbaPcEvent*out){
 struct Session*s=(struct Session*)session;if(!s||s!=api_session||!out)return false;*out=s->pc.event;return true;
}
bool xgba_visual_pc_snapshot(struct XgbaVisual*session,const struct XgbaPcEvent*expected,uint8_t*out,size_t n){
 struct Session*s=(struct Session*)session;return s&&s==api_session&&pc_snapshot(s,expected,out,n);
}
/* Native PC mutation only on the exact reviewed frozen shared-owner path.
 * No generic address writer and no release manifest permission change. */
static bool pc_write_projection(struct Session*s,const uint8_t*image,unsigned off){
 struct mCore*c=s->world[s->active].core;size_t en=0,fn=0;
 uint8_t*ew=c->getMemoryBlock(c,2,&en),*fl=c->getMemoryBlock(c,15,&fn);
 if(!ew||!fl||en!=XGBA_PC_EW||fn!=XGBA_PC_FLASH||off>XGBA_PC_EW-XGBA_PC_STORAGE)return false;
 memcpy(ew+off,image+off,XGBA_PC_STORAGE);memcpy(fl,image+XGBA_PC_FLASH_AT,XGBA_PC_FLASH);
 return true;
}
bool xgba_visual_pc_stage(struct XgbaVisual*session,const struct XgbaPcEvent*e,const uint8_t*before,const uint8_t*after,size_t n,uint64_t*id){
 struct Session*s=(struct Session*)session;unsigned off;
 if(!s||s!=api_session||!e||e->state!=XGBA_PC_READY||!id||s->sealed||s->pc.staged||s->visual_route||s->bridge||s->checkpoint||s->pc_serial==UINT64_MAX||
    !xgba_pc_page_guard(e->profile,before,after,n,&off))return false;
 uint8_t*cur=malloc(n);if(!cur)return false;
 if(!pc_snapshot(s,e,cur,n)||memcmp(cur,before,n)){free(cur);return false;}
 bool ok=pc_write_projection(s,after,off)&&pc_snapshot(s,e,cur,n)&&!memcmp(cur,after,n);
 if(!ok){
  if(!pc_write_projection(s,before,off)||!pc_snapshot(s,e,cur,n)||memcmp(cur,before,n))s->sealed=true;
  free(cur);return false;
 }
 free(cur);s->pc_owned=true;s->pc.staged=true;s->pc.stage_id=++s->pc_serial;
 XgbaProviderSha256(before,n,s->pc.before_sha);XgbaProviderSha256(after,n,s->pc.after_sha);
 *id=s->pc.stage_id;return true;
}
bool xgba_visual_pc_resolve(struct XgbaVisual*session,const struct XgbaPcEvent*e,uint64_t id,const uint8_t*before,const uint8_t*after,size_t n,bool published){
 struct Session*s=(struct Session*)session;unsigned off;uint8_t a[32],b[32];
 if(!s||s!=api_session||!e||e->state!=XGBA_PC_READY||s->sealed||!s->pc.staged||id!=s->pc.stage_id||!xgba_pc_page_guard(e->profile,before,after,n,&off))return false;
 XgbaProviderSha256(before,n,a);XgbaProviderSha256(after,n,b);
 if(memcmp(a,s->pc.before_sha,32)||memcmp(b,s->pc.after_sha,32))return false;
 uint8_t*cur=malloc(n);if(!cur)return false;
 if(!pc_snapshot(s,e,cur,n)||memcmp(cur,after,n)){s->sealed=true;free(cur);return false;}
 if(!published){
  bool ok=pc_write_projection(s,before,off)&&pc_snapshot(s,e,cur,n)&&!memcmp(cur,before,n);
  free(cur);if(!ok){s->sealed=true;return false;}
  s->pc.staged=false; /* request stays frozen, caller may explicitly recover */
  return true;
 }
 if(!pc_flash_generation(e->profile,after+XGBA_PC_FLASH_AT,&s->pc_saved_native_generation)){s->sealed=true;free(cur);return false;}
 XgbaProviderSha256(after+XGBA_PC_FLASH_AT,FLASH,s->pc_saved_sha);s->pc_saved=true;s->pc_save_settle=0;
 free(cur); /* Owner confirmed durable publication. Only the selector token
             * is cleared; native input resumes after neutral frame. */
 struct mCore*c=s->world[s->active].core;
 c->busWrite8(c,0x020370b8,0);c->busWrite8(c,0x020370b9,0);
 c->busWrite8(c,0x020370ba,0);c->busWrite8(c,0x020370bb,0);
 if(c->busRead16(c,0x020370b8)||c->busRead16(c,0x020370ba)){s->sealed=true;return false;}
 XgbaTardisDisarm(&s->world[s->active].device);
 s->api_release_latch=true;s->pc.staged=false;s->pc.event.state=XGBA_PC_IDLE;s->pc.event.token=0;s->pc.event.magic=0;
 return true;
}
bool xgba_visual_pc_save_ack(struct XgbaVisual*session,const struct XgbaPcEvent*e,const uint8_t*raw,size_t n){
 struct Session*s=(struct Session*)session;uint32_t gen;
 if(!s||s!=api_session||!e||e->state!=XGBA_PC_SAVE_READY||!raw||n!=XGBA_PC_SNAPSHOT_BYTES||s->sealed||s->pc.staged||
    !s->pc_owned||!s->pc_saved||s->visual_route||s->bridge||s->checkpoint)return false;
 uint8_t *cur=malloc(n);if(!cur)return false;
 bool ok=pc_snapshot(s,e,cur,n)&&!memcmp(cur,raw,n)&&pc_flash_generation(e->profile,raw+XGBA_PC_FLASH_AT,&gen)&&gen>s->pc_saved_native_generation;
 if(ok){XgbaProviderSha256(raw+XGBA_PC_FLASH_AT,FLASH,s->pc_saved_sha);s->pc_saved_native_generation=gen;s->pc_save_settle=0;s->pc.event.state=XGBA_PC_IDLE;s->api_release_latch=true;}
 free(cur);return ok;
}
/* Initial cold Continue uses the previously reviewed native button
 * sequence, not a savestate, guessed callback write or new game. */
static bool pc_cold_warm(struct World*w,unsigned profile){
 static const unsigned keys[]={0,8,0,1,0,1,0,1,0,1,0};
 static const unsigned frames[]={900,15,60,8,140,12,75,10,155,10,395};
 for(unsigned i=0;i<sizeof keys/sizeof *keys;i++)hidden_frames(w,keys[i],frames[i]);
 if(profile==2){hidden_frames(w,2,8);hidden_frames(w,0,100);hidden_frames(w,2,8);hidden_frames(w,0,100);hidden_frames(w,2,8);hidden_frames(w,0,720);}
 const struct PcProfile*p=pc_profiles+profile-1;size_t n=0;
 const uint8_t *fl=w->core->getMemoryBlock(w->core,15,&n);
 return pc_field(w,p)&&pc_lcd(w,W,H,p->field)&&!w->core->busRead32(w->core,0x020370b8)&&
        fl&&n==FLASH&&!memcmp(fl,w->flash,FLASH);
}
static bool pc_cold_inputs(const uint8_t*rr,size_t rn,const uint8_t*gg,size_t gn,const uint8_t*rf,size_t rfn,const uint8_t*gf,size_t gfn,unsigned active){
 if(!rr||!gg||!rf||!gf||rn!=XGBA_PC_CART_BYTES||gn!=rn||rfn!=FLASH||gfn!=FLASH||(active!=6&&active!=3))return false;
 uint8_t sha[32];char hash[65];uint32_t gen;
 XgbaProviderSha256(rr,rn,sha);hex(sha,hash);if(strcmp(hash,pc_profiles[0].rom))return false;
 XgbaProviderSha256(gg,gn,sha);hex(sha,hash);if(strcmp(hash,pc_profiles[1].rom))return false;
 return pc_flash_generation(1,rf,&gen)&&pc_flash_generation(2,gf,&gen);
}
static struct XgbaVisual *pc_open_mode(const uint8_t*rr,size_t rn,const uint8_t*gg,size_t gn,const uint8_t*rf,size_t rfn,const uint8_t*gf,size_t gfn,unsigned active,char*error,size_t cap,bool portal){
 if(error&&cap)*error=0;
 if(!pc_cold_inputs(rr,rn,gg,gn,rf,rfn,gf,gfn,active)){if(error&&cap)snprintf(error,cap,"exact paired selector inputs refused");return NULL;}
 if(atomic_flag_test_and_set(&api_busy))return NULL;
 struct Session*s=calloc(1,sizeof(*s));if(!s){atomic_flag_clear(&api_busy);return NULL;}
 s->configured=(1u<<6)|(1u<<3);s->pc_owned=true;s->pc_cold=true;s->seamless=true;s->pc_portal=portal;s->object_warp=s->inside_warp=portal;
 jmp_buf trap;visual_error=error;visual_error_cap=cap;visual_trap=&trap;
 if(setjmp(trap)){visual_trap=NULL;visual_dispose(s);return NULL;}
 mLogSetDefaultLogger(&logger);
 for(unsigned i=1;i<=2;i++){
  unsigned id=pc_profiles[i-1].route;struct World*w=s->world+id;
  w->rom=malloc(rn);w->flash=malloc(FLASH);need(w->rom&&w->flash,"paired core allocation");
  memcpy(w->rom,i==1?rr:gg,rn);memcpy(w->flash,i==1?rf:gf,FLASH);w->flash_size=FLASH;
  XgbaProviderSha256(w->rom,rn,w->digest);mount(w,id);
  if(!portal)need(pc_cold_warm(w,i),"paired native Continue did not reach exact safe field");
  else{
   w->core->rtc.override=RTC_FIXED;w->core->rtc.value=1797991200000LL;
   if(i==1){static const unsigned keys[]={0,8,0,1,0,1,0,1,0,1,0},frames[]={900,15,60,8,140,12,75,10,155,10,395};
    for(unsigned j=0;j<sizeof keys/sizeof *keys;j++)hidden_frames(w,keys[j],frames[j]);}
   else{hidden_frames(w,0,300);hidden_frames(w,8,1);hidden_frames(w,0,30);hidden_frames(w,1,1);hidden_frames(w,0,24);hidden_frames(w,0,180);
    for(unsigned j=0;j<8;j++){hidden_frames(w,1,1);hidden_frames(w,0,24);}hidden_frames(w,0,600);
    for(unsigned j=0;j<12;j++){hidden_frames(w,1,1);hidden_frames(w,0,24);}hidden_frames(w,0,600);
    for(unsigned j=0;j<6;j++){hidden_frames(w,2,1);hidden_frames(w,0,24);}hidden_frames(w,0,100);}
   need(id==active?pc_portal_cold_active(w,i):pc_portal_field(w,i,false),
        "paired portal native Continue did not reach authenticated saved field");
   w->device.tardis_walk_enabled=1;w->device.tardis_walk_phase=id!=active?1:0;
   if(id!=active){hidden_frames(w,64,8);hidden_frames(w,0,30);
    for(unsigned j=0;j<6&&!w->device.tardis_inside;j++){hidden_frames(w,1,1);hidden_frames(w,0,120);}
    need(pc_portal_field(w,i,true),"dormant native boarding refused");}
  }
  w->warmed=true;
 }
 activate(s,active);
 s->pc.event=(struct XgbaPcEvent){XGBA_PC_RECOVERY_READY,active,pc_profile(s),s->generation,0,0};
 visual_trap=NULL;api_session=s;return (struct XgbaVisual*)s;
}
struct XgbaVisual *xgba_resident_pc_open(const uint8_t*rr,size_t rn,const uint8_t*gg,size_t gn,const uint8_t*rf,size_t rfn,const uint8_t*gf,size_t gfn,unsigned active,char*error,size_t cap){
 return pc_open_mode(rr,rn,gg,gn,rf,rfn,gf,gfn,active,error,cap,false);
}
struct XgbaVisual *xgba_resident_pc_open_portal(const uint8_t*rr,size_t rn,const uint8_t*gg,size_t gn,const uint8_t*rf,size_t rfn,const uint8_t*gf,size_t gfn,unsigned active,char*error,size_t cap){
 return pc_open_mode(rr,rn,gg,gn,rf,rfn,gf,gfn,active,error,cap,true);
}
static bool pc_recover_event(struct Session*s,const struct XgbaPcEvent*e){
 return s&&e&&s->pc_cold&&s->pc_owned&&!s->pc_saved&&!s->sealed&&!s->visual_route&&!s->bridge&&!s->checkpoint&&
  e->state==XGBA_PC_RECOVERY_READY&&s->pc.event.state==e->state&&e->route==s->active&&e->profile==pc_profile(s)&&
  e->generation==s->generation&&!e->token&&!e->magic;
}
bool xgba_resident_pc_recovery_snapshot(struct XgbaVisual*session,const struct XgbaPcEvent*e,unsigned route,uint8_t*out,size_t n){
 struct Session*s=(struct Session*)session;
 if(s!=api_session||!pc_recover_event(s,e)||!out||n!=XGBA_PC_SNAPSHOT_BYTES||(route!=6&&route!=3))return false;
 unsigned profile=route==6?1:2;struct World*w=s->world+route;
 struct mCore*c=w->core;const struct PcProfile*p=pc_profiles+profile-1;
 char hash[65];hex(w->digest,hash);
 if(strcmp(hash,p->rom)||(s->pc_portal?(route==s->active?!pc_portal_cold_active(w,profile):!pc_portal_field(w,profile,true)):(!pc_field(w,p)||!pc_lcd(w,W,H,p->field)||c->busRead32(c,0x020370b8))))return false;
 size_t en=0,in=0,fn=0;const uint8_t*ew=c->getMemoryBlock(c,2,&en),*iw=c->getMemoryBlock(c,3,&in),*fl=c->getMemoryBlock(c,15,&fn);
 if(!ew||!iw||!fl||en!=XGBA_PC_EW||in!=XGBA_PC_IW||fn!=FLASH||memcmp(fl,w->flash,FLASH))return false;
 memcpy(out,ew,en);out+=en;memcpy(out,iw,in);out+=in;memcpy(out,fl,fn);out+=fn;
 for(unsigned i=0;i<W*H;i++)rgb(w->lcd[i],out+3*i);
 return true;
}
bool xgba_resident_pc_recovery_ack(struct XgbaVisual*session,const struct XgbaPcEvent*e,const uint8_t*rr,const uint8_t*gg,size_t n){
 struct Session*s=(struct Session*)session;
 if(s!=api_session||!pc_recover_event(s,e)||!rr||!gg||n!=XGBA_PC_SNAPSHOT_BYTES)return false;
 uint8_t *buf=malloc(n);if(!buf)return false;
 bool ok=xgba_resident_pc_recovery_snapshot(session,e,6,buf,n)&&!memcmp(rr,buf,n)&&
  xgba_resident_pc_recovery_snapshot(session,e,3,buf,n)&&!memcmp(gg,buf,n);
 const uint8_t*f=(s->active==6?rr:gg)+XGBA_PC_FLASH_AT;
 if(ok)ok=pc_flash_generation(e->profile,f,&s->pc_saved_native_generation);
 if(ok){XgbaProviderSha256(f,FLASH,s->pc_saved_sha);s->pc_saved=true;s->pc_cold=false;s->pc_save_settle=0;s->pc.event.state=XGBA_PC_IDLE;s->api_release_latch=true;
  if(s->pc_portal&&(!ready(s)||!XgbaTardisArm(&s->world[s->active].device,s->world[s->active].digest,ready(s),s->generation))){s->sealed=true;ok=false;}
 }
 free(buf);return ok;
}
static bool pc_portal_match(struct Session*s,const struct XgbaPcEvent*e){
 if(!s||!e||s->sealed||!s->pc_portal||!s->pc_owned||s->pc_cold||
    e->state!=XGBA_PC_PORTAL_READY||s->pc.event.state!=e->state||e->route!=s->active||
    e->profile!=pc_profile(s)||e->generation!=s->generation||e->token!=s->pc.event.token||e->magic||
    (e->token!=3&&e->token!=6)||e->token==e->route)return false;
 return pc_portal_field_selected(s->world+e->route,e->profile,true,e->token)&&pc_portal_field_selected(s->world+e->token,e->token==6?1:2,true,s->pc.portal_previous);
}
bool xgba_resident_pc_portal_snapshot(struct XgbaVisual*session,const struct XgbaPcEvent*e,unsigned route,uint8_t*out,size_t n){
 struct Session*s=(struct Session*)session;
 return s==api_session&&pc_portal_match(s,e)&&(route==e->route||route==e->token)&&pc_copy_snapshot(s->world+route,out,n);
}
/* Exact full readback before any write. Independent R119 guard restricts
 * changed bytes to authenticated native party, PC and approved bag mirrors.
 * No guest-controlled address/pointer escapes the reviewed byte images. */
static bool pc_portal_write(struct World*w,const uint8_t*image){
 struct mCore*c=w->core;size_t en=0,fn=0;uint8_t*ew=c->getMemoryBlock(c,2,&en),*fl=c->getMemoryBlock(c,15,&fn);
 if(!ew||!fl||en!=XGBA_PC_EW||fn!=FLASH)return false;
 memcpy(ew,image,en);memcpy(fl,image+XGBA_PC_FLASH_AT,fn);return true;
}
static bool pc_portal_pair_exact(struct XgbaVisual*session,const struct XgbaPcEvent*e,const uint8_t*src,const uint8_t*dst,uint8_t*tmp,size_t n){
 return xgba_resident_pc_portal_snapshot(session,e,e->route,tmp,n)&&!memcmp(tmp,src,n)&&
        xgba_resident_pc_portal_snapshot(session,e,e->token,tmp,n)&&!memcmp(tmp,dst,n);
}
bool xgba_resident_pc_portal_stage(struct XgbaVisual*session,const struct XgbaPcEvent*e,const uint8_t*source,const uint8_t*before,const uint8_t*after,size_t n,uint64_t*id){
 struct Session*s=(struct Session*)session;
 if(s!=api_session||!pc_portal_match(s,e)||s->pc.staged||s->pc_serial==UINT64_MAX||!source||!id||
    !xgba_pc_joint_guard_portal_selected(e->token==6?1:2,before,after,n,s->pc.portal_previous))return false;
 uint8_t*tmp=malloc(n);if(!tmp)return false;
 if(!pc_portal_pair_exact(session,e,source,before,tmp,n)){free(tmp);return false;}
 struct World*w=s->world+e->token;
 bool ok=pc_portal_write(w,after)&&pc_portal_pair_exact(session,e,source,after,tmp,n);
 if(!ok){if(!pc_portal_write(w,before)||!pc_portal_pair_exact(session,e,source,before,tmp,n))s->sealed=true;free(tmp);return false;}
 free(tmp);s->pc.staged=true;s->pc.stage_id=++s->pc_serial;
 XgbaProviderSha256(source,n,s->pc.source_sha);XgbaProviderSha256(before,n,s->pc.before_sha);XgbaProviderSha256(after,n,s->pc.after_sha);*id=s->pc.stage_id;return true;
}
bool xgba_resident_pc_portal_resolve(struct XgbaVisual*session,const struct XgbaPcEvent*e,uint64_t id,const uint8_t*source,const uint8_t*before,const uint8_t*after,size_t n,bool published){
 struct Session*s=(struct Session*)session;
 if(s!=api_session||!pc_portal_match(s,e)||!s->pc.staged||id!=s->pc.stage_id||!source||
    !xgba_pc_joint_guard_portal_selected(e->token==6?1:2,before,after,n,s->pc.portal_previous))return false;
 uint8_t h[32];XgbaProviderSha256(source,n,h);if(memcmp(h,s->pc.source_sha,32))return false;
 XgbaProviderSha256(before,n,h);if(memcmp(h,s->pc.before_sha,32))return false;
 XgbaProviderSha256(after,n,h);if(memcmp(h,s->pc.after_sha,32))return false;
 uint8_t*tmp=malloc(n);if(!tmp)return false;
 if(!pc_portal_pair_exact(session,e,source,after,tmp,n)){s->sealed=true;free(tmp);return false;}
 if(!published){bool ok=pc_portal_write(s->world+e->token,before)&&pc_portal_pair_exact(session,e,source,before,tmp,n);
  s->pc.staged=false;s->sealed=true;free(tmp);return ok;}
 if(!pc_flash_generation(e->token==6?1:2,after+XGBA_PC_FLASH_AT,&s->pc_saved_native_generation)){s->sealed=true;free(tmp);return false;}
 uint8_t source_flash_sha[32];XgbaProviderSha256(source+XGBA_PC_FLASH_AT,FLASH,source_flash_sha);
 if(!xj_departure_begin(&s->departure,e->route,e->token,e->generation,source_flash_sha)){s->sealed=true;free(tmp);return false;}
 XgbaProviderSha256(after+XGBA_PC_FLASH_AT,FLASH,s->pc_saved_sha);s->pc_save_settle=0;
 s->pending_source=e->route;s->pending_dest=e->token;s->pending_generation=e->generation;
 s->world[e->route].device.tardis_walk_phase=1;s->warp_samples=0;s->warp_frames=WARP_TOTAL;
 s->pc.staged=false;s->pc.event.state=XGBA_PC_IDLE;s->api_release_latch=true;free(tmp);return true;
}
bool xgba_resident_pc_joint_projection(unsigned profile,const uint8_t*before,const uint8_t*after,size_t n){
 return xgba_pc_joint_guard(profile,before,after,n);
}
void xgba_visual_close(struct XgbaVisual*session){if(session&&(struct Session*)session==api_session)visual_dispose(api_session);}
#endif
