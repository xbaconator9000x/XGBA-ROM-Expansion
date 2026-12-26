/* Compile-only native source ABI proof; not linked into ROM. */
#include <stddef.h>
#include "global.h"
#include "main.h"
#include "global.fieldmap.h"
#define CHECK(t, member, offset) _Static_assert(offsetof(struct t, member)==(offset),#t "." #member)
CHECK(Main,callback1,0);
CHECK(Main,callback2,4);
CHECK(PlayerAvatar,objectEventId,5);
CHECK(PlayerAvatar,gender,7);
CHECK(ObjectEvent,localId,8);
CHECK(ObjectEvent,mapNum,9);
CHECK(ObjectEvent,mapGroup,10);
CHECK(ObjectEvent,currentCoords,16);
_Static_assert(sizeof(struct ObjectEvent)==36,"object size");
_Static_assert(sizeof(struct Pokemon)==100,"party size");
CHECK(SaveBlock1,pos,0);
CHECK(SaveBlock1,location,4);
CHECK(SaveBlock1,playerPartyCount,0x34);
CHECK(SaveBlock1,playerParty,0x38);
CHECK(SaveBlock1,money,0x290);
CHECK(SaveBlock1,bagPocket_Items,0x310);
CHECK(SaveBlock1,bagPocket_KeyItems,0x3b8);
CHECK(SaveBlock1,bagPocket_PokeBalls,0x430);
CHECK(SaveBlock1,bagPocket_TMHM,0x464);
CHECK(SaveBlock1,bagPocket_Berries,0x54c);
CHECK(SaveBlock1,seen1,0x5f8);
CHECK(SaveBlock2,playerName,0);
CHECK(SaveBlock2,playerGender,8);
CHECK(SaveBlock2,playerTrainerId,0xa);
CHECK(SaveBlock2,encryptionKey,0xf20);
_Static_assert(sizeof(struct SaveBlock1)==0x3d68,"SB1 size");
_Static_assert(sizeof(struct SaveBlock2)==0xf24,"SB2 size");
