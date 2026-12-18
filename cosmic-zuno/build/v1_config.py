NAME = "video-01-gravity-doubles"
MD = "video-01-gravity-doubles-FINAL.md"
SHOTS_MODULE = "v1_shots"
PAD = 1.3
PREVIEW_IDX = [0, 3, 27]

def rows(day, moon=None):
    r = [("DAY", str(day), False), ("GRAVITY", f"{2 ** day}x", False), ("AIR", f"{2 ** day} atm", False)]
    if moon: r.append(("MOON", moon, moon == "DESTROYED"))
    return r

def S(kind, head, day, moon=None, ch=None, **ex):
    return {"kind": kind, "head": head, "rows": rows(day, moon), "day": day, "ch": ch, "ex": ex}

D = "DESTROYED"
SCENES = [
    S("earth_calm", "GRAVITY ×2 EVERY 24 HOURS", 0, ch="The stakes"),
    S("premise", "EARTH'S MASS ×2 PER DAY", 0),
    S("rules", "THE RULES", 0),
    S("iss_fall", "ISS: 5 MINUTES", 0),
    S("iss_fall", "7.7 km/s ISN'T ENOUGH", 1, ch="Day 1: 2x gravity, and the space station falls"),
    S("crew", "CREW: STILL WEIGHTLESS", 1),
    S("satellites", "SATELLITES FALL", 1),
    S("gps", "GPS GOES BLIND", 1),
    S("weight", "70 kg FEELS LIKE 140 kg", 1),
    S("drop", "EVERYTHING FALLS FASTER", 1, g=2),
    S("plane", "+41% TAKEOFF SPEED", 1),
    S("moon_far", "THE MOON: NOT MOVING… YET", 1),
    S("greyout", "BLACKOUT AT 4–5 g", 2, ch="Day 2: 4x gravity, and you can't stand up"),
    S("blood", "NO PRESSURE, NO OXYGEN", 2),
    S("flat", "8 BILLION PEOPLE LIE DOWN", 2),
    S("drop", "A TRIP = A FALL OFF A ROOF", 2, g=4),
    S("underwater", "4 atm = 30 m UNDERWATER", 2),
    S("hud", "OXYGEN LIMIT 1.6 — YOU: 1.7", 3, ch="Day 3: 8x gravity, and oxygen becomes poison", hud="gauge", bg="limb", atmo=0.5),
    S("hud", "×8 ON EVERY BREATH", 3, hud="ribs", bg="red", dim=0.7),
    S("speculative", "MOST HUMANS DON'T SURVIVE", 3),
    S("hud", "ABOVE 3 km: THINNER THAN EVEREST", 3, hud="atmos", bg="limb", atmo=0.35, dim=0.45),
    S("moon_approach", "THE MOON: 84,000 km", 3, "84,000 km"),
    S("moon_orbits", "EACH DOUBLING, A STEEPER FALL", 3, "84,000 km"),
    S("collapse", "BUILDINGS FAIL", 4, "84,000 km", ch="Day 4: 16x gravity, and the Moon breaks"),
    S("hud", "OXYGEN: 3.4× — DOUBLE THE LIMIT", 4, "84,000 km", hud="gauge", bg="city", val=3.4, max=4.0),
    S("moon_roche", "INSIDE THE ROCHE LIMIT", 4, "13,000 km"),
    S("tidal", "NEAR SIDE PULLED HARDER", 4, "13,000 km"),
    S("moon_break", "THE MOON BREAKS", 4, D),
    S("debris", "THE SKY FALLS", 5, D, ch="Day 5: 32x gravity, and the sky falls"),
    S("hud", "60+ km/s IMPACTS", 5, D, hud="speedbars", bg="debris", dim=0.6),
    S("hud", "> 10,000× BOIL ALL OCEANS", 5, D, hud="energy", bg="molten", dim=0.6),
    S("molten", "EARTH MELTS", 6, D, ch="Day 6: 64x gravity, and Earth melts", impacts=1.0),
    S("theia", "BORN IN A COLLISION", 6, D),
    S("tower", "THINNER AIR THAN EVEREST", 6, D),
    S("molten", "HEAVIER AIR THAN VENUS", 7, D, ch="Day 7: 128x gravity"),
    S("weight", "70 kg → 9 TONNES", 7, D, w=("70 kg", "9 tonnes"), bg="molten"),
    S("bacteria", "BACTERIA: 403,627 × g", 7, D),
    S("bacteria", "SMALL = STRONG", 7, D, zoom=True),
    S("molten", "…BUT NOT THE MOON", 7, D, impacts=0.5),
    S("hud", "THE VERDICT", 7, D, ch="Verdict", hud="timeline", bg="teal", dim=0.7),
    S("hud", "THE AIR GOT US FIRST", 7, D, hud="timeline", bg="teal", dim=0.7, hl=1),
    S("hud", "", 7, D, hud="question", bg="teal", dim=0.7),
    S("venus", "NEXT: 30 DAYS ON VENUS", 7, D),
]
END = {"kind": "end", "head": "", "rows": [], "day": 7, "ex": {}}
def TAG(sc): return f"COSMIC ZUNO  ·  DAY {sc['day']}"
