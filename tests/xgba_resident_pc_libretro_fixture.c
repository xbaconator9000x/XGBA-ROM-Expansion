/* Fictional libretro ABI fixture: no GBA software or actual emulator.
 * Exposes native memory descriptors and real frame/input callbacks so Python
 * adapter tests exercise ctypes rather than mocking the core entrypoint. */
#include <stdbool.h>
#include <stddef.h>
#include <stdint.h>
#include <string.h>

typedef bool (*Env)(unsigned,void*);
typedef void (*Video)(const void*,unsigned,unsigned,size_t);
typedef void (*Poll)(void);
typedef int16_t (*Input)(unsigned,unsigned,unsigned,unsigned);
typedef struct {
 uint64_t flags; void *ptr; size_t offset,start,select,disconnect,length;
 const char *addrspace;
} Desc;
typedef struct {const Desc *descriptors; unsigned count;} Map;
static Env env;
static Video video;
static Poll poll;
static Input input;
static uint8_t ewram[0x40000], iwram[0x8000], flash[0x20000];
static uint32_t lcd[240*160];
static unsigned frames, held;
void retro_set_environment(Env f){env=f;}
void retro_set_video_refresh(Video f){video=f;}
void retro_set_input_poll(Poll f){poll=f;}
void retro_set_input_state(Input f){input=f;}
void retro_set_audio_sample(void (*f)(int16_t,int16_t)){(void)f;}
void retro_set_audio_sample_batch(size_t (*f)(const int16_t*,size_t)){(void)f;}
void retro_init(void){frames=held=0;}
void retro_deinit(void){}
void retro_unload_game(void){}
bool retro_load_game(const void *p){
 (void)p;
 memset(ewram,0,sizeof ewram);memset(iwram,0,sizeof iwram);
 const Desc d[]={{.ptr=ewram,.start=0x02000000,.length=sizeof ewram},
                 {.ptr=iwram,.start=0x03000000,.length=sizeof iwram}};
 Map m={d,2};int format=1; /* XRGB8888 */
 return env(10,&format) && env(36|0x10000,&m);
}
size_t retro_get_memory_size(unsigned i){return i==0?sizeof flash:0;}
void *retro_get_memory_data(unsigned i){return i==0?flash:NULL;}
unsigned fixture_frames(void){return frames;}
unsigned fixture_held(void){return held;}
void retro_run(void){
 poll(); ++frames;
 if(input(0,1,0,8))++held;  /* A as supplied by actual host callback. */
 uint16_t token[2]={0,0};
 if(frames==2){token[0]=0xb000+111;token[1]=0xc105;}
 /* Fictional guest emits the reviewed selector token on frame two. */
 if(frames==2)memcpy(ewram+0x370b8,token,sizeof token);
 memset(lcd,frames==1?0xff:0,sizeof lcd);
 video(lcd,240,160,240*4);
}
