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
 assert(!xgba_resident_pc_open_portal(cart,XGBA_PC_CART_BYTES,cart,XGBA_PC_CART_BYTES,flash,FLASH,flash,FLASH,6,err,sizeof err));
 assert(!atomic_flag_test_and_set(&api_busy));atomic_flag_clear(&api_busy);
 free(cart);free(flash);puts("PASS actual C cold admission rejects malformed and unreviewed cartridge pairs before core start");return 0;
}
/* Original inert native mCore fixture: manufacture only an original blank
 * 64x64 test object's descriptors and mark the reviewed identity in this
 * test process. Not a commercial donor, guest-script or ordinary gameplay.
 * Exercising real C stage/readback/rollback with actual native memory. */
static void portal_fixture_world(struct World*w,unsigned route,const uint8_t*image){
 inert_world(w,route,image+XGBA_PC_FLASH_AT);
 unsigned profile=route==6?1:2;
 for(unsigned j=0;j<32;j++){unsigned v;assert(sscanf(pc_profiles[profile-1].rom+2*j,"%2x",&v)==1);w->digest[j]=(uint8_t)v;}
 memcpy(w->device.provider.host.source_sha256,w->digest,32);
 size_t en=0,in=0;uint8_t*ew=w->core->getMemoryBlock(w->core,2,&en),*iw=w->core->getMemoryBlock(w->core,3,&in);
 assert(ew&&iw&&en==XGBA_PC_EW&&in==XGBA_PC_IW);
 memcpy(ew,image,en);memcpy(iw,image+en,in);
 /* Original blank art in inert ROM; no protected graphical data. */
 unsigned table=route==6?0xeb1000:0x100000,slot=route==6?239:152;
 if(route==3){uint32_t p=0x08000000u+table;memcpy(w->rom+0x5f2f4,&p,4);}
 uint32_t v=0x08120000u;memcpy(w->rom+table+slot*4,&v,4);
 uint16_t fields[]={2048,64,64};memcpy(w->rom+0x120000+6,fields,6);
 v=0x08120100u;memcpy(w->rom+0x120000+28,&v,4);v=0x08121000u;memcpy(w->rom+0x120100,&v,4);
 w->core->busWrite16(w->core,0x04000000,0x40);
 w->core->busWrite16(w->core,0x07000000,0);
 w->core->busWrite16(w->core,0x07000002,0xc000);
 w->core->busWrite16(w->core,0x07000004,0);
 for(unsigned j=0;j<2048;j+=2)w->core->busWrite16(w->core,0x06010000+j,0);
 w->device.tardis_walk_enabled=1;w->device.tardis_inside=1;w->device.tardis_walk_phase=1;w->warmed=true;
 memset(w->lcd,0,W*H*sizeof(mColor));
 assert(pc_portal_field(w,profile,true));
}
static int original_portal_stage(const char*srcfile,const char*dstfile,const char*afterfile){
 size_t n=XGBA_PC_SNAPSHOT_BYTES;uint8_t*src=input(srcfile,n),*dst=input(dstfile,n),*after=input(afterfile,n),*tmp=malloc(n);
 assert(src&&dst&&after&&tmp&&xgba_pc_joint_guard(2,dst,after,n));
 for(unsigned publish=0;publish<2;publish++){
  struct Session*s=calloc(1,sizeof(*s));assert(s);s->configured=(1u<<3)|(1u<<6);
  s->active=6;s->generation=1;s->pc_owned=s->pc_portal=s->pc_saved=s->seamless=s->object_warp=s->inside_warp=true;
  mLogSetDefaultLogger(&logger);portal_fixture_world(s->world+6,6,src);portal_fixture_world(s->world+3,3,dst);
  api_session=s;atomic_flag_test_and_set(&api_busy);s->pc.event=(struct XgbaPcEvent){XGBA_PC_IDLE,6,1,1,0,0};
  XgbaProviderSha256(src+XGBA_PC_FLASH_AT,FLASH,s->pc_saved_sha);
  struct World*w=s->world+6;assert(ready(s)==(1u<<3));
  w->core->busWrite32(w->core,0x020370b8,(14u<<16)|3u);
  assert(pc_portal_field_selected(w,1,true,3)&&!pc_portal_field(w,1,true));
  w->core->busWrite32(w->core,0x020370b8,0xc105b001u);
  assert(!pc_portal_field_selected(w,1,true,3));
  w->core->busWrite32(w->core,0x020370b8,0);
  struct World *g=s->world+3;g->core->busWrite32(g->core,0x020370b8,(14u<<16)|25u);
  assert(pc_portal_field(g,2,true));g->core->busWrite32(g->core,0x020370b8,0);
assert(XgbaTardisArm(&w->device,w->digest,ready(s),1));
  w->core->busWrite32(w->core,XGBA_TARDIS_REG_TARGET,3);w->core->busWrite32(w->core,XGBA_TARDIS_REG_COMMAND,1);
  struct XgbaTardisRequest r={0};assert(XgbaTardisTake(&w->device,&r));
  struct XgbaTardisRequest stale=r;stale.generation++;assert(!pc_portal_event_ready(s,&stale));
  assert(pc_portal_event_ready(s,&r)&&pc_blocked(s));
  struct XgbaPcEvent e=s->pc.event,bad=e;bad.generation++;
  assert(!xgba_resident_pc_portal_snapshot((struct XgbaVisual*)s,&bad,6,tmp,n));
  assert(xgba_resident_pc_portal_snapshot((struct XgbaVisual*)s,&e,6,tmp,n));
  if(memcmp(tmp,src,n)){for(size_t at=0;at<n;at++)if(tmp[at]!=src[at]){fprintf(stderr,"source native fixture differs at %zx actual=%02x expected=%02x\n",at,tmp[at],src[at]);break;}assert(0);}
  assert(xgba_resident_pc_portal_snapshot((struct XgbaVisual*)s,&e,3,tmp,n)&&!memcmp(tmp,dst,n));
  uint8_t h0[32],h1[32];state_hash(w,h0);advance(s,1,30);advance(s,0,30);state_hash(w,h1);assert(!memcmp(h0,h1,32));
  uint64_t id=0;assert(!xgba_resident_pc_portal_stage((struct XgbaVisual*)s,&bad,src,dst,after,n,&id));
  assert(xgba_resident_pc_portal_stage((struct XgbaVisual*)s,&e,src,dst,after,n,&id)&&id);
  assert(!xgba_resident_pc_portal_resolve((struct XgbaVisual*)s,&e,id+1,src,dst,after,n,publish));
  state_hash(w,h1);assert(!memcmp(h0,h1,32));
  assert(xgba_resident_pc_portal_resolve((struct XgbaVisual*)s,&e,id,src,dst,after,n,publish));
  assert(!xgba_resident_pc_portal_resolve((struct XgbaVisual*)s,&e,id,src,dst,after,n,publish));
  assert(pc_copy_snapshot(s->world+3,tmp,n)&&!memcmp(tmp,publish?after:dst,n));
  assert(pc_copy_snapshot(w,tmp,n)&&!memcmp(tmp,src,n));
  assert(publish?(s->warp_frames==WARP_TOTAL&&s->pending_dest==3&&!s->sealed):(s->sealed&&!s->warp_frames));
  xgba_visual_close((struct XgbaVisual*)s);
 }
 free(src);free(dst);free(after);free(tmp);
 puts("PASS actual original inert paired mCores: MMIO request, stale refusal, full frozen snapshot, guarded stage/rollback and one-use published transition scheduling; not commercial guest-script or actual walk-out");
 return 0;
}
/* Real inert mCore test of the actual top-level observer and save ack.
 * No commercial ROM, native menu or gameplay Save; original fixture
 * manufactures a newer valid bank and exact live mirrors at another map. */
