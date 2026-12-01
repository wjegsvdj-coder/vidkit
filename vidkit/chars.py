"""Painted characters — chehra, aankh, pagdi, dhoti, dupatta, lathi. No AI images."""
from PIL import ImageDraw


def _sh(col, f):
    return tuple(int(max(0, min(255, c * f))) for c in col)


def person(d: ImageDraw.ImageDraw, x, y, h, skin=(176, 128, 92), cloth=(214, 196, 158),
           facing=1, staff=False, turban=True, beard=False):
    """y = ground (pairon ka nishan), h = total height px."""
    s = h / 100.0
    W = lambda v: v * s
    d.ellipse([x - W(26), y - W(5), x + W(26), y + W(5)], fill=(40, 34, 26))
    d.polygon([(x - W(16), y - W(46)), (x + W(16), y - W(46)), (x + W(20), y), (x - W(20), y)], fill=_sh(cloth, 0.86))
    d.line([(x, y - W(44)), (x, y - W(2))], fill=_sh(cloth, 0.7), width=max(1, int(W(1.6))))
    d.polygon([(x - W(15), y - W(78)), (x + W(15), y - W(78)), (x + W(18), y - W(44)), (x - W(18), y - W(44))], fill=cloth)
    d.line([(x - W(12), y - W(76)), (x + W(10), y - W(46))], fill=_sh(cloth, 1.22), width=max(2, int(W(4))))
    d.line([(x - W(14), y - W(74)), (x - W(22), y - W(48))], fill=_sh(skin, 0.95), width=max(2, int(W(5))))
    d.line([(x + W(14), y - W(74)), (x + W(24), y - W(52))], fill=skin, width=max(2, int(W(5))))
    d.ellipse([x - W(26), y - W(52), x - W(18), y - W(44)], fill=_sh(skin, 1.05))
    d.ellipse([x + W(20), y - W(56), x + W(28), y - W(48)], fill=_sh(skin, 1.05))
    d.rectangle([x - W(5), y - W(84), x + W(5), y - W(76)], fill=_sh(skin, 0.88))
    hx, hy, hr = x, y - W(90), W(11)
    d.ellipse([hx - hr, hy - hr * 1.15, hx + hr, hy + hr * 1.15], fill=skin)
    if turban:
        d.ellipse([hx - hr * 1.25, hy - hr * 1.55, hx + hr * 1.25, hy - hr * 0.15], fill=(196, 96, 70))
        d.arc([hx - hr * 1.25, hy - hr * 1.55, hx + hr * 1.25, hy - hr * 0.15], 200, 340,
              fill=(226, 140, 100), width=max(1, int(W(1.4))))
    else:
        d.ellipse([hx - hr * 1.1, hy - hr * 1.3, hx + hr * 1.1, hy - hr * 0.05], fill=(38, 30, 26))
    eo = W(3.4)
    for ex in (hx - eo, hx + eo):
        d.ellipse([ex - W(1.3), hy - W(1.6), ex + W(1.3), hy + W(1.0)], fill=(44, 36, 30))
        d.line([(ex - W(2.2), hy - W(3.4)), (ex + W(2.2), hy - W(3.2))], fill=(52, 40, 32), width=max(1, int(W(0.9))))
    d.line([(hx, hy - W(0.6)), (hx + facing * W(1.2), hy + W(2.4))], fill=_sh(skin, 0.8), width=max(1, int(W(0.9))))
    d.arc([hx - W(3), hy + W(2.6), hx + W(3), hy + W(6.2)], 20, 160, fill=(120, 70, 58), width=max(1, int(W(1.0))))
    if beard:
        d.arc([hx - hr * 0.9, hy + W(1), hx + hr * 0.9, hy + hr * 1.5], 0, 180, fill=(228, 226, 220), width=max(2, int(W(2.2))))
    if staff:
        sx = x + facing * W(30)
        d.line([(sx, y - W(96)), (sx + facing * W(3), y)], fill=(120, 92, 62), width=max(2, int(W(3.4))))


def child(d: ImageDraw.ImageDraw, x, y, h, skin=(190, 144, 106), frock=(224, 120, 96)):
    s = h / 100.0
    W = lambda v: v * s
    d.ellipse([x - W(20), y - W(4), x + W(20), y + W(4)], fill=(40, 34, 26))
    d.polygon([(x - W(14), y - W(52)), (x + W(14), y - W(52)), (x + W(22), y), (x - W(22), y)], fill=frock)
    d.line([(x - W(12), y - W(46)), (x - W(20), y - W(24))], fill=skin, width=max(2, int(W(4))))
    d.line([(x + W(12), y - W(46)), (x + W(20), y - W(24))], fill=skin, width=max(2, int(W(4))))
    hr = W(10)
    hx, hy = x, y - W(62)
    d.ellipse([hx - hr, hy - hr * 1.15, hx + hr, hy + hr * 1.15], fill=skin)
    d.ellipse([hx - hr * 1.15, hy - hr * 1.35, hx + hr * 1.15, hy - hr * 0.2], fill=(40, 30, 26))
    for px in (hx - hr * 1.5, hx + hr * 1.5):
        d.ellipse([px - W(3), hy - hr * 0.9, px + W(3), hy + hr * 0.5], fill=(40, 30, 26))
    for ex in (hx - W(3), hx + W(3)):
        d.ellipse([ex - W(1.2), hy - W(1.2), ex + W(1.2), hy + W(1.2)], fill=(40, 32, 26))
    d.arc([hx - W(3), hy + W(2), hx + W(3), hy + W(5.6)], 20, 160, fill=(120, 70, 58), width=max(1, int(W(1))))
