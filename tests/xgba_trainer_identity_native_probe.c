/* Native exact Ghost Grey and Radical Red ownership & obedience branch probe.
 * Runs original ARM Thumb code in a disposable mGBA core. No save mounted,
 * no ROM patch. The caller supplies the 14-byte native player fields and a
 * copied genuine 100-byte native party record. Synthetic battle setup tests
 * the actual ownership and badge-gated decision; it is not a gameplay clip. */
#include <stdio.h>
#include <stdint.h>
#include <stdlib.h>
#include <string.h>
#include <mgba/core/core.h>
#include <mgba/gba/core.h>
#include <mgba/internal/arm/isa-inlines.h>
#include <mgba-util/vfs.h>
#define MON 0x02024284u
#define SB1 0x02008000u
#define SB2 0x02004000u
#define RETURN 0x03006f00u
#define ATTACKER 0x02023d6bu
#define BATTLE 0x02023be4u
#define RNG 0x03005000u
static void fail(const char*s){fprintf(stderr,"%s\n",s);exit(2);}
static void put(struct mCore*c,uint32_t a,const uint8_t*b,unsigned n){for(unsigned i=0;i<n;i++)c->busWrite8(c,a+i,b[i]);}
static uint32_t invoke(struct mCore*c,uint32_t func,uint32_t a,uint32_t b,int branch){
    struct ARMCore*cpu=c->cpu;
    cpu->gprs[0]=a;cpu->gprs[1]=b;cpu->gprs[2]=0;cpu->gprs[3]=0;
    cpu->gprs[ARM_SP]=0x03007d00;cpu->gprs[ARM_LR]=RETURN|1;
    cpu->executionMode=MODE_THUMB;cpu->cpsr.t=1;cpu->cpsr.i=1;
    cpu->gprs[ARM_PC]=func;ThumbWritePC(cpu);
    for(unsigned i=0;i<100000;i++){
        uint32_t pc=cpu->gprs[ARM_PC];
        if(branch&&pc==0x0801d518u+2)return 1; /* actual disobedience branch */
        if(branch&&pc==0x0801d4f4u+2)return 0; /* native allowed branch */
        if(pc==RETURN+2)return cpu->gprs[0];
        c->step(c);
    }
    fail("native trainer routine did not return");return 99;
}
static void setup(struct mCore*c,const uint8_t*who,const uint8_t*card,unsigned badge,unsigned level){
    uint8_t zero[0x1000]={0},battle[88]={0};
    c->reset(c);put(c,SB1,zero,sizeof zero);put(c,SB2,zero,sizeof zero);
    c->busWrite32(c,0x03005008u,SB1);c->busWrite32(c,0x0300500cu,SB2);
    put(c,SB2,who,14);c->busWrite16(c,RETURN,0xe7fe);
    put(c,MON,card,100);
    c->busWrite32(c,0x02022b4cu,0);c->busWrite8(c,ATTACKER,0);
    c->busWrite8(c,0x02023bd6u,0);c->busWrite16(c,0x02023bceu,0);
    memcpy(battle+0x54,card+4,4);memcpy(battle+0x3c,card+20,7);
    battle[0x43]=255;battle[0x2a]=(uint8_t)level;
    put(c,BATTLE,battle,sizeof battle);
    c->busWrite8(c,SB1+0xee0+0x827/8,badge?(1u<<(0x827%8)):0);
    c->busWrite32(c,RNG,1); /* deterministic first roll 198, >10 threshold for Lv16 */
}
static void row(struct mCore*c,const char*label,const uint8_t*who,const uint8_t*card,unsigned badge,unsigned level,unsigned other,unsigned disobey){
    setup(c,who,card,badge,level);
    uint32_t result=invoke(c,0x0804425cu,MON,0,0);
    if(result!=other)fail("actual native GetMonData/IsOtherTrainer differs");
    for(unsigned i=0;i<100;i++)if(c->busRead8(c,MON+i)!=card[i])fail("native OT lookup changed party");
    for(unsigned i=0;i<14;i++)if(c->busRead8(c,SB2+i)!=who[i])fail("native OT lookup changed player");
    setup(c,who,card,badge,level);
    result=invoke(c,0x0801d438u,0,0,1);
    if(result!=disobey)fail("actual native battle obedience decision differs");
    for(unsigned i=0;i<100;i++)if(c->busRead8(c,MON+i)!=card[i])fail("obedience decision changed party");
    for(unsigned i=0;i<14;i++)if(c->busRead8(c,SB2+i)!=who[i])fail("obedience decision changed player");
    if(c->busRead8(c,SB1+0xee0+0x827/8)!=(badge?(1u<<(0x827%8)):0))fail("native badge bits changed");
    printf("%s level=%u badge_fixture=%u is_other=%u disobey_branch=%u\n",label,level,badge,other,disobey);
}
int main(int argc,char**argv){
    if(argc!=3)fail("exact ROM and private native fixture path");
    struct mCore*c=GBACoreCreate();if(!c||!c->init(c))fail("core");mCoreInitConfig(c,NULL);
    struct VFile*rom=VFileOpen(argv[1],0);if(!rom||!c->loadROM(c,rom))fail("rom");
    uint8_t data[128],changed[14];FILE*f=fopen(argv[2],"rb");
    if(!f||fread(data,1,sizeof data,f)!=sizeof data||fgetc(f)!=EOF)fail("fixture");fclose(f);
    const uint8_t*own=data,*card=data+14,*other=data+114;
    if(card[84]!=16)fail("expected exact native Lv16 card");
    row(c,"canonical own",own,card,0,16,0,0);
    row(c,"genuinely different original OT",other,card,0,16,1,1);
    row(c,"traded under local badge ceiling",other,card,0,5,1,0);
    row(c,"traded local final badge",other,card,1,16,1,0);
    memcpy(changed,own,14);changed[12]^=1; /* same displayed TID, different SID */
    row(c,"same TID different SID",changed,card,0,16,1,1);
    memcpy(changed,own,14);changed[0]^=1;
    row(c,"same full ID different OT name",changed,card,0,16,1,1);
    mCoreConfigDeinit(&c->config);c->deinit(c);return 0;
}
