/* Private native test invokes the real multi-resident coordinator/API.
 * The second dormant mCore has a tiny original inert ARM loop: this checks
 * that the active native PC handoff cannot affect another resident, not a
 * two-region gameplay/travel acceptance. */
#define XGBA_VISUAL_API 1
#include "../integration/mgba/xgba_tardis_coordinator.c"
#undef NDEBUG
#include <assert.h>
static uint32_t pixels[W*H];
static void state_hash(struct World*w,uint8_t d[32]){
 size_t n=w->core->stateSize(w->core);uint8_t *b=calloc(1,n);assert(b&&w->core->saveState(w->core,b));
 XgbaProviderSha256(b,n,d);free(b);
}
static void run(struct Session*s,const char *seq){
 for(const char*p=seq;*p;){
  unsigned keys;
  switch(*p++){case 'a':keys=1;break;case 'b':keys=2;break;case 's':keys=8;break;case 'd':keys=128;break;case '-':keys=0;break;default:assert(0);}
  char *end;unsigned n=strtoul(p,&end,10);assert(n&&n<=3600);
  char error[128]={0};assert(xgba_visual_step((struct XgbaVisual*)s,keys,n,pixels,error,sizeof(error))==3);
  p=end;while(*p==' ')++p;
 }
}
static struct Session *fixture_open(const char *cart_path,const char *save_path){
 struct Session*s=calloc(1,sizeof(*s));assert(s);s->seamless=true;s->configured=(1u<<3)|(1u<<1);
 struct World*g=s->world+3,*d=s->world+1;
 g->rom=input(cart_path,32u<<20);g->flash=input(save_path,FLASH);g->flash_size=FLASH;
 char h[65];uint8_t sha[32];XgbaProviderSha256(g->rom,32u<<20,g->digest);hex(g->digest,h);
 assert(!strcmp(h,pc_profiles[2].rom));XgbaProviderSha256(g->flash,FLASH,sha);hex(sha,h);
 assert(!strcmp(h,"43259cf1c1ebc6a08576f91c4ebacbab5abb4906876896562b50c9bb19046a57"));
 d->rom=calloc(1,16u<<20);d->flash=malloc(FLASH);assert(d->rom&&d->flash);
 d->rom[0]=0xfe;d->rom[1]=0xff;d->rom[2]=0xff;d->rom[3]=0xea;d->rom[0xb2]=0x96;
 memset(d->flash,0xff,FLASH);d->flash_size=FLASH;XgbaProviderSha256(d->rom,16u<<20,d->digest);
 mLogSetDefaultLogger(&logger);mount(d,1);mount(g,3);api_session=s;atomic_flag_test_and_set(&api_busy);activate(s,3);
 return s;
}
#ifdef XGBA_PC_JNI_TEST
#include <jni.h>
JNIEXPORT jlong JNICALL Java_org_xgba_visual_ResidentPcHandoffNativeTest_fixtureOpen(JNIEnv*e,jclass cls,jstring cart,jstring save){
 (void)cls;
 const char*a=(*e)->GetStringUTFChars(e,cart,NULL),*b=(*e)->GetStringUTFChars(e,save,NULL);
 if(!a||!b){if(a)(*e)->ReleaseStringUTFChars(e,cart,a);if(b)(*e)->ReleaseStringUTFChars(e,save,b);return 0;}
 struct Session*s=fixture_open(a,b);
 (*e)->ReleaseStringUTFChars(e,cart,a);(*e)->ReleaseStringUTFChars(e,save,b);
 return (jlong)(intptr_t)s;
}
#else
/* Actual original inert mCores: verify the production projection writer
 * in native RAM/Flash, not the donor-specific READY event or gameplay. */
