/* Linux-only host adapter for the verified compact creator bundle. */
#define _POSIX_C_SOURCE 200809L
#include "xgba_creator_sdl.h"
#include "xgba_mgba_device.h"

#include <mgba/core/core.h>
#include <mgba/internal/gba/gba.h>
#include <mgba-util/vfs.h>

#include <errno.h>
#include <limits.h>
#include <stdio.h>
#include <stdlib.h>
#include <string.h>
#include <sys/stat.h>
#include <unistd.h>

#define SECONDARY_BYTES (500u * 32u)
#define CREATOR_SLOTS 65536u
#define CREATOR_ROM_MAX (32u * 1024u * 1024u)
static const char source_id[] = "rhh-emerald-expansion-1.17.2";
extern void XgbaProviderSha256(const uint8_t *, size_t, uint8_t[32]);

struct Entry {
    uint64_t offset;
    size_t size;
    uint8_t digest[32];
};
static struct {
    int pack;
    struct Entry *entries;
    struct Entry secondary[2];
    unsigned secondary_slot[2];
    struct XgbaGbaDevice device;
} player;

static uint32_t le(const uint8_t *bytes, unsigned width)
{
    uint32_t value = 0;
    for (unsigned i = 0; i < width; ++i)
        value |= (uint32_t)bytes[i] << (i * 8u);
    return value;
}

static const struct Entry *entry(const char *id)
{
    if (strlen(id) != 13u || memcmp(id, "rhh.", 4) ||
        (id[4] != 'm' && id[4] != 's') || id[5] != '.' || memcmp(id + 10, ".00", 3))
        return NULL;
    unsigned number = 0;
    for (unsigned i = 6; i < 10; ++i) {
        unsigned digit = (unsigned char)id[i];
        if (digit >= '0' && digit <= '9') digit -= '0';
        else if (digit >= 'a' && digit <= 'f') digit = digit - 'a' + 10u;
        else return NULL;
        number = (number << 4) | digit;
    }
    if (id[4] == 's') {
        for (unsigned i = 0; i < 2u; ++i)
            if (player.secondary[i].size && number == player.secondary_slot[i]) return &player.secondary[i];
        return NULL;
    }
    return player.entries[number].size ? &player.entries[number] : NULL;
}

static bool read_range(uint8_t *dst, size_t length, uint64_t offset)
{
    while (length) {
        ssize_t got = pread(player.pack, dst, length, (off_t)offset);
        if (got < 0 && errno == EINTR) continue;
        if (got <= 0) return false;
        dst += got;
        length -= (size_t)got;
        offset += (uint64_t)got;
    }
    return true;
}

static int lookup(void *context, const char *id, uint64_t *length, uint8_t hash[32])
{
    (void)context;
    const struct Entry *r = entry(id);
    if (!r) return -1;
    *length = r->size;
    memcpy(hash, r->digest, 32);
    return 0;
}

static int read_resource(void *context, const char *id, uint8_t *dst, size_t cap, size_t *length)
{
    (void)context;
    const struct Entry *r = entry(id);
    if (!r || r->size > cap || !read_range(dst, r->size, r->offset)) return -1;
    *length = r->size;
    return 0;
}

bool XgbaCreatorAttach(struct mCore *core)
{
    const char *error = "Run this player using xgba_creator.py play BUNDLE.";
    uint8_t header[48], digest[32], bytes[XGBA_R7_MAX_GUEST_BYTES];
    struct stat pack, save;
    if (fread(header, 1, sizeof(header), stdin) != sizeof(header) ||
        (memcmp(header, "XCP1", 4) && memcmp(header, "XCP2", 4) && memcmp(header, "XCP3", 4)))
        goto fail;
    unsigned sheets = header[3] - '1', seen = 0;
    uint32_t p = le(header + 4, 4), s = le(header + 8, 4), count = le(header + 12, 4);
    if (p < 3 || s < 3 || p > INT_MAX || s > INT_MAX || p == s || count > CREATOR_SLOTS + sheets ||
        fstat((int)p, &pack) || !S_ISREG(pack.st_mode) || fstat((int)s, &save) ||
        !S_ISREG(save.st_mode) || save.st_nlink != 1 || (save.st_size != 0 && save.st_size != 131072 && save.st_size != 131088) ||
        (pack.st_dev == save.st_dev && pack.st_ino == save.st_ino))
        goto fail;
    player.pack = (int)p;
    memset(player.secondary, 0, sizeof(player.secondary));
    error = "The loaded ROM does not match this creator bundle.";
    if (core->platform(core) != mPLATFORM_GBA) goto fail;
    struct GBA *gba = core->board;
    size_t rom_size = core->romSize(core);
    if (!gba->memory.rom || !rom_size || rom_size > CREATOR_ROM_MAX ||
        rom_size != gba->pristineRomSize || rom_size > gba->memory.romSize)
        goto fail;
    XgbaProviderSha256((const uint8_t *)gba->memory.rom, rom_size, digest);
    if (memcmp(header + 16, digest, 32)) goto fail;

    error = "The sidecar changed or is invalid. Recopy the files from the same build.";
    player.entries = calloc(CREATOR_SLOTS, sizeof(*player.entries));
    if (!player.entries) goto fail;
    uint64_t offset = 0;
    for (uint32_t i = 0; i < count; ++i) {
        uint8_t row[36];
        int kind = sheets ? getc(stdin) : 0;
        if ((kind != 0 && kind != 1) || fread(row, 1, sizeof(row), stdin) != sizeof(row)) goto fail;
        unsigned layout = le(row, 2);
        struct Entry *r = &player.entries[layout];
        uint32_t length = le(row + 2, 2);
        if (kind == 1) {
            if (seen >= sheets || layout == 0 || length != SECONDARY_BYTES ||
                (seen && player.secondary_slot[0] == layout)) goto fail;
            player.secondary_slot[seen] = layout;
            r = &player.secondary[seen++];
        }
        if (r->size || !length || length > sizeof(bytes) ||
            offset + length > (uint64_t)pack.st_size || !read_range(bytes, length, offset))
            goto fail;
        XgbaProviderSha256(bytes, length, digest);
        if (memcmp(digest, row + 4, 32)) goto fail;
        r->offset = offset;
        r->size = length;
        memcpy(r->digest, row + 4, 32);
        offset += length;
    }
    if (getc(stdin) != EOF || ferror(stdin) || offset != (uint64_t)pack.st_size ||
        seen != sheets) goto fail;

    error = "The XGBA resource provider could not start.";
    struct XgbaMgbaProviderV1 host = {
        .abi_version = 1u, .struct_size = sizeof(host), .lookup = lookup, .read = read_resource,
    };
    memcpy(host.source_id, source_id, sizeof(source_id));
    memcpy(host.source_sha256, header + 16, 32);
    if (XgbaDeviceInit(&player.device, &host, 1, source_id, header + 16)) goto fail;

    error = "Could not open this bundle's creator.sav.";
    int save_fd = dup((int)s);
    if (save_fd < 0) goto fail;
    struct VFile *vf = VFileFromFD(save_fd);
    if (!vf || !core->loadSave(core, vf)) goto fail;
    gba->xgbaDevice = &player.device;
    return true;
fail:
    free(player.entries);
    player.entries = NULL;
    fprintf(stderr, "XGBA: %s\n", error);
    return false;
}

void XgbaCreatorDetach(struct mCore *core)
{
    struct GBA *gba = core->board;
    gba->xgbaDevice = NULL;
    free(player.entries);
    player.entries = NULL;
}
