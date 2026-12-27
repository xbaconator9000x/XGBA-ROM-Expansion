#ifndef XGBA_R51_SHARED_H
#define XGBA_R51_SHARED_H
#include <stddef.h>
#include <stdint.h>
#include <stdbool.h>
/* Standalone exact-receipt transaction; not a live emulator/route entrypoint. */
#define R51_FLASH 131072u
#define R51_LEDGER 208u
#define R51_RESULT (2u*R51_FLASH+R51_LEDGER)
bool xgba_r51_shared(unsigned step,const uint8_t *h,size_t hn,const uint8_t *f,size_t fn,
 const uint8_t *native_after,size_t an,const uint8_t *ledger,size_t ln,uint8_t *out,size_t on);
#endif