static void inert_world(struct World*w,unsigned id,const uint8_t*flash){
 w->rom=calloc(1,profiles[id].size);w->flash=malloc(FLASH);assert(w->rom&&w->flash);
 w->rom[0]=0xfe;w->rom[1]=0xff;w->rom[2]=0xff;w->rom[3]=0xea;w->rom[0xb2]=0x96;
 memcpy(w->flash,flash,FLASH);w->flash_size=FLASH;XgbaProviderSha256(w->rom,profiles[id].size,w->digest);
 mount(w,id);
 struct GBASavedata*sd=&((struct GBA*)w->core->board)->memory.savedata;
 if(sd->type==GBA_SAVEDATA_AUTODETECT)GBASavedataForceType(sd,GBA_SAVEDATA_FLASH1M);
 assert(sd->type==GBA_SAVEDATA_FLASH1M);
}
static int original_projection(const char*before_path,const char*after_path){
 uint8_t*a=input(before_path,XGBA_PC_SNAPSHOT_BYTES),*b=input(after_path,XGBA_PC_SNAPSHOT_BYTES);assert(a&&b);
 unsigned off;assert(xgba_pc_page_guard(1,a,b,XGBA_PC_SNAPSHOT_BYTES,&off));
 struct Session*s=calloc(1,sizeof(*s));assert(s);s->configured=(1u<<1)|(1u<<3);
 mLogSetDefaultLogger(&logger);inert_world(s->world+1,1,a+XGBA_PC_FLASH_AT);inert_world(s->world+3,3,a+XGBA_PC_FLASH_AT);
 api_session=s;s->active=1;atomic_flag_test_and_set(&api_busy);
 struct mCore*c=s->world[1].core;size_t en=0,fn=0;uint8_t*ew=c->getMemoryBlock(c,2,&en),*fl=c->getMemoryBlock(c,15,&fn);
 assert(ew&&fl&&en==XGBA_PC_EW&&fn==XGBA_PC_FLASH);
 memcpy(ew,a,en);memcpy(fl,a+XGBA_PC_FLASH_AT,fn);
 uint8_t d0[32],d1[32];state_hash(s->world+3,d0);
 assert(pc_write_projection(s,b,off)&&!memcmp(ew,b,en)&&!memcmp(fl,b+XGBA_PC_FLASH_AT,fn));
 state_hash(s->world+3,d1);assert(!memcmp(d0,d1,32));
 assert(pc_write_projection(s,a,off)&&!memcmp(ew,a,en)&&!memcmp(fl,a+XGBA_PC_FLASH_AT,fn));
 state_hash(s->world+3,d1);assert(!memcmp(d0,d1,32));
 free(a);free(b);xgba_visual_close((struct XgbaVisual*)s);
 puts("PASS actual two original inert mCore projections: exact full EWRAM and Flash apply/rollback; dormant serialized state unchanged; no donor selector event");
 return 0;
}
/* Original-core fixture exercises the newly added Save observer, not
 * a commercial cartridge's normal Save script or trusted C owner ack. */
static int original_save_observer(const char*a_path,const char*b_path){
 uint8_t*a=input(a_path,FLASH),*b=input(b_path,FLASH);assert(a&&b);
 uint32_t ga,gb;assert(pc_flash_generation(1,a,&ga)&&pc_flash_generation(1,b,&gb)&&gb>ga);
 struct Session*s=calloc(1,sizeof(*s));assert(s);s->configured=(1u<<1)|(1u<<3);
 mLogSetDefaultLogger(&logger);inert_world(s->world+1,1,a);inert_world(s->world+3,3,a);
 s->active=1;s->pc_owned=true;s->pc_saved=true;s->pc_saved_native_generation=ga;s->pc.event.state=XGBA_PC_IDLE;
 XgbaProviderSha256(a,FLASH,s->pc_saved_sha);struct World*w=s->world+1,*peer=s->world+3;
 size_t n=0;uint8_t*fl=w->core->getMemoryBlock(w->core,15,&n);assert(fl&&n==FLASH);memcpy(fl,a,n);
 uint8_t p0[32],p1[32],w0[32],w1[32];state_hash(peer,p0);
 pc_observe_save(s,w,1);assert(s->pc.event.state==XGBA_PC_IDLE);
 memcpy(fl,b,n); /* test fixture only, not a native gameplay save */
 for(unsigned i=0;i<3;i++){pc_observe_save(s,w,1);assert(s->pc.event.state==XGBA_PC_IDLE);}
 pc_observe_save(s,w,1);assert(s->pc.event.state==XGBA_PC_SAVE_READY&&pc_blocked(s));
 state_hash(w,w0);advance(s,1,120);advance(s,0,120);state_hash(w,w1);state_hash(peer,p1);
 assert(!memcmp(w0,w1,32)&&!memcmp(p0,p1,32)&&!memcmp(fl,b,n));
 /* A stable changed Flash image with no newer generation is refused. */
 s->pc.event.state=XGBA_PC_IDLE;s->pc_saved_native_generation=gb;s->pc_save_settle=0;
 for(unsigned i=0;i<4;i++)pc_observe_save(s,w,1);
 assert(s->pc.event.state==XGBA_PC_REFUSED&&pc_blocked(s));
 state_hash(peer,p1);assert(!memcmp(p0,p1,32)&&!memcmp(fl,b,n));
 api_session=s;atomic_flag_test_and_set(&api_busy);xgba_visual_close((struct XgbaVisual*)s);free(a);free(b);
 puts("PASS actual two original inert mCores: stable newer native-layout Flash freezes frames, changed same-generation refused, active/dormant serialized states and Flash unchanged");
 return 0;
}
/* Actual public C admission rejects unreviewed original cartridges and
 * malformed sizes before allocating/starting a native game core. */
