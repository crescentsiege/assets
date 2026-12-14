"""Keep the portrait sharp when a resident shares a clothing atlas."""
from tailor import PACKAGE, assemble, bake, layout, write_part


def layers(prefix, body, slots, rig, levels, painter, fabric):
    folder = PACKAGE/prefix
    parts = []
    # The picker keeps a single mesh with the same skin and triangle
    # positions. Only the visible slots need separate atlas coordinates.
    patches = sum(slots.values(), [])
    whole = layout(patches)
    write_part(folder/"body.part.glb", f"{prefix}/{fabric}.ktx2", rig,
               lambda i: assemble(patches, whole, levels[i]))

    for texture, names in (("portrait", ("head", "hair", "hands")),
                           (fabric, ("upper", "lower", "feet"))):
        panels = [p for name in names for p in slots[name]]
        chart = layout(panels)
        bake(folder/f"{texture}.png", body, panels, chart, painter=painter)
        offset = 0
        for name in names:
            group = slots[name]
            rects = {(i-offset, j): rect for (i, j), rect in chart.items()
                     if offset <= i < offset + len(group)}
            assert all(any(id(p) in level for p in group) for level in levels), (prefix, name)
            filename = f"{prefix}/{name}.part.glb"
            write_part(PACKAGE/filename, f"{prefix}/{texture}.ktx2", rig,
                       lambda i: assemble(group, rects, levels[i]))
            parts.append(f'{name}="{filename}"\n')
            offset += len(group)
    return "".join(parts)