static int original_field_save(unsigned profile,const char*before,const char*after){
 size_t n=XGBA_PC_SNAPSHOT_BYTES;
 uint8_t*a=input(before,n),*b=input(after,n),*copy=malloc(n);
 assert(a&&b&&copy&&(profile==1||profile==2));
 assert(xgba_pc_joint_guard(profile,b,b,n));
 /* New admission policy is independent from the ordinary Save observer.
  * This reviewed-layout fixture is away from Pallet. Cold scratch must
  * be zero, and exact coordinates, callbacks and all aliases must agree. */
 assert(xgba_pc_joint_guard_cold_field(profile,b,n));
 unsigned cold_sb=xpg32(b+XGBA_PC_EW+0x5008)-0x02000000u;
 unsigned cold_pc=xpg32(b+XGBA_PC_EW+0x5010)-0x02000000u;
 unsigned cold_at[]={cold_sb,cold_sb+4,cold_pc,0x24284,0x370b8,XGBA_PC_EW+0x30f0,XGBA_PC_EW+0x5008,profile==1?0x3c354+2:cold_sb+0x430+2};
 for(unsigned j=0;j<sizeof cold_at/sizeof *cold_at;j++){
  memcpy(copy,b,n);copy[cold_at[j]]^=1;
  assert(!xgba_pc_joint_guard_cold_field(profile,copy,n));
 }
 unsigned route=profile==1?6:3,other=route==6?3:6;uint32_t ga,gb;
 assert(pc_flash_generation(profile,a+XGBA_PC_FLASH_AT,&ga)&&
        pc_flash_generation(profile,b+XGBA_PC_FLASH_AT,&gb)&&gb>ga);
 struct Session*s=calloc(1,sizeof(*s));assert(s);
 s->active=route;s->generation=1;s->configured=(1u<<3)|(1u<<6);
 s->pc_saved=s->pc_owned=s->pc_portal=true;s->pc_saved_native_generation=ga;
 mLogSetDefaultLogger(&logger);
 inert_world(s->world+route,route,a+XGBA_PC_FLASH_AT);
 inert_world(s->world+other,other,a+XGBA_PC_FLASH_AT);
 struct World*w=s->world+route;struct mCore*c=w->core;
 for(unsigned j=0;j<32;j++){unsigned v;assert(sscanf(pc_profiles[profile-1].rom+2*j,"%2x",&v)==1);w->digest[j]=(uint8_t)v;}
 size_t en=0,in=0,fn=0;uint8_t*ew=c->getMemoryBlock(c,2,&en),*iw=c->getMemoryBlock(c,3,&in),*fl=c->getMemoryBlock(c,15,&fn);
 assert(ew&&iw&&fl&&en==XGBA_PC_EW&&in==XGBA_PC_IW&&fn==FLASH);
 memcpy(ew,b,en);memcpy(iw,b+en,in);memcpy(fl,a+XGBA_PC_FLASH_AT,fn);
 memset(w->lcd,0,W*H*sizeof(mColor));
 XgbaProviderSha256(fl,FLASH,s->pc_saved_sha);
 api_session=s;atomic_flag_test_and_set(&api_busy);
 pc_observe(s);assert(s->pc.event.state==XGBA_PC_IDLE);
 memcpy(fl,b+XGBA_PC_FLASH_AT,fn);
 unsigned sb=xpg32(iw+0x5008)-0x02000000u;
 /* Same newer Flash, wrong live coordinates: cannot publish. */
 ew[sb]^=1;
 for(unsigned i=0;i<5;i++)pc_observe(s);
 assert(s->pc.event.state==XGBA_PC_IDLE);
 ew[sb]^=1;
 /* A PC token or boarded portal is never a normal Save. */
 ew[0x370b8]=1;
 for(unsigned i=0;i<5;i++)pc_observe(s);
 assert(s->pc.event.state==XGBA_PC_IDLE);
 ew[0x370b8]=0;w->device.tardis_inside=1;
 for(unsigned i=0;i<5;i++)pc_observe(s);
 assert(s->pc.event.state==XGBA_PC_IDLE);
 w->device.tardis_inside=0;
 /* A live bag alias mismatch cannot become a canonical Save. */
 unsigned pocket=profile==1?0x3c354:sb+0x430;
 ew[pocket+2]^=1;
 for(unsigned i=0;i<4;i++)pc_observe(s);
 assert(s->pc.event.state==XGBA_PC_IDLE);
 ew[pocket+2]^=1;
 for(unsigned i=0;i<4;i++)pc_observe(s);
 assert(s->pc.event.state==XGBA_PC_SAVE_READY&&pc_blocked(s));
 struct XgbaPcEvent e=s->pc.event,bad=e;bad.generation++;
 assert(!pc_snapshot(s,&bad,copy,n));
 assert(pc_snapshot(s,&e,copy,n)&&!memcmp(copy,b,n));
 uint8_t h0[32],h1[32],p0[32],p1[32];state_hash(w,h0);state_hash(s->world+other,p0);
 advance(s,1,120);advance(s,0,120);
 state_hash(w,h1);state_hash(s->world+other,p1);
 assert(!memcmp(h0,h1,32)&&!memcmp(p0,p1,32));
 assert(!xgba_visual_pc_save_ack((struct XgbaVisual*)s,&bad,b,n));
 assert(xgba_visual_pc_save_ack((struct XgbaVisual*)s,&e,b,n));
 assert(!xgba_visual_pc_save_ack((struct XgbaVisual*)s,&e,b,n));
 assert(s->pc_saved_native_generation==gb&&s->pc.event.state==XGBA_PC_IDLE);
 state_hash(w,h1);state_hash(s->world+other,p1);
 assert(!memcmp(h0,h1,32)&&!memcmp(p0,p1,32));
 assert(!memcmp(fl,b+XGBA_PC_FLASH_AT,fn));
 /* A changed incomplete bank never publishes. A short stable gap is
  * tolerated; 120 eligible settled field frames refuse; no mutation. */
 fl[0x1000]^=1;
 for(unsigned i=0;i<119;i++)pc_observe(s);
 assert(s->pc.event.state==XGBA_PC_IDLE);
 pc_observe(s);assert(s->pc.event.state==XGBA_PC_REFUSED&&pc_blocked(s));
 state_hash(s->world+other,p1);assert(!memcmp(p0,p1,32));
 free(a);free(b);free(copy);xgba_visual_close((struct XgbaVisual*)s);
 printf("PASS actual original inert profile %u: field Save observer/whole snapshot/one-use ack, token/boarded/mirror negatives, active and dormant unchanged\n",profile);
 return 0;
}
int main(int argc,char**argv){
 if(argc==5&&!strcmp(argv[1],"--original-field-save"))return original_field_save((unsigned)atoi(argv[2]),argv[3],argv[4]);
 if(argc==5&&!strcmp(argv[1],"--original-portal-stage"))return original_portal_stage(argv[2],argv[3],argv[4]);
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