static int cold_admission_guard(void){
 uint8_t*cart=calloc(1,XGBA_PC_CART_BYTES),*flash=calloc(1,FLASH);
 char err[128]={0};assert(cart&&flash);
 assert(!xgba_resident_pc_open(cart,1,cart,XGBA_PC_CART_BYTES,flash,FLASH,flash,FLASH,6,err,sizeof err));
 assert(strstr(err,"exact paired selector inputs refused")&&!api_session);
 assert(!xgba_resident_pc_open(cart,XGBA_PC_CART_BYTES,cart,XGBA_PC_CART_BYTES,flash,FLASH,flash,FLASH,6,err,sizeof err));
 assert(strstr(err,"exact paired selector inputs refused")&&!api_session);
 assert(!atomic_flag_test_and_set(&api_busy));atomic_flag_clear(&api_busy);
 free(cart);free(flash);puts("PASS actual C cold admission rejects malformed and unreviewed cartridge pairs before core start");return 0;
}
int main(int argc,char**argv){
 if(argc==2&&!strcmp(argv[1],"--cold-admission-guard"))return cold_admission_guard();
 if(argc==4&&!strcmp(argv[1],"--original-save-observer"))return original_save_observer(argv[2],argv[3]);
 if(argc==4&&!strcmp(argv[1],"--original-projection"))return original_projection(argv[2],argv[3]);
 if(argc!=3){fprintf(stderr,"Usage: native-origin-selector private-seed\n");return 2;}
 struct Session*s=fixture_open(argv[1],argv[2]);struct World*g=s->world+3,*d=s->world+1;
 uint8_t dormant0[32],dormant1[32],active0[32],active1[32];state_hash(d,dormant0);
 run(s,"-900 s15 -60 a8 -140 a12 -75 a10 -155 a10 -395 b8 -100 b8 -100 b8 -120 -600");
 struct XgbaPcEvent e={0};assert(xgba_visual_pc_event((struct XgbaVisual*)s,&e)&&e.state==XGBA_PC_IDLE);
 run(s,"a8 -150 a8 -120 d8 -60 a8 -150 a8 -120");
 assert(xgba_visual_pc_event((struct XgbaVisual*)s,&e)&&e.state==XGBA_PC_ARMED);
 run(s,"b8 -240");assert(xgba_visual_pc_event((struct XgbaVisual*)s,&e)&&e.state==XGBA_PC_IDLE);
 run(s,"a8 -150 a8 -120 d8 -60 a8 -150 a8 -120");
 assert(xgba_visual_pc_event((struct XgbaVisual*)s,&e)&&e.state==XGBA_PC_ARMED);
 run(s,"a8 -150 a8 -120 d8 -60 a8 -150 a8 -120 d8 -60 a8 -150 a8 -120 d8 -60 a8 -150 a8 -120 -120");
 assert(xgba_visual_pc_event((struct XgbaVisual*)s,&e)&&e.state==XGBA_PC_READY&&e.token==0xb06f&&e.magic==0xc105&&e.route==3&&e.profile==3&&e.generation==1);
 assert(!ready(s));uint8_t *snap=malloc(XGBA_PC_SNAPSHOT_BYTES);assert(snap);
 struct XgbaPcEvent bad=e;bad.generation++;
 memset(snap,0x42,XGBA_PC_SNAPSHOT_BYTES);assert(!xgba_visual_pc_snapshot((struct XgbaVisual*)s,&bad,snap,XGBA_PC_SNAPSHOT_BYTES));
 for(size_t i=0;i<XGBA_PC_SNAPSHOT_BYTES;i++)assert(snap[i]==0x42);
 assert(xgba_visual_pc_snapshot((struct XgbaVisual*)s,&e,snap,XGBA_PC_SNAPSHOT_BYTES));
 assert(!memcmp(snap+0x40000+0x8000,g->flash,FLASH)); /* owner not called: native flash not committed */
 state_hash(g,active0);run(s,"a30 -120");state_hash(g,active1);state_hash(d,dormant1);
 assert(!memcmp(active0,active1,32)&&!memcmp(dormant0,dormant1,32));
 assert(xgba_visual_pc_event((struct XgbaVisual*)s,&e)&&e.state==XGBA_PC_READY);
 free(snap);xgba_visual_close((struct XgbaVisual*)s);
 puts("PASS actual Ghost native multi-resident frame handoff: native cancel/rearm, Box111 pending, active/dormant state frozen, snapshot exact, stale refused, zero writes");
 return 0;
}

#endif
