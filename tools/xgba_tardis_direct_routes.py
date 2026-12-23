"""One route ID per campaign; all other destinations reachable from any TARDIS."""
CAMPAIGNS={1:('firered','Past: Kanto'),2:('emerald','Past: Hoenn'),3:('ghost-grey','Future: Kanto'),4:('unbound','Dimension: Borrius'),5:('odyssey','Dimension: Talrega'),6:('radical-red','Dimension: Kanto'),7:('heart-soul','Home: Johto')}
def choices(current):
    if current not in CAMPAIGNS:raise ValueError('Unknown current campaign')
    return tuple((i,label) for i,(_,label) in CAMPAIGNS.items() if i!=current)
def ready_mask(current,reviewed):
    allowed={i for i,_ in choices(current)}
    if any(i not in CAMPAIGNS for i in reviewed):raise ValueError('Unknown reviewed campaign')
    return sum(1<<i for i in allowed.intersection(reviewed))
