#include "global.h"
#include "item.h"
#define P(x) unsigned layout_##x=__builtin_offsetof(struct ItemInfo,x)
P(price);P(secondaryId);P(fieldUseFunc);P(description);P(effect);P(name);P(pluralName);P(holdEffect);P(holdEffectParam);P(sortType);P(type);P(battleUsage);P(flingPower);P(iconPic);P(iconPalette);P(shopCriteriaFunc);
unsigned layout_size=sizeof(struct ItemInfo);unsigned layout_count=ITEMS_COUNT;
