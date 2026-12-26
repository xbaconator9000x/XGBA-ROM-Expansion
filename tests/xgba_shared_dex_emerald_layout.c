#include "global.h"
#include "pokemon.h"
#include "move.h"
#define P(x) unsigned layout_##x = __builtin_offsetof(struct SpeciesInfo,x)
P(speciesName);P(abilities);P(frontPic);P(backPic);P(palette);P(shinyPalette);P(iconSprite);P(frontPicFemale);P(backPicFemale);P(paletteFemale);P(shinyPaletteFemale);P(iconSpriteFemale);P(frontPicSize);P(levelUpLearnset);P(teachableLearnset);P(eggMoveLearnset);P(evolutions);P(formSpeciesIdTable);P(formChangeTable);
unsigned layout_species_size=sizeof(struct SpeciesInfo);
unsigned layout_move_size=sizeof(struct MoveInfo);
unsigned layout_ability_size=sizeof(struct AbilityInfo);
unsigned layout_evo_size=sizeof(struct Evolution);
unsigned layout_level_size=sizeof(struct LevelUpMove);
unsigned layout_num_species=NUM_SPECIES;
unsigned layout_num_moves=MOVES_COUNT_ALL;
unsigned layout_num_abilities=ABILITIES_COUNT;
