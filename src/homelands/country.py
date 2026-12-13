"""Road surveys for the country beyond the nation capitals, in metres."""
import numpy as np

SIDE = 1152
ROADS = {
    "stillmere": [(145,119), (173,134), (221,176), (318,219), (362,300),
                  (471,361), (518,492), (610,554), (715,584), (808,697),
                  (864,814), (996,861), (1064,995)],
    "embercut": [(145, 116), (174, 132), (231, 158), (321, 188), (384, 250),
                 (505, 322), (562, 426), (680, 476), (745, 608), (858, 696),
                 (896, 823), (1004, 922), (1081, 995)],
}


def width(town):
    return SIDE if town in ROADS else 192


def trail_distance(town, x, z):
    road = ROADS[town]
    dist = np.full(np.broadcast(x, z).shape, np.inf)
    for (a, b), (c, d) in zip(road, road[1:]):
        dx, dz = c - a, d - b
        t = np.clip(((x-a)*dx + (z-b)*dz) / (dx*dx + dz*dz), 0, 1)
        dist = np.minimum(dist, np.hypot(x-a-dx*t, z-b-dz*t))
    return dist


def blend(x, z):
    t = np.clip((np.maximum(x, z)-158)/34, 0, 1)
    return t*t*(3-2*t)


def relief(town, x, z):
    # Alternating benches rise from a broad, dry wash. Fans and cross cuts
    # break the mesas away from the maintained caravan track.
    route = trail_distance(town, x, z)
    if town == "stillmere":
        strand = lake_distance(x, z)
        terraces = np.clip((strand+5)/38, 0, 1)
        ridges = 4*np.sin(x/72)*np.sin(z/107) + 3*np.cos((x+z)/62)
        return (3 + 8*terraces + (2+terraces)*terraces +
                ridges*terraces*np.clip((route-8)/25, 0, 1))
    wash = z - (.80*x + 22 + 34*np.sin(x/96))
    fans = 3*np.sin(x/77)*np.cos(z/63) + 1.4*np.sin((x-z)/39)
    cliffs = np.clip((np.abs(wash)-54-15*np.sin(x/87))/52, 0, 1)
    return 10 + .006*x + .002*z + fans + (12*cliffs + 4*cliffs**4)*np.clip((route-12)/28, 0, 1)


LAKES = [(420, 522, 104, 48), (746, 758, 75, 88)]


def lake_distance(x, z):
    return np.minimum.reduce([(np.hypot((x-a)/w, (z-b)/h)-1)*min(w,h)
                              for a,b,w,h in LAKES])


def cover(town, x, z):
    track = trail_distance(town, x, z)
    trail = np.clip((5-track)/2, 0, 1)
    if town == "stillmere":
        shore = lake_distance(x, z)
        gravel = np.minimum(np.clip((9-shore)/5, 0, 1), np.clip((track-9)/4, 0, 1))
        roots = .5 + .28*np.sin(x/35) + .22*np.cos((x-z)/51)
        stone = np.minimum.reduce((np.clip((roots-.78)/.15, 0, 1),
                                   np.clip((shore-18)/8, 0, 1), np.clip((track-9)/4, 0, 1)))
        return np.stack((1-np.maximum.reduce((trail, gravel, stone)), trail, gravel, stone), axis=-1)
    drainage = np.abs(z-(.80*x + 22 + 34*np.sin(x/96)))
    gravel = np.minimum(np.clip((24-drainage)/6, 0, 1), np.clip((track-9)/4, 0, 1))
    stone = np.minimum(np.clip((drainage-75)/11, 0, 1), np.clip((track-9)/4, 0, 1))
    return np.stack((1-np.maximum.reduce((trail, gravel, stone)), trail, gravel, stone), axis=-1)
