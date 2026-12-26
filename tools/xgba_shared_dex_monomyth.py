"""Extract exact Monomyth 1.2 species resources, without destination bindings."""
import struct

from xgba_foreign_rr_battle_diagnostic import MONO_SHA, mono_pages, smol_stream
from xgba_foreign_ghost_rowlet_pages import check, digest, lz_page

ORIGIN = 'monomyth.1.2'
BASE = 0x08000000
MISSING = (402, 403)
PLACEHOLDER = bytes.fromhex('acacacff00000000000000')


def _row(rom, table, index, size):
    start = table + index * size
    check(0 <= start <= len(rom) - size, 'Monomyth registry out of bounds')
    return rom[start:start + size]


def _named(name):
    return name[0] not in (0, 255) and 255 in name


def _learnset(rom, native):
    ptr, = struct.unpack('<I', _row(rom, 0x506630, native, 4))
    off = ptr - BASE
    check(0 <= off <= len(rom) - 4 and off % 2 == 0, 'Monomyth learnset pointer')
    levels = []
    for n in range(128):
        move, level = struct.unpack('<HH', _row(rom, off, n, 4))
        if move == 0xffff:
            return levels, ptr
        check(1 <= move <= 679 and 0 <= level <= 100, 'Monomyth learnset row')
        levels.append(dict(level=level, native_move_id=move, move_ref=f'{ORIGIN}.move.{move:04x}'))
    raise ValueError('unterminated Monomyth learnset')


def extract(rom, packed):
    check(len(rom) == 1 << 25 and digest(rom) == MONO_SHA, 'exact Monomyth 1.2 donor required')
    pages, excluded, moveids, abilityids, animated = {}, {}, set(), set(), []
    count = learned = 0
    for i in range(1, 405):
        name = _row(rom, 0x4e8b98, i, 11)
        if i in MISSING:
            check(name == PLACEHOLDER, 'Monomyth placeholder drift')
            excluded[str(i)] = 'native ellipsis placeholder'
            continue
        stats = _row(rom, 0x4f6da0, i, 24)
        check(_named(name) and name != PLACEHOLDER and all(stats[:6]), f'invalid Monomyth species {i}')
        cid = f'{ORIGIN}.species.{i:04x}'
        graphics = {}
        for tag, table in (('front', 0x49f6f4), ('back', 0x487408)):
            ptr, _, native_tag = struct.unpack('<IHH', _row(rom, table, i, 8))
            check(native_tag == i, f'Monomyth {tag} tag mismatch for {i}')
            page, size = smol_stream(rom, ptr)
            key = tag + '.smol'
            pages[cid + '.' + key] = page
            graphics[key] = dict(address=ptr, bytes=size, stored_bytes=len(page), tag=native_tag,
                                 encoding='smol', sha256=digest(page))
        if any(g['bytes'] > 2048 for g in graphics.values()):
            animated.append(i)
        for tag, table, expected in (('normal', 0x4880b0, i), ('shiny', 0x488d60, 5000+i)):
            ptr, native_tag, _ = struct.unpack('<IHH', _row(rom, table, i, 8))
            check(native_tag == expected, f'Monomyth {tag} tag mismatch for {i}')
            key = tag + '.palette'
            page = lz_page(rom, ptr, 32)
            pages[cid + '.' + key] = page
            graphics[key] = dict(address=ptr, bytes=32, tag=native_tag, sha256=digest(page))
        levels, ptr = _learnset(rom, i)
        abilities = sorted(set(stats[20:23]) - {0})
        moveids.update(row['native_move_id'] for row in levels)
        abilityids.update(abilities)
        pages[cid + '.definition.json'] = packed(dict(
            canonical_id=cid, origin=dict(id=ORIGIN, sha256=MONO_SHA), native_species_id=i,
            form='native-base', name_raw=name.hex(), base_stats_raw=stats.hex(),
            types_native=list(stats[6:8]), abilities_native=list(stats[20:23]),
            ability_refs=[f'{ORIGIN}.ability.{a:04x}' for a in abilities],
            learnset_pointer=ptr, learnset=levels, graphics=graphics,
            evolutions=None, teachable_moves=None, egg_moves=None, national_dex_native=None,
            mechanics='origin-native-unmapped'))
        count += 1
        learned += len(levels)
    for i in sorted(moveids):
        name = _row(rom, 0x4e9cff, i, 13)
        check(_named(name), f'invalid Monomyth move name {i}')
        raw = _row(rom, 0x4f17c4, i, 16)
        pages[f'{ORIGIN}.move.{i:04x}'] = packed(dict(origin=ORIGIN, native_id=i,
            name_raw=name.hex(), record_raw=raw.hex(), execution='origin-native-unmapped'))
    for i in sorted(abilityids):
        name = _row(rom, 0x4ee5df, i, 13)
        check(i <= 211 and _named(name), f'invalid Monomyth ability name {i}')
        pages[f'{ORIGIN}.ability.{i:04x}'] = packed(dict(origin=ORIGIN, native_id=i,
            name_raw=name.hex(), execution='origin-native-unmapped'))
    # The existing RR showcase can read this same catalogue. Identical payloads
    # share physical extents in the shared store; legacy keys are not a second dex.
    for key, page in mono_pages(rom).items():
        check(key not in pages or pages[key] == page, f'legacy Monomyth page drift: {key}')
        pages[key] = page
    from xgba_shared_dex_icons import attach_monomyth_icon_palettes
    icons=attach_monomyth_icon_palettes(rom,pages,packed)
    return pages, dict(origin=ORIGIN, sha256=MONO_SHA, species=count, forms=0, excluded=excluded,
                       move_refs=len(moveids), ability_refs=len(abilityids), levelup_entries=learned,
                       evolution_edges=None, unresolved_evolution_targets=None,
                       multi_page_graphics_species=animated, runtime_bindings=0,
                       unresolved=['evolution', 'teachable', 'egg', 'national-index', 'form-links'],**icons)
