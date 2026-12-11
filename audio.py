"""
AudioManager: Alle Sounds werden beim Start im Code erzeugt (keine Audiodateien).

Bausteine der Klangerzeugung (mit numpy, ein Sound ist ein Array von Zahlen
zwischen -1 und 1, 22050 Werte pro Sekunde):
    sine()        – reiner Ton (Sinuswelle), auch mit gleitender Tonhöhe
    band_noise()  – Rauschen, bei dem nur bestimmte Frequenzen übrig bleiben
                    (z. B. tief = Wind, hoch = Regen). Gefiltert wird mit der
                    Fourier-Transformation (FFT). Praktisch: Das Ergebnis ist
                    automatisch nahtlos wiederholbar -> perfekte Ambient-Loops.
    decay()       – Lautstärke-Hüllkurve: laut anfangen, dann ausklingen

Benutzung im restlichen Spiel (ein zentrales Audio-Objekt für alles):
    import audio
    audio.play("pickup")            # Effekt abspielen
    audio.play_ambient("desert")    # Umgebungsgeräusch als Endlosschleife
    audio.toggle_mute()             # Taste M

Fehlt das Audiogerät, läuft das Spiel einfach stumm weiter.
"""
import numpy as np
import pygame

SAMPLE_RATE = 22050


# ===========================================================================
# Klang-Bausteine
# ===========================================================================
def _samples(seconds):
    return int(SAMPLE_RATE * seconds)


def _time(seconds):
    return np.arange(_samples(seconds)) / SAMPLE_RATE


def sine(freq_start, seconds, freq_end=None):
    """Sinuston. Mit freq_end gleitet die Tonhöhe (z. B. für "Sprung")."""
    n = _samples(seconds)
    freq = np.linspace(freq_start, freq_end if freq_end else freq_start, n)
    phase = 2 * np.pi * np.cumsum(freq) / SAMPLE_RATE
    return np.sin(phase)


def square(freq_start, seconds, freq_end=None):
    """Rechteckwelle (klingt "brummig", gut für Fehler-Töne)."""
    return np.sign(sine(freq_start, seconds, freq_end))


def band_noise(seconds, low, high, seed=0):
    """Rauschen, das nur Frequenzen zwischen low und high Hz enthält."""
    n = _samples(seconds)
    white = np.random.default_rng(seed).uniform(-1, 1, n)
    spectrum = np.fft.rfft(white)
    freqs = np.fft.rfftfreq(n, 1 / SAMPLE_RATE)
    spectrum[(freqs < low) | (freqs > high)] = 0
    result = np.fft.irfft(spectrum, n)
    return result / (np.max(np.abs(result)) + 1e-9)


def decay(n, speed):
    """Hüllkurve: startet bei 1 und klingt exponentiell ab (speed = wie schnell)."""
    return np.exp(-np.arange(n) / SAMPLE_RATE * speed)


def fade(n, fade_in=0.01, fade_out=0.05):
    """Weiches Ein- und Ausblenden (verhindert Knackser)."""
    env = np.ones(n)
    a, b = min(n, _samples(fade_in)), min(n, _samples(fade_out))
    if a:
        env[:a] = np.linspace(0, 1, a)
    if b:
        env[-b:] = np.minimum(env[-b:], np.linspace(1, 0, b))
    return env


def bell(freq, seconds, speed=8.0):
    """Glocken-/Xylophon-Ton: Grundton + Oberton, klingt ab."""
    tone = sine(freq, seconds) + 0.35 * sine(freq * 2.01, seconds) + 0.15 * sine(freq * 3.0,
                                                                                 seconds)
    return tone * decay(len(tone), speed) * fade(len(tone), 0.003, 0.02)


def place(target, sound, start_seconds, volume=1.0):
    """Mischt einen kurzen Sound an eine Stelle in einen längeren (mit Umbruch am Ende)."""
    start = _samples(start_seconds) % len(target)
    end = start + len(sound)
    if end <= len(target):
        target[start:end] += sound * volume
    else:   # über das Ende hinaus -> am Anfang weiter (für nahtlose Loops)
        first = len(target) - start
        target[start:] += sound[:first] * volume
        target[:end - len(target)] += sound[first:] * volume


