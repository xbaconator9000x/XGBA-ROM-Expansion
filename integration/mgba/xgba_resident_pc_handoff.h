#ifndef XGBA_RESIDENT_PC_HANDOFF_H
#define XGBA_RESIDENT_PC_HANDOFF_H
#include <stdbool.h>
#include <stdint.h>
#include <stddef.h>
/* Trusted paused-core handoff. No resume or guest mutation API until one
 * authoritative canonical owner is shared by both TARDIS and PC. */
enum XgbaPcState { XGBA_PC_DISABLED, XGBA_PC_IDLE, XGBA_PC_ARMED,
 XGBA_PC_READY, XGBA_PC_REFUSED, XGBA_PC_CANCELLED, XGBA_PC_SAVE_READY, XGBA_PC_RECOVERY_READY, XGBA_PC_PORTAL_READY };
struct XgbaPcEvent {
 unsigned state, route, profile;
 uint64_t generation;
 uint16_t token, magic;
};
#define XGBA_PC_SNAPSHOT_BYTES (0x40000u+0x8000u+0x20000u+240u*160u*3u)
struct XgbaVisual;
bool xgba_visual_pc_event(struct XgbaVisual *,struct XgbaPcEvent *);
bool xgba_visual_pc_snapshot(struct XgbaVisual *,const struct XgbaPcEvent *,uint8_t *,size_t);
/* Reviewed page mutation is staged on one frozen core, then resolved by
 * the trusted single canonical owner. A stage ID is one-use; an ambiguous
 * publication must remain frozen and recover, never be blindly rolled back.
 * Current visual-only manifest remains ineligible. */
bool xgba_visual_pc_stage(struct XgbaVisual *,const struct XgbaPcEvent *,const uint8_t *before,const uint8_t *after,size_t,uint64_t *stage_id);
bool xgba_visual_pc_resolve(struct XgbaVisual *,const struct XgbaPcEvent *,uint64_t stage_id,const uint8_t *before,const uint8_t *after,size_t,bool published);
/* Confirm a settled native Save only after the single owner publishes its
 * exact snapshot. No native data is written by acknowledgment. */
bool xgba_visual_pc_save_ack(struct XgbaVisual *,const struct XgbaPcEvent *,const uint8_t *,size_t);
/* Cold admission of the exact reviewed RR/Ghost selectors from one
 * recovered owner. Both cores freeze at the reviewed native field before
 * the trusted host verifies their complete paired mirrors and aliases. */
#define XGBA_PC_CART_BYTES (32u<<20)
struct XgbaVisual *xgba_resident_pc_open(const uint8_t *rr,size_t rr_n,const uint8_t *gg,size_t gg_n,
 const uint8_t *rr_flash,size_t rr_f_n,const uint8_t *gg_flash,size_t gg_f_n,
 unsigned active,char *error,size_t cap);
bool xgba_resident_pc_recovery_snapshot(struct XgbaVisual *,const struct XgbaPcEvent *,unsigned route,uint8_t *,size_t);
bool xgba_resident_pc_recovery_ack(struct XgbaVisual *,const struct XgbaPcEvent *,const uint8_t *rr,const uint8_t *gg,size_t);
/* Pure full destination byte/alias validation, not route admission. */
bool xgba_resident_pc_joint_projection(unsigned profile,const uint8_t*before,const uint8_t*after,size_t n);
/* Private portal-mode opener: exact numeric selector cartridges, ordinary
 * Pallet saves and an actual native dormant boarding sequence. Never used
 * by the public visual manifest. PORTAL_READY token is the destination route,
 * not a PC selector token. Only the trusted owner may stage and resolve. */
struct XgbaVisual *xgba_resident_pc_open_portal(const uint8_t *,size_t,const uint8_t *,size_t,
 const uint8_t *,size_t,const uint8_t *,size_t,unsigned,char *,size_t);
bool xgba_resident_pc_portal_snapshot(struct XgbaVisual *,const struct XgbaPcEvent *,unsigned,uint8_t *,size_t);
bool xgba_resident_pc_portal_stage(struct XgbaVisual *,const struct XgbaPcEvent *,
 const uint8_t *source,const uint8_t *before,const uint8_t *after,size_t,uint64_t *);
bool xgba_resident_pc_portal_resolve(struct XgbaVisual *,const struct XgbaPcEvent *,uint64_t,
 const uint8_t *source,const uint8_t *before,const uint8_t *after,size_t,bool published);
#endif
