"""Bellrest’s route signs on cloth, wood and stone."""


def waxwing(d):
    # Bellrest's west tower panel and the two-lamp pennants share this cloth.
    # Broad upper wings should read from the road, with eyespots up close.
    silk, trim, ink = "#fff1bd", "#ffbf4b", "#12345a"
    for side in (-1,1):
        def at(x,y):
            return 128+side*x, y

        def wing(points, colour):
            d.polygon([at(x,y) for x,y in points], colour)

        wing([(2,133),(72,120),(80,151),(63,166),(37,169),(26,189),(10,157)],trim)
        wing([(11,137),(58,136),(41,147),(29,165)],silk)
        wing([(0,114),(48,87),(101,73),(94,109),(81,125),(59,133),(7,139)],silk)
        wing([(21,121),(79,92),(52,118)],trim)
        x,y = at(68,109)
        d.ellipse((x-13,y-8,x+13,y+8),ink)
        d.ellipse((x-5,y-3,x+5,y+3),silk)
        d.line([at(0,107),at(12,88),at(30,79)],silk,5)
    d.ellipse((118,94,138,111),silk)
    d.polygon([(128,103),(141,122),(128,174),(115,122)],silk)
    for y in (43,213):
        d.polygon([(128,y-13),(144,y),(128,y+13),(112,y)],trim)


def star(d):
    d.polygon([(128,34),(164,112),(208,128),(166,146),(128,220),(90,146),(48,128),(92,110)],"#ffdd7b")
    d.polygon([(128,77),(149,128),(128,179),(107,128)],"#ffeac1")


def bound_reeds(brush):
    """The five white heads on Sen’s sign and on the road from Pella."""
    for x, y in [(137, 164), (375, 164), (190, 120), (322, 120), (256, 87)]:
        stem = [(256+(x-256)//7, 399), ((x+256)//2, 296), (x, y+87)]
        brush.line(stem, '#442415', 25)
        brush.line(stem, '#ffcd60', 15)
        brush.ellipse((x-28,y,x+28,y+129), '#fff6be', '#352723', 6)
        brush.ellipse((x-16,y+11,x+5,y+95), '#ffffff')
        brush.arc((x-18,y+11,x+18,y+115), -20, 92, '#e2a445', 9)
    knot = [(195, 306), (253, 330), (317, 306)]
    brush.line(knot, '#401e21', 49, joint='curve')
    brush.line(knot, '#f35129', 33, joint='curve')
    brush.line([(195, 296), (253, 320), (317, 296)], '#ffc05e', 8)
