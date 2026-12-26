import cv2, numpy as np

class AutoCapture:
    """Latar kosong direkam sekali; pakaian = piksel yang berbeda dari latar."""
    HOLD = 0.6     # detik diam sebelum difoto
    GERAK = 7      # makin besar, makin toleran terhadap goyangan
    BEDA = 30      # beda piksel dari latar yang dianggap objek
    JAUH = 0.15    # porsi layar di bawah ini = terlalu jauh
    DEKAT = 0.70   # porsi layar di atas ini = terlalu dekat

    def __init__(self):
        self.bg = self.prev = self.since = self.shot = None
        self.armed, self.empty, self.status = True, 0, "REKAM LATAR"

    def set_background(self, frame):
        self.bg = self._small(frame)
        self.since, self.armed, self.shot = None, True, None

    def _small(self, f):
        return cv2.GaussianBlur(cv2.resize(f, (160, 120)), (5, 5), 0).astype(np.int16)

    def update(self, frame, now):
        if self.bg is None: return self.status
        s = self._small(frame)
        fg = np.abs(s - self.bg).max(axis=2) > self.BEDA
        moving = self.prev is None or np.abs(s - self.prev).mean() > self.GERAK
        self.prev = s
        area = fg.mean()
        sides = sum(e.mean() > .5 for e in (fg[:6], fg[-6:], fg[:, :6], fg[:, -6:]))
        if area < .03:
            self.status, self.since = "TUNJUKKAN PAKAIAN", None
            self.empty += 1
            if self.empty > 5: self.armed = True
            return self.status
        self.empty = 0
        if area > self.DEKAT or (area > .4 and sides >= 3):
            self.status, self.since = "TERLALU DEKAT", None
        elif area < self.JAUH:
            self.status, self.since = "TERLALU JAUH", None
        elif not self.armed:
            self.status = "SINGKIRKAN PAKAIAN"
        elif moving or self.since is None:
            self.status, self.since = "TAHAN DIAM", now
        elif now - self.since >= self.HOLD:
            self.shot, self.armed, self.status = frame.copy(), False, "SINGKIRKAN PAKAIAN"
        else:
            self.status = "TAHAN DIAM"
        return self.status