def concat(*parts):
    return np.concatenate(parts)


def silence(seconds):
    return np.zeros(_samples(seconds))


# ===========================================================================
# Effekte
# ===========================================================================
def _effects():
    """Erzeugt alle kurzen Geräusche. Rückgabe: dict Name -> numpy-Array."""
    fx = {}
    n = _samples
    fx["step_sand"] = band_noise(0.07, 250, 1400, 1) * decay(n(0.07), 45) * 0.35
    fx["step_metal"] = (band_noise(0.08, 1200, 5000, 2) * 0.4 + sine(1900, 0.08) * 0.25) \
        * decay(n(0.08), 55) * 0.4
    fx["step_wood"] = (band_noise(0.08, 150, 900, 3) + sine(210, 0.08) * 0.6) \
        * decay(n(0.08), 40) * 0.35
    squish = band_noise(0.14, 80, 700, 4) * (0.6 + 0.4 * sine(38, 0.14))
    fx["step_squish"] = squish * decay(n(0.14), 22) * 0.45
    fx["jump"] = sine(220, 0.13, 560) * decay(n(0.13), 14) * 0.22
    fx["land"] = band_noise(0.12, 40, 350, 5) * decay(n(0.12), 35) * 0.6
    fx["pickup"] = concat(bell(660, 0.09, 20), bell(880, 0.09, 20), bell(1320, 0.25)) * 0.35
    fx["interact"] = concat(band_noise(0.012, 2000, 8000, 6), silence(0.005),
                            sine(1250, 0.03) * decay(n(0.03), 90)) * 0.3
    slide = band_noise(0.55, 300, 2500, 7) * np.sin(np.linspace(0, np.pi, n(0.55)))
    clunk = (sine(80, 0.25) + band_noise(0.25, 40, 400, 8)) * decay(n(0.25), 18)
    door = concat(slide * 0.35, clunk * 0.7)
    fx["door"] = door * fade(len(door), 0.01, 0.05)
    hum = sine(70, 1.6, 150) * 0.5 + band_noise(1.6, 200, 900, 9) * 0.25
    fx["elevator"] = hum * fade(n(1.6), 0.2, 0.5) * 0.5
    spin = sine(25, 2.5, 115) + 0.5 * sine(50, 2.5, 230) + band_noise(2.5, 100, 1200, 10) * 0.4
    fx["generator"] = spin * np.linspace(0.2, 1, n(2.5)) * fade(n(2.5), 0.05, 0.6) * 0.4
    notes = [523, 659, 784, 1047]
    solved = silence(0.75)
    for i, freq in enumerate(notes):
        place(solved, bell(freq, 0.4, 7), i * 0.1, 0.35)
    fx["solved"] = solved
    fx["wrong"] = square(220, 0.35, 140) * decay(n(0.35), 6) * 0.18
    fx["inventory"] = concat(band_noise(0.05, 2500, 7000, 11) * decay(n(0.05), 50),
                             band_noise(0.06, 2000, 6000, 12) * decay(n(0.06), 40)) * 0.25
    fx["menu_move"] = sine(880, 0.035) * decay(n(0.035), 80) * 0.2
    fx["menu_select"] = concat(bell(660, 0.06, 40), bell(990, 0.18, 18)) * 0.3
    whoosh = band_noise(1.2, 150, 3000, 13) * np.sin(np.linspace(0, np.pi, n(1.2))) ** 2
    boom = sine(55, 1.2, 35) * decay(n(1.2), 3)
    fx["level_change"] = (whoosh * 0.35 + boom * 0.5) * fade(n(1.2), 0.02, 0.2)
    rumble = band_noise(3.5, 25, 220, 14) * decay(n(3.5), 1.2)
    crack = band_noise(3.5, 200, 4000, 15) * decay(n(3.5), 12)
    fx["thunder"] = (rumble * 0.8 + crack * 0.35) * fade(n(3.5), 0.005, 0.5)
    siren_freq = 750 + 150 * np.sin(2 * np.pi * 5 * _time(1.0))
    siren = np.sin(2 * np.pi * np.cumsum(siren_freq) / SAMPLE_RATE)
    fx["caught"] = siren * fade(n(1.0), 0.01, 0.3) * 0.22
    fx["zap"] = (sine(1600, 0.28, 180) * 0.5 + band_noise(0.28, 1000, 6000, 16) * 0.3) \
        * decay(n(0.28), 9) * 0.35
    fx["fall"] = sine(900, 0.7, 180) * fade(n(0.7), 0.01, 0.2) * 0.2
    fx["drip"] = sine(1300, 0.09, 650) * decay(n(0.09), 45) * 0.25
    fx["spark"] = band_noise(0.12, 3000, 9000, 17) * decay(n(0.12), 30) * \
        (np.random.default_rng(18).random(n(0.12)) > 0.6) * 0.5
    scribble = band_noise(0.5, 1500, 4500, 19) * (0.5 + 0.5 * np.sign(sine(14, 0.5)))
    fx["journal"] = scribble * fade(n(0.5), 0.02, 0.1) * 0.18
    fx["static"] = band_noise(0.4, 500, 6000, 20) * fade(n(0.4), 0.01, 0.1) * 0.25
    fx["install"] = concat(band_noise(0.04, 1000, 5000, 21) * decay(n(0.04), 60),
                           (sine(140, 0.15) + sine(420, 0.15) * 0.3) * decay(n(0.15), 25)) * 0.45
    scrape = band_noise(0.25, 90, 900, 22) * (0.6 + 0.4 * np.sign(sine(30, 0.25)))
    fx["push"] = scrape * fade(n(0.25), 0.02, 0.08) * 0.3
    fx["climb"] = (sine(1450, 0.05) * 0.4 + band_noise(0.05, 1500, 5000, 23) * 0.3) \
        * decay(n(0.05), 60) * 0.35
    fx["alert"] = concat(square(520, 0.07) * decay(n(0.07), 20),
                         square(780, 0.16) * decay(n(0.16), 10)) * 0.16
    fx["gong"] = concat(bell(659, 0.45, 4), bell(523, 1.3, 3)) * 0.32
    ring = silence(1.6)
    burst = (sine(440, 0.4) + sine(480, 0.4)) * (0.5 + 0.5 * np.sign(sine(20, 0.4)))
    for start in (0.0, 0.8):
        place(ring, burst * fade(n(0.4), 0.01, 0.03), start, 0.12)
    fx["ring"] = ring
    fx["power_down"] = (sine(420, 0.9, 40) * 0.5 + band_noise(0.9, 60, 600, 24) * 0.3) \
        * np.linspace(1, 0, n(0.9)) * 0.45
    fx["rumble"] = band_noise(1.2, 20, 180, 25) * decay(n(1.2), 2.5) * 0.9
    clicks = (np.random.default_rng(26).random(n(0.7)) > 0.93).astype(float)
    fx["skitter"] = band_noise(0.7, 1800, 7000, 27) * clicks * fade(n(0.7), 0.05, 0.2) * 0.8
    warble = sine(600, 2.4, 900) * (0.7 + 0.3 * sine(7, 2.4))
    fx["ufo"] = warble * np.sin(np.linspace(0, np.pi, n(2.4))) * 0.12
    secret = silence(0.9)
    for i, freq in enumerate((392, 523, 659, 988)):
        place(secret, bell(freq, 0.5, 6) * (0.6 + 0.4 * sine(5, 0.5)), i * 0.09, 0.3)
    fx["secret"] = secret
    fx["shutdown"] = (sine(220, 2.5, 30) + 0.5 * sine(330, 2.5, 45)) * \
        np.linspace(1, 0, n(2.5)) * 0.35
    return fx


