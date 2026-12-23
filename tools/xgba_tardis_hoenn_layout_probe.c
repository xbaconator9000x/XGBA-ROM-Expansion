#include "global.h"
#include "pokemon.h"
#include "pokemon_storage_system.h"
#include "constants/flags.h"
#include "constants/items.h"
#include "constants/species.h"
#include "constants/moves.h"
#include <stddef.h>
const u32 layout[] = {
 offsetof(struct SaveBlock1,playerPartyCount),offsetof(struct SaveBlock1,playerParty),sizeof(struct Pokemon),offsetof(struct SaveBlock1,flags),FLAG_SYS_POKEMON_GET,
 offsetof(struct SaveBlock1,bag),offsetof(struct Bag,items),sizeof(((struct Bag*)0)->items)/sizeof(struct ItemSlot),offsetof(struct Bag,TMsHMs),sizeof(((struct Bag*)0)->TMsHMs)/sizeof(struct ItemSlot),sizeof(struct ItemSlot),offsetof(struct ItemSlot,quantity),offsetof(struct SaveBlock2,encryptionKey),
 offsetof(struct SaveBlock2,playerName),offsetof(struct SaveBlock2,playerGender),offsetof(struct SaveBlock2,playerTrainerId),
 sizeof(struct SaveBlock1),sizeof(struct SaveBlock2),sizeof(struct PokemonStorage),SPECIES_CYNDAQUIL,MOVE_TACKLE,MOVE_LEER,ITEM_POTION,ITEM_POKE_BALL,ITEM_TM24
};
