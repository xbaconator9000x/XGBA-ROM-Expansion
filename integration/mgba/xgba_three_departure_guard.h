#ifndef XGBA_THREE_DEPARTURE_GUARD_H
#define XGBA_THREE_DEPARTURE_GUARD_H
#include "xgba_pc_joint_guard.h"
/* Diagnostic route registry deliberately only RR/GG/H&S. A receipt is
 * retained per dormant core, not per last hop. Selected scratch remains
 * the route that core actually departed towards. Never substitute the
 * currently active route or stale owner generation for native evidence. */
struct X3Stamp {bool frozen;unsigned world,peer;uint64_t departed_host;uint32_t scratch;uint8_t flash[32],frame[32];};
struct X3Lineage {
 unsigned active,pending,admitted;uint64_t host,owner,initial_host;
 uint8_t owner_sha[32];struct X3Stamp stamp[3];
};
static int x3_slot(unsigned route){return route==3?0:route==6?1:route==7?2:-1;}
static uint32_t x3_scratch(unsigned world,unsigned peer){return world==7?(14u|(peer<<16)):(peer|(14u<<16));}
static bool x3_initial(struct X3Lineage*l,unsigned active,uint64_t host,uint64_t owner,const uint8_t*sha){
 if(!l||x3_slot(active)<0||!host||!owner||!sha)return false;
 memset(l,0,sizeof *l);l->active=active;l->host=host;l->initial_host=host;l->owner=owner;memcpy(l->owner_sha,sha,32);return true;
}
static bool x3_register_cold(struct X3Lineage*l,unsigned target,uint32_t scratch,const uint8_t*flash,const uint8_t*frame){
 int slot=x3_slot(target);
 if(!l||slot<0||target==l->active||l->pending||l->admitted||l->host!=l->initial_host||
    l->stamp[slot].world||!flash||!frame)return false;
 unsigned x=target==3?25:target==6?20:23;
 uint32_t cold=target==7?(14u|(x<<16)):(x|(14u<<16));
 if(scratch!=cold)return false;
 struct X3Stamp*s=&l->stamp[slot];s->world=target;s->scratch=scratch;
 memcpy(s->flash,flash,32);memcpy(s->frame,frame,32);return true;
}
static bool x3_validate(struct X3Lineage*l,unsigned target,uint64_t host,uint64_t owner,const uint8_t*owner_sha,
                         uint32_t scratch,const uint8_t*flash,const uint8_t*frame,unsigned*previous){
 int slot=x3_slot(target);
 if(!l||slot<0||!previous||!owner_sha||!flash||!frame||target==l->active||l->pending||
    host!=l->host||owner!=l->owner||memcmp(owner_sha,l->owner_sha,32))return false;
 const struct X3Stamp*s=&l->stamp[slot];
 if(!s->frozen){ /* strict cold native board coordinates; no prior selected route */
  unsigned x=target==3?25:target==6?20:23;
  uint32_t cold=target==7?(14u|(x<<16)):(x|(14u<<16));
  if(s->world!=target||s->peer||s->scratch!=cold||scratch!=cold||memcmp(s->flash,flash,32)||memcmp(s->frame,frame,32))return false;*previous=0;l->admitted=target;return true;
 }
 if(s->world!=target||s->peer==target||x3_slot(s->peer)<0||s->departed_host>=host||
    s->scratch!=x3_scratch(target,s->peer)||scratch!=s->scratch||
    memcmp(s->flash,flash,32)||memcmp(s->frame,frame,32))return false;
 *previous=s->peer;l->admitted=target;return true;
}
static bool x3_publish(struct X3Lineage*l,unsigned target,uint64_t host,uint64_t owner,
                       const uint8_t*old_sha,const uint8_t*new_sha){
 if(!l||x3_slot(target)<0||target==l->active||l->pending||l->admitted!=target||!new_sha||!old_sha||
    host!=l->host||owner!=l->owner||owner==UINT64_MAX||host==UINT64_MAX||
    memcmp(old_sha,l->owner_sha,32)||!memcmp(old_sha,new_sha,32))return false;
 l->pending=target;l->admitted=0;l->owner++;memcpy(l->owner_sha,new_sha,32);return true;
}
static bool x3_freeze(struct X3Lineage*l,unsigned world,unsigned target,uint64_t host,uint32_t scratch,
                       const uint8_t*flash,const uint8_t*frame){
 int slot=x3_slot(world),dest=x3_slot(target);
 if(!l||slot<0||dest<0||world==target||l->active!=world||l->pending!=target||
    host!=l->host||scratch!=x3_scratch(world,target)||!flash||!frame||host==UINT64_MAX)return false;
 struct X3Stamp*s=&l->stamp[slot];s->frozen=true;s->world=world;s->peer=target;s->departed_host=host;s->scratch=scratch;
 memcpy(s->flash,flash,32);memcpy(s->frame,frame,32);
 memset(&l->stamp[dest],0,sizeof l->stamp[dest]);l->active=target;l->pending=0;l->host++;return true;
}
static bool x3_saved(struct X3Lineage*l,unsigned active,uint64_t host,uint64_t owner,
                     const uint8_t*old_sha,const uint8_t*new_sha){
 if(!l||l->pending||l->active!=active||l->host!=host||l->owner!=owner||owner==UINT64_MAX||
    !old_sha||!new_sha||memcmp(l->owner_sha,old_sha,32)||!memcmp(old_sha,new_sha,32))return false;
 l->owner++;l->admitted=0;memcpy(l->owner_sha,new_sha,32);return true;
}
#endif
