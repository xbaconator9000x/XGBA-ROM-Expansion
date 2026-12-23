/* The real device source in existing portable GBA stub. No native guest or
 * actual transfer proof; verifies mailbox contract, isolation and take-once. */
#define main existing_r24_main
#include "test_xgba_r24_mmio_unit.c"
#undef main
int main(void)
{
    assert(existing_r24_main()==0);
    struct XgbaGbaDevice d={0};
    struct GBA gba={0};
    struct XgbaMgbaProviderV1 host={0};
    uint8_t id[32];memset(id,0x2a,sizeof(id));memcpy(host.source_sha256,id,32);
    assert(XgbaDeviceInit(&d,&host,1,"fixture",id)==0);
    gba.xgbaDevice=&d;gba.memory.wram=sMemory;
    uint32_t value=0xdeadbeef;
    assert(!XgbaDeviceLoad32(&gba,XGBA_TARDIS_REG_MAGIC,&value) && value==0xdeadbeef);
    assert(!XgbaDeviceStore32(&gba,XGBA_TARDIS_REG_TARGET,1));
    assert(read_reg(&gba,XGBA_R7_REG_MAGIC)==XGBA_R7_MMIO_MAGIC);
    uint8_t wrong[32]={0};
    assert(!XgbaTardisArm(&d,wrong,2,1));
    assert(!XgbaTardisArm(&d,id,1,1));
    assert(!XgbaTardisArm(&d,id,0x100,1));
    assert(!XgbaTardisArm(&d,id,2,0));
    assert(XgbaTardisArm(&d,id,2,1));
    assert(read_reg(&gba,XGBA_TARDIS_REG_MAGIC)==XGBA_TARDIS_MAGIC);
    assert(read_reg(&gba,XGBA_TARDIS_REG_VERSION)==1);
    assert(read_reg(&gba,XGBA_TARDIS_REG_READY)==2);
    require_write(&gba,XGBA_TARDIS_REG_TARGET,2);
    require_write(&gba,XGBA_TARDIS_REG_COMMAND,1);
    assert(read_reg(&gba,XGBA_TARDIS_REG_STATUS)==0);
    require_write(&gba,XGBA_TARDIS_REG_TARGET,UINT32_MAX);
    require_write(&gba,XGBA_TARDIS_REG_COMMAND,1);
    assert(read_reg(&gba,XGBA_TARDIS_REG_STATUS)==0);
    require_write(&gba,XGBA_TARDIS_REG_TARGET,1);
    require_write(&gba,XGBA_TARDIS_REG_COMMAND,99);
    assert(read_reg(&gba,XGBA_TARDIS_REG_STATUS)==0);
    require_write(&gba,XGBA_TARDIS_REG_TARGET,1);
    require_write(&gba,XGBA_TARDIS_REG_COMMAND,1);
    assert(read_reg(&gba,XGBA_TARDIS_REG_STATUS)==1);
    assert(read_reg(&gba,XGBA_TARDIS_REG_READY)==0);
    assert(!XgbaTardisArm(&d,id,4,2)); /* pending transaction cannot be displaced */
    require_write(&gba,XGBA_TARDIS_REG_TARGET,6);
    require_write(&gba,XGBA_TARDIS_REG_COMMAND,1);
    struct XgbaTardisRequest req={0};
    assert(XgbaTardisTake(&d,&req));
    assert(req.target==1 && req.generation==1 && !memcmp(req.source_sha256,id,32));
    assert(!XgbaTardisTake(&d,&req));
    assert(!XgbaTardisArm(&d,id,2,1));
    XgbaDeviceReset(&d);
    assert(!XgbaDeviceLoad32(&gba,XGBA_TARDIS_REG_MAGIC,&value));
    assert(!XgbaTardisArm(&d,id,2,1));
    assert(XgbaTardisArm(&d,id,0x40,2));
    require_write(&gba,XGBA_TARDIS_REG_TARGET,6);
    require_write(&gba,XGBA_TARDIS_REG_COMMAND,1);
    assert(XgbaTardisTake(&d,&req) && req.target==6 && req.generation==2);
    assert(read_reg(&gba,XGBA_R7_REG_MAGIC)==XGBA_R7_MMIO_MAGIC);
    assert(!XgbaTardisTake(&d,&req));
    assert(XgbaTardisArm(&d,id,0x80,3));
    require_write(&gba,XGBA_TARDIS_REG_TARGET,1);
    require_write(&gba,XGBA_TARDIS_REG_COMMAND,1);
    assert(read_reg(&gba,XGBA_TARDIS_REG_STATUS)==0);
    require_write(&gba,XGBA_TARDIS_REG_TARGET,7);
    require_write(&gba,XGBA_TARDIS_REG_COMMAND,1);
    assert(XgbaTardisTake(&d,&req) && req.target==7 && req.generation==3);
    assert(!XgbaTardisTake(&d,&req));
    puts("TARDIS MMIO PASS: unarmed, wrong identity, bounds, not-ready, duplicate, take-once, reset and stale generation");
    return 0;
}
