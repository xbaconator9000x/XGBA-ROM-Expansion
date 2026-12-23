#ifndef XGBA_ANDROID_ROUTE_PROBE_H
#define XGBA_ANDROID_ROUTE_PROBE_H
#include <stddef.h>
#include <stdint.h>
#define TARDIS_LCD_PIXELS (240u*160u)
/* Synchronous; no Android or JNI dependency. Both ROMs must match the
 * generated identity manifest. Sidecar is a local bounded sparse file. */
int XgbaAndroidRouteProbe(const uint8_t *a,size_t an,const uint8_t *b,size_t bn,
                          const char *sidecar,uint32_t *source_rgba,
                          uint32_t *dest_rgba,char *error,size_t error_cap);
#endif
