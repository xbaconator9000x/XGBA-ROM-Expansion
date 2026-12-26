#ifndef XGBA_BUNDLECHECK_H
#define XGBA_BUNDLECHECK_H
#include <stddef.h>
#include <stdint.h>
/* R77 exact resident mixed topology only. A successful check does not
 * authorise gameplay, prove compatibility with arbitrary saves, or arm MMIO. */
enum { XGBA_BUNDLE_WORLD_COUNT=7, XGBA_BUNDLE_FLASH_BYTES=131072 };
struct XgbaBundleProfile { unsigned slot; const char *name; size_t rom_size; const char *rom_sha, *flash_sha; };
const struct XgbaBundleProfile *xgba_bundle_profile(unsigned slot);
/* 0 success, -1 invalid parameters, -2 file/size errors, -3 SHA mismatch.
 * File is opened read only and read into a private temporary buffer. */
int xgba_bundle_check_file(const char *path, size_t size, const char *sha);
int xgba_bundle_check_slot(unsigned slot, const char *rom_path, const char *flash_path);
/* Accept all seven exact pairs only. Returns 0 if all matched; errors identify
 * offending slot via failed_slot (0 for malformed arrays). No paths written. */
int xgba_bundle_check_all(const char *const roms[7], const char *const saves[7], unsigned *failed_slot);
#endif
