"""Write one four-LOD character from anatomical groups sharing a painted hide."""
from fauna import (Glb, PACKAGE, assemble, bake, hierarchy, layout, lod_thresholds,
                   resolutions, skin, write_motion, write_part)


def export(creature, groups, paint, extras, minimums=None, durations=None):
    rig,animal=creature.rig,creature.animal
    folder=PACKAGE/"npc"/creature.key
    prefix=folder.relative_to(PACKAGE).as_posix()
    glb=Glb()
    glb.doc.update(nodes=hierarchy(rig),scenes=[{"nodes":[0]}],scene=0)
    skin(glb,rig)
    glb.write(folder/"creature.skel.glb")

    patches=[p for group in groups.values() for p in group]
    assert len({id(p) for p in patches})==len(patches)==len(creature.patches)
    chart=layout(patches)
    bake(folder/"hide.png",animal,patches,chart,painter=paint)
    levels=[resolutions(groups,max(1,lod),int(animal.budget*f),
                        minimums=minimums.get(lod) if minimums else None)
            for lod,f in enumerate((1,.60,.30,.13))]
    parts=[]
    offset=0
    for slot,group in groups.items():
        # All parts point into one atlas. Rebase the patch indices, retaining
        # the original texel rectangles for the side strips and end discs.
        rects={(i-offset,j):r for (i,j),r in chart.items() if offset<=i<offset+len(group)}
        name=("body" if slot=="upper" else slot)+".part.glb"
        write_part(folder/name,prefix+"/hide.ktx2",rig,lambda lod:assemble(group,rects,levels[lod]))
        parts.append(f'{slot} = "{prefix}/{name}"')
        offset+=len(group)

    actions=[("idle",54),("walk",32),("run",22),("attack",25),("attack2",30),
             ("hit",19),("die",44),(animal.special,42),*extras]
    if durations:
        actions=[(name,durations.get(name,length)) for name,length in actions]
    # Keep the original eight indices and event timings. The second idle
    # uses the same wrap mode and breathing marker with its own poses.
    # A stance on an attack also requests equipment trails from the
    # shared writer. Creatures only need the variant key for idle2.
    names=[(n,"idle" if n=="idle2" else n,length,"idle2" if n=="idle2" else None)
           for n,length in actions]
    def sample(action,t,variant):
        return creature.motion(action,t,variant or action)
    write_motion(folder,rig,names,sample,starter=True)
    (folder/"creature.cschr").write_text(
        f'skeleton = "{prefix}/creature.skel.glb"\ntimeline = "{prefix}/base.timeline.glb"\n'
        f'clips = "{prefix}/base.csclips"\n\n[lod]\n'
        f'thresholds = {lod_thresholds(prefix + "/creature.skel.glb")}\n\n[parts]\n'
        +"\n".join(parts)+"\n")
