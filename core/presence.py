class Presence:
    def __init__(self):
        self.last = self.greeted = -1e9
        self.count = 0
        self.present = False
        self.xy = None
    def step(self, xy, now):
        if xy is None:
            self.count = 0
            if now-self.last > 6:
                self.present = False
                self.xy = None
                return "N0 0"
            return "hold"
        if now-self.last > 6:
            self.present = False
            self.count = 0
            self.xy = None
        self.last = now
        self.count += 1
        self.xy = xy if self.xy is None else tuple(.21*a+.79*b for a,b in zip(self.xy,xy))
        if self.count < 2 and not self.present:
            return "hold"
        kind = 'T'
        if not self.present:
            self.present = True
            if now-self.greeted >= 180:
                kind = 'A'
                self.greeted = now
            else:
                kind = 'R'
        return f'{kind}{round(self.xy[0])} {round(self.xy[1])}'