# ===========================================================================
# Ambient-Loops (je 8 Sekunden, nahtlos wiederholbar)
# ===========================================================================
LOOP = 8.0


def _slow_wave(cycles, phase=0.0):
    """Langsame Welle mit ganzer Periodenzahl pro Loop -> nahtlos."""
    return 0.5 + 0.5 * np.sin(2 * np.pi * cycles * _time(LOOP) / LOOP + phase)


def _ambient_desert():
    wind = band_noise(LOOP, 70, 480, 31) * (0.35 + 0.65 * _slow_wave(1)) * 0.45
    rain = band_noise(LOOP, 1800, 7500, 32) * 0.16
    loop = wind + rain
    rng = np.random.default_rng(33)
    for start in np.arange(0.4, LOOP, 1.15):   # Grillen: kurze, hohe Zirp-Folgen
        chirp = sine(4300, 0.25) * (np.sign(sine(32, 0.25)) > 0) * fade(_samples(0.25))
        place(loop, chirp, start + rng.uniform(-0.1, 0.1), 0.025)
    return loop


def _ambient_hangar():
    hum = (sine(55, LOOP) + 0.5 * sine(110, LOOP) + 0.25 * sine(165, LOOP)) * 0.18
    vent = band_noise(LOOP, 200, 1400, 41) * (0.8 + 0.2 * _slow_wave(2)) * 0.14
    loop = hum + vent
    for start, freq in ((1.7, 320), (5.6, 260)):   # Metallknarzen
        creak = (sine(freq, 0.7, freq * 0.8) + 0.4 * sine(freq * 2.7, 0.7)) \
            * np.sin(np.linspace(0, np.pi, _samples(0.7))) ** 2
        place(loop, creak, start, 0.08)
    return loop


