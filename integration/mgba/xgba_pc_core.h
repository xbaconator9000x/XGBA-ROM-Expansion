#ifndef XGBA_PC_CORE_H
#define XGBA_PC_CORE_H
#include <stdbool.h>
#include <stddef.h>
#include <stdint.h>
struct XgbaPcCore;
/* Desktop trusted-host ABI. Exact reviewed selector cartridges only.
 * Native cores retain their own RAM and LCD; all calls serialize on owner thread. */
struct XgbaPcCore *xgba_pc_core_open(const uint8_t *,size_t,const uint8_t *,size_t);
void xgba_pc_core_close(struct XgbaPcCore *);
bool xgba_pc_core_frame(struct XgbaPcCore *,unsigned);
bool xgba_pc_core_read(struct XgbaPcCore *,uint32_t,uint8_t *,size_t);
bool xgba_pc_core_compare_byte(struct XgbaPcCore *,uint32_t,uint8_t,uint8_t);
bool xgba_pc_core_flash(struct XgbaPcCore *,uint8_t *,size_t);
bool xgba_pc_core_restore(struct XgbaPcCore *,const uint8_t *,size_t);
bool xgba_pc_core_rgb(struct XgbaPcCore *,uint8_t *,size_t);
#endif
