"""Read exact Radical Red 4.1 origin resources, not destination mappings."""
import struct
from xgba_foreign_ghost_rowlet_pages import check, digest, lz_page
from xgba_tardis_rr_party_witness import RR_SHA

ORIGIN = 'radical-red.4.1'
LIMIT = 1375
TABLES = (('front', 0x17fa1c4), ('back', 0x17b6dc4),
          ('normal', 0x1811208), ('shiny', 0x181edc8))


def row(rom, base, i, size):
    start = base + i * size
    check(0 <= start <= len(rom) - size, 'RR table row outside donor')
    return rom[start:start + size]


def name_ok(name):
    return name[0] not in (0, 0xac, 255) and 255 in name


def learnset(rom, index):
    ptr, = struct.unpack('<I', row(rom, 0x180175c, index, 4))
    check(0x08000000 <= ptr < 0x0a000000, 'RR learnset pointer')
    levels = []
    for n in range(256):
        move, level = struct.unpack('<HB', row(rom, ptr - 0x08000000, n, 3))
        if (move, level) == (0, 255):
            return levels, ptr
        check(0 < move < 2048 and level <= 100, 'RR learnset entry')
        levels.append(dict(level=level, native_move_id=move, move_ref=f'{ORIGIN}.move.{move:04x}'))
    raise ValueError('unterminated RR learnset')


def extract(rom, packed):
    check(len(rom) == 1 << 25 and digest(rom) == RR_SHA, 'exact Radical Red 4.1 donor required')
    pages, excluded, moveids, abilityids = {}, {}, set(), set()
    count = total = 0
    for i in range(1, LIMIT + 1):
        name = row(rom, 0x14042cc, i, 11)
        stats = row(rom, 0x17b98ec, i, 28)
        if not any(stats[:6]):
            excluded[str(i)] = 'empty native base stats'
            continue
        check(all(stats[:6]) and name_ok(name), f'invalid RR species {i}')
        cid = f'{ORIGIN}.species.{i:04x}'
        graphics = {}
        for kind, table in TABLES:
            ptr, a, b = struct.unpack('<IHH', row(rom, table, i, 8))
            sprite = kind in ('front', 'back')
            tag = b if sprite else a
            alias = 201 if not sprite and 413 <= i <= 439 else 109 if kind != 'front' and i == 1214 else i - 4 if 1372 <= i <= 1374 else i
            expected = alias + (1381 if kind == 'shiny' else 0)
            check(tag == expected and (a == 2048 if sprite else b == 0), f'RR graphics registry {i} {kind}: {a} {b}')
            key = kind + ('.tiles' if sprite else '.palette')
            offset = ptr - 0x08000000
            check(0 <= offset <= len(rom) - 4, 'RR graphics address')
            size = int.from_bytes(rom[offset+1:offset+4], 'little')
            check(size in ((2048,8192) if sprite else (32,128)), 'RR graphics geometry')
            page = lz_page(rom, ptr, size)
            pages[cid + '.' + key] = page
            graphics[key] = dict(address=ptr, bytes=size, tag=tag, sha256=digest(page))
        levels, ptr = learnset(rom, i)
        native = [stats[k] for k in (22, 23, 26)]
        abilities = sorted(set(native) - {0})
        abilityids.update(abilities)
        moveids.update(m['native_move_id'] for m in levels)
        pages[cid + '.definition.json'] = packed(dict(
            canonical_id=cid, origin=dict(id=ORIGIN, sha256=RR_SHA), native_species_id=i,
            form='native-base', name_raw=name.hex(), base_stats_raw=stats.hex(),
            types_native=list(stats[6:8]), abilities_native=native,
            ability_refs=[f'{ORIGIN}.ability.{a:04x}' for a in abilities],
            learnset_pointer=ptr, learnset=levels, graphics=graphics,
            evolutions=None, teachable_moves=None, egg_moves=None, national_dex_native=None,
            mechanics='origin-native-unmapped'))
        count += 1
        total += len(levels)
    for i in sorted(moveids):
        name = row(rom, 0x10eeedc, i, 17)
        short = row(rom, 0x10f3188, i, 13)
        raw = row(rom, 0x11521d0, i, 12)
        check(name_ok(name) and name_ok(short), f'RR move name {i}')
        pages[f'{ORIGIN}.move.{i:04x}'] = packed(dict(origin=ORIGIN, native_id=i,
            name_raw=name.hex(), short_name_raw=short.hex(), record_raw=raw.hex(), execution='origin-native-unmapped'))
    for i in sorted(abilityids):
        name = row(rom, 0x10e32c0, i, 17)
        check(name_ok(name), f'RR ability name {i}')
        pages[f'{ORIGIN}.ability.{i:04x}'] = packed(dict(origin=ORIGIN, native_id=i,
            name_raw=name.hex(), execution='origin-native-unmapped'))
    from xgba_shared_dex_icons import attach_icons
    icons=attach_icons(rom,ORIGIN,pages,packed)
    return pages, dict(origin=ORIGIN, sha256=RR_SHA, species=count, forms=0, excluded=excluded,
        move_refs=len(moveids), ability_refs=len(abilityids), levelup_entries=total,
        evolution_edges=None, unresolved_evolution_targets=None, runtime_bindings=0,
        unresolved=['evolution', 'teachable', 'egg', 'national-index', 'form-links'],**icons)
