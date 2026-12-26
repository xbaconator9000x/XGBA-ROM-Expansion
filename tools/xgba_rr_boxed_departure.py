"""Exact settled boxed RR -> Ghost transfer pair; no arbitrary records or repairs."""
from xgba_foreign_rowlet_pc import *
from xgba_rr_boxed_save_guard import require_boxed_departure

def stage_pair(prior,source,destination,origin_rom,rr_rom):
    require_boxed_departure(rr_rom,source)
    check(digest(source)==R75_MOVE,'requires exact settled native source')
    target,custody=project_origin_box(prior,source,destination,origin_rom,rr_rom)
    _,sections,contents=storage(source,RR_LAYOUT)
    off=BOX_START+RR_BOX_WIDTH*custody['slot']
    check(contents[off:off+RR_BOX_WIDTH]==bytes.fromhex(custody['rr_box_record']),'source slot drift')
    raw=bytearray(source);physical=sections[5]+off
    raw[physical:physical+RR_BOX_WIDTH]=bytes(RR_BOX_WIDTH)
    put16(raw,sections[5]+0xff6,checksum(raw[sections[5]:sections[5]+RR_LAYOUT[5][1]]))
    require_boxed_departure(rr_rom,raw)
    check(storage(raw,RR_LAYOUT)[2]==contents[:off]+bytes(RR_BOX_WIDTH)+contents[off+RR_BOX_WIDTH:],'unrelated PC mutation')
    check(partida(raw,RR_LAYOUT)==partida(source,RR_LAYOUT),'source party mutation')
    return bytes(raw),target,{**custody,'active_world':'ghost-grey','source_slot_cleared':True}