def _ambient_lab():
    t = _time(LOOP)
    buzz = sum(np.sin(2 * np.pi * 120 * k * t) / k for k in range(1, 9)) * 0.05
    air = band_noise(LOOP, 100, 800, 51) * 0.1
    loop = buzz + air
    rng = np.random.default_rng(52)
    for _ in range(6):   # Tropfen
        place(loop, sine(1200, 0.1, 600) * decay(_samples(0.1), 40), rng.uniform(0, LOOP), 0.12)
    alarm = concat(*[sine(f, 0.45) * fade(_samples(0.45), 0.02, 0.05) for f in (520, 620) * 2])
    place(loop, alarm, 3.0, 0.035)   # weit entfernter Alarm
    return loop


def _ambient_alien():
    drone = (sine(41, LOOP) + 0.7 * sine(55, LOOP) + 0.4 * sine(82.5, LOOP)) \
        * (0.6 + 0.4 * _slow_wave(2)) * 0.2
    loop = drone + band_noise(LOOP, 60, 300, 61) * 0.12
    beat = sine(48, 0.18) * decay(_samples(0.18), 18)
    for start in np.arange(0, LOOP, 2.0):   # Herzschlag: doppelter Puls
        place(loop, beat, start, 0.45)
        place(loop, beat, start + 0.28, 0.3)
    rng = np.random.default_rng(62)
    for _ in range(3):   # feuchte Geräusche
        wet = band_noise(0.35, 100, 900, int(rng.integers(1000))) * (0.5 + 0.5 * sine(30, 0.35))
        place(loop, wet * fade(_samples(0.35), 0.05, 0.15), rng.uniform(0, LOOP), 0.15)
    for start, (a, b) in ((1.2, (300, 460)), (5.1, (520, 340))):   # fremdartige Töne
        tone = sine(a, 1.4, b) * (0.7 + 0.3 * sine(6, 1.4)) * fade(_samples(1.4), 0.3, 0.6)
        place(loop, tone, start, 0.06)
    return loop


def _menu_theme():
    """Ruhiges, atmosphärisches Menü-Thema: Akkorde Am - F - C - G mit Glockentönen."""
    chords = [(220.0, 261.6, 329.6), (174.6, 220.0, 261.6), (130.8, 164.8, 196.0),
              (196.0, 246.9, 293.7)]
    length = 4.0
    music = silence(length * len(chords))
    for i, chord in enumerate(chords):
        pad = sum(sine(f, length + 1) + 0.5 * sine(f * 1.003, length + 1) for f in chord)
        pad *= fade(len(pad), 1.0, 1.4) * 0.06
        place(music, pad, i * length)
        for k in range(8):   # Arpeggio eine Oktave höher
            place(music, bell(chord[k % 3] * 2, 0.6, 5), i * length + k * 0.5, 0.05)
    return music


