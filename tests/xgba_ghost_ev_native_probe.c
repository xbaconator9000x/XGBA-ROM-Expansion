/* Disposable native routine diagnostic. No player save, boot, or story
 * state is touched. The harness calls the owner's reviewed ARM routines
 * with a private copied 100-byte party card and a synthetic foe species. */
#include <stdio.h>
#include <stdint.h>
#include <stdlib.h>
#include <string.h>
#include <mgba/core/core.h>
#include <mgba/gba/core.h>
#include <mgba/internal/arm/isa-inlines.h>
#include <mgba-util/vfs.h>
#define MON 0x02010000u
#define RETURN 0x03006f00u
static void fail(const char*s){fprintf(stderr,"%s\n",s);exit(2);}
static void call(struct mCore*c,uint32_t func,uint32_t a,uint32_t b){
    struct ARMCore*cpu=c->cpu;
    cpu->gprs[0]=a;cpu->gprs[1]=b;cpu->gprs[2]=0;cpu->gprs[3]=0;
    cpu->gprs[ARM_SP]=0x03007d00;cpu->gprs[ARM_LR]=RETURN|1;
    cpu->executionMode=MODE_THUMB;cpu->cpsr.t=1;cpu->cpsr.i=1;
    cpu->gprs[ARM_PC]=func;ThumbWritePC(cpu);
    for(unsigned i=0;i<500000;i++){
        if(cpu->gprs[ARM_PC]==RETURN+2)return;
        c->step(c);
    }
    fail("native function did not return");
}
int main(int argc,char**argv){
    if(argc!=4)fail("ROM copied-party-card output");
    struct mCore*c=GBACoreCreate();if(!c||!c->init(c))fail("core");
    mCoreInitConfig(c,NULL);
    struct VFile*rom=VFileOpen(argv[1],0);if(!rom||!c->loadROM(c,rom))fail("rom");c->reset(c);
    uint8_t raw[100];FILE*f=fopen(argv[2],"rb");if(!f||fread(raw,1,100,f)!=100||fgetc(f)!=EOF)fail("card");
    fclose(f);for(unsigned i=0;i<100;i++)c->busWrite8(c,MON+i,raw[i]);
    c->busWrite16(c,RETURN,0xe7fe);
    call(c,0x0803e47c,MON,0); /* native initial stats */
    f=fopen(argv[3],"wbx");if(!f)fail("output");
    for(unsigned i=0;i<100;i++)fputc(c->busRead8(c,MON+i),f);
    call(c,0x08043890,MON,1); /* actual native zero-yield species #1 */
    call(c,0x0803e47c,MON,0); /* native recalculation after reward */
    for(unsigned i=0;i<100;i++)fputc(c->busRead8(c,MON+i),f);
    fclose(f);mCoreConfigDeinit(&c->config);c->deinit(c);return 0;
}
