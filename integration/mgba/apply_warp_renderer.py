"""Opt-in native software-renderer single OAM visibility hook.
No emulated RAM/OAM writes, no frame postproduction. Scoped to one software
renderer and one exact sprite index; all other sprite/background processing
is unchanged. Applied to pinned mGBA working checkout alongside core patch."""
from pathlib import Path
import argparse
DECL='''/* XGBA scoped renderer-only OAM mask. Default is disabled. */
static _Thread_local struct GBAVideoRenderer* xgbaWarpRenderer;
static _Thread_local int xgbaWarpHiddenOam = -1;
bool XgbaSoftwareHideOam(struct GBAVideoRenderer* renderer, int index) {
    if (!renderer || !renderer->rendererId || renderer->rendererId(renderer) != SOFTWARE_MAGIC || index < -1 || index >= 128) return false;
    xgbaWarpRenderer = index < 0 ? NULL : renderer;
    xgbaWarpHiddenOam = index;
    struct GBAVideoSoftwareRenderer* software = (struct GBAVideoSoftwareRenderer*) renderer;
    for (int y = 0; y < GBA_VIDEO_VERTICAL_PIXELS; ++y) {
        DIRTY_SCANLINE(software, y);
    }
    return true;
}

'''
def apply(checkout):
    p=Path(checkout)/'src/gba/renderers/video-software.c';s=p.read_text()
    a='#define SOFTWARE_MAGIC 0x6E727773\n\n';b='\t\t\tif (y < sprite->y || y >= sprite->endY) {\n\t\t\t\tcontinue;\n\t\t\t}'
    if s.count(a)!=1 or s.count(b)!=1 or 'XgbaSoftwareHideOam' in s:raise ValueError('Unexpected pinned software renderer source')
    s=s.replace(a,a+DECL).replace(b,b+'\n\t\t\tif (&renderer->d == xgbaWarpRenderer && sprite->index == xgbaWarpHiddenOam) { renderer->spriteCyclesRemaining -= sprite->cycles; continue; }')
    p.write_text(s)
if __name__=='__main__':
    p=argparse.ArgumentParser();p.add_argument('checkout',type=Path);apply(p.parse_args().checkout)