# ===========================================================================
# AudioManager
# ===========================================================================
def _to_sound(mono):
    """numpy-Array (-1..1) -> pygame-Sound (16 Bit, Stereo)."""
    data = np.clip(mono, -1, 1)
    data = (data * 32000).astype(np.int16)
    stereo = np.ascontiguousarray(np.column_stack((data, data)))
    return pygame.sndarray.make_sound(stereo)


class AudioManager:
    """Verwaltet alle Sounds, die Ambient-Schleife, Musik und Lautstärke."""

    def __init__(self):
        self.enabled = False
        self.sounds = {}
        self.loops = {}
        self.music_volume = 0.6    # Musik + Ambient
        self.sfx_volume = 0.8      # Effekte
        self.muted = False
        self.current_ambient = None
        self.current_music = None
        self.ambient_channel = None
        self.music_channel = None

    def start(self, options):
        """Startet den Mixer und berechnet alle Sounds vor (einmal beim Spielstart)."""
        self.music_volume = float(options.get("music_volume", 0.6))
        self.sfx_volume = float(options.get("sfx_volume", 0.8))
        self.muted = bool(options.get("muted", False))
        try:
            if not pygame.mixer.get_init():
                pygame.mixer.init(SAMPLE_RATE, -16, 2, 512)
            pygame.mixer.set_num_channels(16)
            pygame.mixer.set_reserved(2)             # Kanal 0 = Ambient, 1 = Musik
            self.ambient_channel = pygame.mixer.Channel(0)
            self.music_channel = pygame.mixer.Channel(1)
            self.sounds = {name: _to_sound(data) for name, data in _effects().items()}
            self.loops = {
                "desert": _to_sound(_ambient_desert()),
                "hangar": _to_sound(_ambient_hangar()),
                "lab": _to_sound(_ambient_lab()),
                "alien": _to_sound(_ambient_alien()),
                "menu": _to_sound(_menu_theme()),
            }
            self.enabled = True
        except (pygame.error, ValueError, MemoryError) as error:
            print("Kein Ton verfügbar, das Spiel läuft stumm weiter:", error)
            self.enabled = False

    # Abspielen ------------------------------------------------------------
    def play(self, name, volume=1.0):
        if not self.enabled or self.muted or name not in self.sounds:
            return
        channel = self.sounds[name].play()
        if channel:
            channel.set_volume(min(1.0, self.sfx_volume * volume))

    def _play_loop(self, channel, name, attribute):
        if not self.enabled or channel is None or getattr(self, attribute) == name:
            return
        setattr(self, attribute, name)
        if name is None or name not in self.loops:
            channel.fadeout(800)
            return
        channel.play(self.loops[name], loops=-1, fade_ms=1200)
        self._apply_volumes()

    def play_ambient(self, name):
        self._play_loop(self.ambient_channel, name, "current_ambient")

    def play_music(self, name):
        self._play_loop(self.music_channel, name, "current_music")

    # Lautstärke -----------------------------------------------------------
    def _apply_volumes(self):
        if not self.enabled:
            return
        volume = 0.0 if self.muted else self.music_volume
        self.ambient_channel.set_volume(volume)
        self.music_channel.set_volume(volume * 0.8)

    def set_volume(self, kind, value):
        value = max(0.0, min(1.0, value))
        if kind == "music":
            self.music_volume = value
        else:
            self.sfx_volume = value
        self._apply_volumes()

    def toggle_mute(self):
        self.muted = not self.muted
        self._apply_volumes()
        return self.muted

    def options(self):
        """Aktuelle Einstellungen zum Speichern."""
        return {"music_volume": round(self.music_volume, 2),
                "sfx_volume": round(self.sfx_volume, 2), "muted": self.muted}


# Das eine, zentrale Audio-Objekt und kurze Funktionen dafür -----------------
manager = AudioManager()


def start(options):
    manager.start(options)


def play(name, volume=1.0):
    manager.play(name, volume)


def play_ambient(name):
    manager.play_ambient(name)


def play_music(name):
    manager.play_music(name)


def toggle_mute():
    return manager.toggle_mute()
