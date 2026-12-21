#ifndef XGBA_CREATOR_SDL_H
#define XGBA_CREATOR_SDL_H

#include <stdbool.h>

struct mCore;
bool XgbaCreatorAttach(struct mCore *core);
void XgbaCreatorDetach(struct mCore *core);

#endif
