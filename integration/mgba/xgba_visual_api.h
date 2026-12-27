#ifndef XGBA_VISUAL_API_H
#define XGBA_VISUAL_API_H
#include <stdbool.h>
#include <stddef.h>
#include <stdint.h>
#include "xgba_resident_pc_handoff.h"
/* Single lifecycle, same worker thread. Index order H&S, FR, EE, GG, UB, OD.
 * Exact visual-only R83 proof topology. No shared inventory or party. */
struct XgbaVisual;
size_t xgba_visual_input_size(unsigned index,bool save);
bool xgba_visual_verify_input(unsigned index,bool save,const char *path);
struct XgbaVisual *xgba_visual_open(const char *const roms[6],const char *const saves[6],char *error,size_t cap);
/* Returns actual route ID; ARGB output contains 240*160 pixels. Error seals session. */
int xgba_visual_step(struct XgbaVisual*,unsigned keys,unsigned frames,uint32_t*,char*,size_t);
void xgba_visual_close(struct XgbaVisual*);
#endif
