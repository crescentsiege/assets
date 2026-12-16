"""Draw one movable Night Brass edge for the fitted conversation windows."""
from night_brass import ROOT, frame


def build():
    # NQP-021 moves only img_bottom. Keep both corner ornaments on
    # this single strip so their positions follow the last answer.
    edge = frame(620, 160, True).crop((0, 116, 620, 160))
    edge.save(ROOT/'package/ui/twinlight/dialogue-edge.png')


if __name__ == '__main__':
    build()
