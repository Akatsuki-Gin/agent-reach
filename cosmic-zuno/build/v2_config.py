NAME = "video-02-30-days-on-venus"
MD = "video-02-30-days-on-venus.md"
SHOTS_MODULE = "v2_shots"
PAD = 1.35
PREVIEW_IDX = [0, 17, 37]

SURF = ("0 km", "464°C", "92 atm"); CLOUD = ("50 km", "~75°C", "~1 atm")
def S(kind, head, day, env=SURF, ch=None, red=False, **ex):
    alt, tmp, pr = env
    rows = [("DAY", str(day), False), ("ALTITUDE", alt, red), ("TEMP", tmp, red), ("PRESSURE", pr, red)]
    return {"kind": kind, "head": head, "rows": rows, "day": day, "ch": ch, "ex": ex}

SCENES = [
    S("open", "BEST MACHINE: 127 MINUTES", 0, ch="The challenge"),
    S("globe", "EARTH'S TWIN, ALMOST", 0),
    S("rehook", "ONE PLACE YOU COULD LAST", 0, CLOUD),
    S("rules", "THE RULES", 0),
    S("mercury", "HOTTER THAN MERCURY", 0, ch="Day 0: the surface (464°C, 92 atm)"),
    S("lead", "LEAD WOULD MELT", 0),
    S("plains", "A WORLD OF VOLCANOES", 0),
    S("sub", "92× EARTH'S PRESSURE", 0),
    S("thick", "AIR LIKE A RIVER", 0),
    S("dark", "PERMANENT ORANGE GLOOM", 0),
    S("speculative", "EACH ONE IS FATAL", 0),
    S("oceans", "OCEANS ONCE? MAYBE", 0),
    S("venera7", "FIRST SIGNAL: 1970", 0, ch="The 127-minute record"),
    S("venera13", "127 MINUTES", 0),
    S("cutaway", "CHILLED, THEN COOKED", 0),
    S("cooling", "NOWHERE TO DUMP HEAT", 0),
    S("chamber", "CHIPS: 60 DAYS", 0),
    S("rise", "50 km UP", 1, CLOUD, ch="Day 1: the clouds"),
    S("floatair", "BREATHABLE AIR FLOATS", 1, CLOUD),
    S("havoc", "NASA'S CLOUD AIRSHIP", 1, CLOUD),
    S("entry", "INFLATE WHILE FALLING", 1, CLOUD),
    S("vega", "BALLOONS ALREADY FLEW", 1, CLOUD),
    S("solar", "FREE POWER UP HERE", 1, CLOUD),
    S("inside", "NORMAL AIR, NORMAL CLOTHES", 1, CLOUD),
    S("lapse", "ALTITUDE = THERMOSTAT", 1, CLOUD),
    S("acid", "CLOUDS OF SULFURIC ACID", 3, CLOUD, ch="Day 3: the acid"),
    S("suit", "ONE TEAR = ACID BURNS", 3, CLOUD),
    S("acidrain", "ACID RAIN NEVER LANDS", 3, CLOUD),
    S("checklist", "CONSTANT REPAIRS", 3, CLOUD),
    S("phosphine", "LIFE IN THE CLOUDS?", 3, CLOUD),
    S("laps", "360 km/h WINDS", 7, CLOUD, ch="Day 7: the wind", laps=2),
    S("sunrise", "THE SUN RISES IN THE WEST", 7, CLOUD),
    S("clocks", "A SPIN LONGER THAN A YEAR", 7, CLOUD),
    S("laps", "7 LAPS IN 30 DAYS", 7, CLOUD, laps=7, txt="×%d"),
    S("daynight", "BATTERIES FOR THE NIGHT", 7, CLOUD),
    S("earthdot", "HELP IS 14 MINUTES AWAY", 7, CLOUD),
    S("volcano", "AN ACTIVE VOLCANO", 7, CLOUD),
    S("alarm", "THE SEAM FAILS", 15, CLOUD, ch="Day 15: the fall", red=True),
    S("fall", "BELOW THE CLOUDS", 15, ("30 km", "~220°C", "~10 atm"), red=True, p=(0.0, 0.45), note="CLOUD BASE ~48 km · HAZE TO ~30 km"),
    S("fall", "HOTTER EVERY KILOMETER", 15, ("20 km", "~300°C", "~22 atm"), red=True, p=(0.4, 0.75), temps=True),
    S("fall", "SINKING, NOT CRASHING", 15, ("10 km", "~360°C", "~47 atm"), red=True, p=(0.7, 0.9), hab=True),
    S("lander_fall", "ABOUT AN HOUR DOWN", 15, ("10 km", "~360°C", "~47 atm"), red=True),
    S("crash", "HOURS, NOT DAYS", 15, SURF, red=True),
    S("rocket", "THE ONLY WAY OUT", 15, CLOUD),
    S("rewind", "CAN YOU SURVIVE?", 30, CLOUD, ch="Day 30: the verdict"),
    S("verdict", "THE VERDICT", 30, CLOUD),
    S("probes", "WE'RE GOING BACK", 30, CLOUD),
    S("question_only", "", 30, CLOUD),
    S("tease", "NEXT: EARTH SPINS 10× FASTER", 30, CLOUD),
]
END = {"kind": "end", "head": "", "rows": [], "day": 30, "ex": {}}
def TAG(sc): return f"COSMIC ZUNO  ·  DAY {sc['day']}"
