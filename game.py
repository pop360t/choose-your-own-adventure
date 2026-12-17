"""Rogue Planet Botanist - an interactive story.

Story arc:  Prologue -> Act I (Choice A: power) -> Act II (Choice B: crops)
            -> Act III (Choice C: emergency) -> Epilogue (1 of 6 endings, 3 pairs)

Each choice also hides a tempting "trap" option that always leads to a bad ending.
Several good-looking options also CONFLICT with choices from other acts (see
find_conflict), and bad endings explain what went wrong so players learn to work smarter.

Animated ASCII art: banner stars twinkle, the dome's plants grow, and every ending has its
own animation (see animate_art in botanist_assets.py).

Unique features: you play a named botanist who talks with LUMEN, the vault AI; the
random sensor sweep decides which sector cracks in Act III; each ending has its own
epilogue, a Seed Vault score, and an "endings discovered" tracker across replays.
"""
import os
import random
import time

from assets import (
    BANNER_FRAMES,
    BOLD,
    CYAN,
    DOME_FRAMES,
    ENDING_FRAMES,
    GREEN,
    ITALIC,
    MAGENTA,
    METRICS,
    OUTCOME_ART,
    RED,
    SECTORS,
    YELLOW,
    animate_art,
    generate_sensor_matrix,
    seed_bar,
    typewrite,
    style,
)

# 6 total outcomes organised into 3 thematic pairs (2 endings per pair):
# Pair 1 (Thermal & Light Mastery): CHRONO_BLOOM, SOLAR_CATHEDRAL
# Pair 2 (Spore & Frost Adaptation): CRYO_MYCELIUM, DORMANT_ARK
# Pair 3 (Hull & Hazard Survival): VENT_RUPTURE, FROST_LOCK
# Each value: (title, description, colour, base seed-vault percentage)
OUTCOMES = {
    "CHRONO_BLOOM": (
        "Pair 1A - Chrono-Bloom",
        "Fast-growing starlight moss blankets the hydroponic tiers before the frost line drops. "
        "Your seed bank is safe, and a self-sustaining oxygen loop hums quietly in the dark.",
        GREEN, 90,
    ),
    "SOLAR_CATHEDRAL": (
        "Pair 1B - Solar Cathedral",
        "Focused UV lenses turn the cavern ceiling into a warm amber canopy. Rare heirloom crops "
        "ripen ahead of schedule, giving you enough food to outlast a decade of rogue-planet drift.",
        GREEN, 95,
    ),
    "CRYO_MYCELIUM": (
        "Pair 2A - Cryo-Mycelium",
        "Cold-tolerant fungal networks weave through the soil beds, trading flashiness for toughness. "
        "They aren't pretty, but they convert mineral brine into edible protein reliably.",
        YELLOW, 70,
    ),
    "DORMANT_ARK": (
        "Pair 2B - Dormant Ark",
        "You seal the vault chambers in low-power stasis. Most active plants sleep, but the master "
        "seed library remains intact for a future rescue beacon or the next generation.",
        YELLOW, 80,
    ),
    "VENT_RUPTURE": (
        "Pair 3A - Vent Rupture",
        "Superheated gas surges through an overtaxed manifold, scorching the upper trays. "
        "You patch the main seal in time to save a handful of hardy tubers, though the harvest is thin.",
        RED, 35,
    ),
    "FROST_LOCK": (
        "Pair 3B - Frost Lock",
        "Sub-zero air creeps past a hairline crack as power dips too low. Ice coats the glass panes, "
        "forcing an emergency retreat to the backup heater core with only partial seed recovery.",
        RED, 40,
    ),
}

# Story epilogues, one per ending ({name} is filled in with the player's name)
EPILOGUES = {
    "CHRONO_BLOOM": (
        "Weeks later, {name} wakes to a smell that shouldn't exist anymore: fresh green. Starlight "
        "moss climbs the tiers like a slow tide, and the oxygen readout has finally stopped "
        "flinching.",
        "Oxygen surplus confirmed. I may have underestimated you, {name}.",
    ),
    "SOLAR_CATHEDRAL": (
        "Under the amber canopy, a single crooked tomato ripens on the vine. You pick it, the first "
        "of its line in nine years, and eat it slowly, thinking of Dr. Halvorsen's note.",
        "All 42 heirloom varieties accounted for. Dr. Halvorsen would be insufferable about it.",
    ),
    "CRYO_MYCELIUM": (
        "The fungal beds aren't beautiful. They are grey, patient and endlessly stubborn, and they "
        "are feeding the vault. {name} laughs for the first time in months.",
        "Protein output stable. Flavour: adequate. I have chosen not to elaborate.",
    ),
    "DORMANT_ARK": (
        "You sign the stasis order yourself. One by one the lights fall to a whisper, and the seed "
        "library sleeps safe in the cold, waiting for a signal that may be years away.",
        "I will keep watch, {name}. When the beacon answers, I will wake you first.",
    ),
    "VENT_RUPTURE": (
        "Your hands are blistered and your sleeves are scorched, but the patch holds. In the "
        "wreckage of the upper trays, a handful of hardy tubers cling to life. It is a start.",
        "The seal holds. Barely. So do you, {name}.",
    ),
    "FROST_LOCK": (
        "You retreat to the heater core with trays of seedlings in your arms and breath fogging in "
        "the dark. Behind you the glass panes turn white. You saved only part of the vault, but "
        "you saved it.",
        "We kept more than the cold wanted us to. Let us start there.",
    ),
}


# ---------- Story presentation helpers ----------

def narrate(text: str) -> None:
    """Print story narration in italics with a typewriter effect."""
    print()
    typewrite(text, ITALIC)


def say(speaker: str, line: str, color=CYAN):
    """Print a line of dialogue from a character."""
    print()
    print(style(f"{speaker}:", BOLD, color), end=" ")
    typewrite(f'"{line}"', color)


def heading(title: str):
    """Print a coloured chapter banner."""
    print("\n" + style("=" * 60, MAGENTA))
    print(style(f"  {title}", BOLD, MAGENTA))
    print(style("=" * 60, MAGENTA))


def pause(thought=""):
    """Let the player read slowly"""
    input(style(f"\n  (press Enter to continue) > {thought}", ITALIC))


def print_mini_scene(title: str, narrative: str, delay: float = 0.25):
    """Display a short narrative beat after each player choice"""
    time.sleep(delay)
    print("\n" + style("-" * 60, CYAN))
    print(style(f"  {title}", BOLD, CYAN))
    typewrite(narrative, ITALIC)
    print(style("-" * 60, CYAN))
    pause()


# ---------- Game systems ----------

def ask_name():
    """Ask for the botanist's name; loops until something usable is entered."""
    while True:
        name = input(style("Enter your botanist's name: ", GREEN)).strip()
        if name == "":
            print(style("Every botanist needs a name — try again", RED))
        elif len(name) > 20:
            print(style("Keep it under 20 characters", RED))
        else:
            return name


def run_sensor_scan():
    """Nested for loops + while loop for dome diagnostics. Returns the hottest sector"""
    print(style("\nRunning dome diagnostics...", BOLD, YELLOW))
    grid = generate_sensor_matrix()
    hottest_sector = SECTORS[0]
    hottest_temp = -1

    # Nested for loop over sectors and metrics
    for sector_idx, sector in enumerate(SECTORS):
        print(style(f"  {sector}", BOLD))
        for metric_idx, metric in enumerate(METRICS):
            time.sleep(0.1)
            value = grid[sector_idx][metric_idx]
            print(f"    └─ {metric:<13}: {value}")
            if metric_idx == 0 and value > hottest_temp:
                hottest_temp = value
                hottest_sector = sector

    print(style(f"  WARNING: {hottest_sector} is running hottest ({hottest_temp}ºC).", RED))

    # While loop countdown before locking in greenhouse parameters
    countdown = 3
    while countdown > 0:
        print(style(f"  Stabilizing telemetry... {countdown}", YELLOW))
        time.sleep(0.15)
        countdown -= 1
    return hottest_sector


def prompt(prompt_text: str, options: dict[int, tuple[str, str]]):
    """Prompt for a valid integer option using try/except and a while loop"""
    while True:
        print("\n" + style(prompt_text, BOLD))
        for num, (label, hint) in options.items():
            print(f"  [{num}] {label} - {hint}")

        try:
            choice = int(input(style("Enter choice number: ", GREEN)).strip())
        except ValueError:
            print(style("Invalid input - please enter a number (e.g., 1 or 2).", RED))
            continue

        if choice in options:
            return choice
        print(style(f"Please pick one of {list(options.keys())}.", RED))


# ---------- Story acts ----------

def prologue(name: str) -> str:
    """Opening scene: the alarm, LUMEN, and the sensor sweep. Returns the hottest sector."""
    heading("PROLOGUE - THE LONG DARK")
    narrate(
        "Eleven years ago the planet Nyx was torn loose from its sun. Now it drifts through "
        "endless night, and the surface is a sheet of black ice. Far beneath it, in Vault-07, "
        "the last seed library of a dying world waits in the dark."
    )
    narrate(f"A soft chime pulls {name} out of sleep. Then a second chime, less polite.")
    say("Lifeform Upkeep & Monitoring Engine for Nyx (LUMEN)",
        f"Good morning, {name}. You asked me to wake you if the heat budget ever "
        "dropped below survivable. It has.")
    pause()

    hot_sector = run_sensor_scan()

    say("LUMEN", f"The {hot_sector} is running hot. Old pipes, old welds. If something gives, "
                 "that is where it will give.")
    narrate(
        "The reactor can feed only one major system until the next thermal cycle. Taped to the "
        "console is a yellowed note in Dr. Halvorsen's handwriting: 'Not every seed has to "
        "survive. The right ones do.'"
    )
    return hot_sector


def step_a_power_source(name: str) -> tuple[str, str]:
    """Act I, Choice A: primary energy source. Returns (state, readable label)."""
    heading("ACT I - THE POWER GAMBLE")
    say("LUMEN", "The reactor core is already running near its limits. Whatever you choose, "
                 "I would think carefully before asking more of it.")
    options = {
        1: ("Geothermal Tap", "Drill deeper into the warm mantle vent."),
        2: ("UV Lamp Array", "Route remaining reactor juice to overhead grow-lamps."),
        3: ("Thermal Battery", "Conserve power now and ration stored heat."),
        4: ("Hybrid Grid", "Blend geothermal heat with UV light for the best of both."),
        5: ("Overclock the Reactor", "Squeeze out every last watt for maximum output."),
    }
    choice = prompt(f"CHOICE A: {name}, how will you power the greenhouse?", options)
    if choice == 1:
        print_mini_scene(
            "Mini-Scene A1: Mantle Heat",
            "Steam hisses around your drill head as warm mineral water floods the lower trough. "
            "The air smells of wet basalt and ozone.",
        )
        say("LUMEN", "Mantle heat is steady, but that pipework is older than both of us. "
                     "I would not lean on it too hard.")
        return "GEOTHERMAL", "Geothermal Tap"
    elif choice == 2:
        print_mini_scene(
            "Mini-Scene A2: Artificial Dawn",
            "Violet-gold light washes over rows of sleeping seedlings. For a brief moment, "
            "it feels almost like a real morning.",
        )
        say("LUMEN", "Lamps online. Lovely, and very hungry. The corridors will be getting "
                     "colder by the hour.")
        return "UV_ARRAY", "UV Lamp Array"
    elif choice == 3:
        print_mini_scene(
            "Mini-Scene A3: Quiet Reserves",
            "You dim the auxiliary corridors to hoard every watt. Shadows stretch long across "
            "the soil beds as the battery gauge ticks steady.",
        )
        say("LUMEN", f"Efficient. Quiet. But a battery only empties, {name}. Plan accordingly.")
        return "BATTERY", "Thermal Battery"
    elif choice == 4:
        print_mini_scene(
            "Mini-Scene A4: Twin Suns",
            "Warm mantle water and violet lamplight fill the vault together. It is the closest "
            "thing to summer Nyx has seen in a decade, and the reactor gauge is climbing fast.",
        )
        say("LUMEN", "Heat and light together. Impressive. Do remember that both of them are "
                     "drawing from the same grid.")
        return "HYBRID", "Hybrid Grid"
    else:
        print_mini_scene(
            "Mini-Scene A5: Redline",
            "The reactor shrieks as you push it past its rated limit. Every light in the vault "
            "blazes at full strength, and somewhere deep in the walls a pipe begins to tick.",
        )
        say("LUMEN", "Power at one hundred and fifteen percent. I want it noted that I "
                     "recommended against this.", YELLOW)
        return "OVERCLOCK", "Overclocked Reactor"


def step_b_crop_strategy(name: str, power: str) -> tuple[str, str]:
    """Act II, Choice B: crop focus. Returns (state, readable label)."""
    heading("ACT II - WHAT GROWS, WHAT SLEEPS")

    if power == "GEOTHERMAL":
        narrate("Warm damp air rolls through the trays, and the beds are hungry for something to grow.")
    elif power == "UV_ARRAY":
        narrate("The amber glow makes the whole vault feel alive, though your breath fogs near the walls.")
    elif power == "BATTERY":
        narrate("The vault is dim and still. Every bed you plant is a promise the battery must keep.")
    elif power == "HYBRID":
        narrate("Warm light and warm water fill the vault. It is lovely, and slightly too good "
                "to be true.")
    else:
        narrate("The walls hum with borrowed power. Every light is blazing, and the air feels "
                "thin and strangely tense.")

    say("LUMEN", "There is room for only one planting strategy. Choose what the vault becomes. "
                 "Unproven seed stock, I should note, has a poor record down here.")

    options = {
        1: ("Rapid Leafy Greens", "Push for fast biomass and oxygen turnover."),
        2: ("Frost-Hardy Fungi", "Cultivate resilient spores suited to harsh swings."),
        3: ("Heirloom Seed Pods", "Protect slow-growing high-value seeds."),
        4: ("Mist-Culture Hydroponics", "Recycle vapor into a fine mist for steady, efficient growth."),
        5: ("Experimental Gene-Splice", "Unproven hybrid seeds with a huge payoff, if they work."),
    }
    choice = prompt(f"CHOICE B: {name}, which crop strategy will you prioritize?", options)

    if choice == 1:
        print_mini_scene(
            "Mini-Scene B1: Leafy Surge",
            "Tender green shoots uncurl fast under your chosen setup, drinking moisture greedily "
            "while demanding steady attention.",
        )
        return "GREENS", "Leafy Greens"
    elif choice == 2:
        print_mini_scene(
            "Mini-Scene B2: Spore Webs",
            "Pale filaments thread quietly through the substrate, thriving where delicate leaves "
            "would shiver and stall.",
        )
        return "FUNGI", "Frost-Hardy Fungi"
    elif choice == 3:
        print_mini_scene(
            "Mini-Scene B3: Vaulted Pods",
            "You tuck precious seed capsules into insulated pockets, betting on long-term quality "
            "over quick yield.",
        )
        return "SEEDS", "Heirloom Seeds"
    elif choice == 4:
        print_mini_scene(
            "Mini-Scene B4: Silver Mist",
            "A fine silver mist drifts between the tiers, beading on every leaf. It looks "
            "efficient, graceful, and utterly dependent on the air around it.",
        )
        return "MIST", "Mist-Culture"
    else:
        print_mini_scene(
            "Mini-Scene B5: Wild Hybrids",
            "The spliced seedlings burst up overnight, thick and glossy and a little too eager. "
            "Tendrils curl toward the vents as if they can smell the heat.",
        )
        return "SPLICE", "Gene-Spliced Hybrids"


def system_warning(power: str, crop: str) -> str:
    """LUMEN's status check before Act III. Helps players who read carefully"""
    if power == "GEOTHERMAL":
        warning = "The manifold is hot and ancient. Anything that works it harder will test it."
    elif power == "UV_ARRAY":
        warning = "The lamps are drawing heavily. There is very little grid left to spare."
    elif power == "BATTERY":
        warning = "Battery reserves are falling. Every extra watt now is a watt we do not have."
    elif power == "HYBRID":
        warning = "The hybrid grid is stretched thin. Heat and light leave no margin for stress."
    else:
        warning = "The reactor is far past its limits. I would not ask it for anything."

    if crop == "MIST":
        warning += " Also, the mist needs air to move. Stagnant vapor freezes quickly."
    elif crop == "GREENS":
        warning += " The greens are thirsty for power."
    return "Status check: " + warning


def step_c_pressure_event(name: str, hot_sector: str, power: str, crop: str) -> tuple[int, str]:
    """Act III, Choice C: the cavern tremor. Returns (choice number, readable label)."""
    heading("ACT III - THE TREMOR")
    narrate(
        "Days pass in a blur of watering, pruning and counting. Then, in the middle of the "
        "night cycle, the floor lurches. Dust rains from the ceiling and every alarm in the "
        "vault screams at once."
    )
    say("LUMEN", f"Conduit breach in the {hot_sector}. I did warn you, and I take no pleasure in it. "
                 "Decide quickly, please. In my experience, alarms do "
                 "not resolve themselves.", RED)
    say("LUMEN", system_warning(power, crop), YELLOW)

    options = {
        1: ("Seal & Vent Pressure", "Bleed excess vapor and lock inner bulkheads."),
        2: ("Overdrive Circulators", "Push fans hard to even out hot and cold pockets."),
        3: ("Emergency Heat Surge", "Flood the beds with warmth before the cold can creep in."),
        4: ("Wait It Out", "Let the readings settle and save your energy for the harvest."),
    }
    choice = prompt(f"CHOICE C: {name}, how do you respond?", options)

    if choice == 1:
        print_mini_scene(
            "Mini-Scene C1: Bulkhead Lock",
            "Heavy blast doors hiss shut with a resonant thud, isolating the leak as gauges "
            "swing wildly before settling.",
        )
        return 1, "Seal & Vent"
    elif choice == 2:
        print_mini_scene(
            "Mini-Scene C2: Air Current Surge",
            "Turbines whine at high RPM, swirling warm and cool air across the beds while "
            "stressing the duct joints.",
        )
        return 2, "Overdrive Fans"
    elif choice == 3:
        print_mini_scene(
            "Mini-Scene C3: Heat Surge",
            "Heaters roar to life along every tier. The frost on the glass retreats in "
            "feathery lines while the reactor gauge shudders and the lights flicker.",
        )
        return 3, "Heat Surge"
    print_mini_scene(
        "Mini-Scene C4: Held Breath",
        "You fold your arms and watch the gauges. The alarms keep shrieking, the readings keep "
        "climbing, and the crack in the conduit quietly grows a little wider.",
    )
    return 4, "Waited It Out"


def step_d_emergency(name: str, power: str) -> tuple[int, str]:
    """Act IV, Choice D; Returns (fix number, readable label)"""
    question_bank = []
    heading("ACT IV — THE EMERGENCY")
    if power == "GEOTHERMAL":
        em_text = "Geothermal circulation lost; the wells have been automatically shut down as a safety measure"
        question_bank.extend([
            "random question",
            "another random question",
            "another another random question",
            "another another random question v1",
            "random question1",
            "another random question1",
            "another another random question1",
            "another another random question v11",
        ])
        random.shuffle(question_bank)
    elif power == "UV_ARRAY":
        em_text = "UV light failed; continue********"
    elif power == "BATTERY":
        em_text = "Potential power "
    elif power == "HYBRID":
        em_text = "G"
    else:
        em_text = "Grid overload! "
    narrate("After a few seemingly normal days, you're suddenly awoken again, but this time the emergency is different")
    say("LUMEN", f"Conduit breach in the. I did warn you, and I take no pleasure in it. "
                 "Decide quickly, please. In my experience, alarms do "
                 "not resolve themselves.", RED)

    options = {
        1: ("Seal & Vent Pressure", "Bleed excess vapor and lock inner bulkheads."),
        2: ("Overdrive Circulators", "Push fans hard to even out hot and cold pockets."),
        3: ("Emergency Heat Surge", "Flood the beds with warmth before the cold can creep in."),
        4: ("Wait It Out", "Let the readings settle and save your energy for the harvest."),
    }
    choice = prompt(f"CHOICE D: {name}, how do you respond?", options)

    if choice == 1:
        print_mini_scene(
            "Mini-Scene D1: something",
            "Heavy blast doors hiss shut with a resonant thud, isolating the leak as gauges "
            "swing wildly before settling.",
        )
        return 1, "Seal & Vent"
    elif choice == 2:
        print_mini_scene(
            "Mini-Scene D2: something",
            "Turbines whine at high RPM, swirling warm and cool air across the beds while "
            "stressing the duct joints.",
        )
        return 2, "Overdrive Fans"
    elif choice == 3:
        print_mini_scene(
            "Mini-Scene D3: something",
            "Heaters roar to life along every tier. The frost on the glass retreats in "
            "feathery lines while the reactor gauge shudders and the lights flicker.",
        )
        return 3, "Heat Surge"
    print_mini_scene(
        "Mini-Scene D4: something s",
        "You fold your arms and watch the gauges. The alarms keep shrieking, the readings keep "
        "climbing, and the crack in the conduit quietly grows a little wider.",
    )
    return 4, "Waited It Out"


def find_conflict(power: str, crop: str, response: int):
    """Detect choices from different acts that contradict each other

    Returns (bad_outcome, lesson) or None. Each choice looks fine on its own, but some
    pairs across Act I / II / III undo each other
    """
    # Act III heat surge needs a power source that can actually fuel it
    if response == 3 and power != "GEOTHERMAL":
        return ("FROST_LOCK", "Emergency heaters need power to burn, and your Act I choice left none "
                              "to spare. Only geothermal heat could fuel a surge.")
    # Heat-heavy power + overdriven fans overtax the old manifold
    if response == 2 and power == "HYBRID":
        return ("VENT_RUPTURE", "The hybrid grid already ran the vault hot. Overdriven fans pushed "
                                "the manifold past its limit.")
    if response == 2 and power == "GEOTHERMAL" and crop != "FUNGI":
        return ("VENT_RUPTURE", "Geothermal heat plus overdriven fans overtaxed the old manifold. "
                                "Only hardy fungi could cope with that load.")
    # Mist-culture needs moving air and steady warmth
    if crop == "MIST" and response == 1:
        return ("FROST_LOCK", "Mist needs airflow. Sealing the bulkheads trapped it, and it froze "
                              "across the glass.")
    if crop == "MIST" and power == "BATTERY":
        return ("FROST_LOCK", "Mist-culture needs steady warmth, and a rationed thermal battery "
                              "cannot provide it.")
    # Battery rationing vs. power-hungry crops and fans
    if power == "BATTERY" and crop == "GREENS":
        outcome = "FROST_LOCK" if response == 1 else "VENT_RUPTURE"
        return (outcome, "Leafy greens burn through power. A rationed battery cannot feed them, "
                         "and no emergency response could fix that.")
    if power == "BATTERY" and crop == "SEEDS" and response == 2:
        return ("FROST_LOCK", "Overdriven fans drained the battery's reserves and left the seed "
                              "pods exposed to the cold.")
    # UV lamps vs. sealed bulkheads / hard-working fans
    if power == "UV_ARRAY" and crop == "GREENS" and response == 1:
        return ("FROST_LOCK", "Sealing the bulkheads cut the tender greens off from warm air, and "
                              "the lamps alone could not keep them warm.")
    if power == "UV_ARRAY" and crop == "FUNGI" and response == 2:
        return ("FROST_LOCK", "The lamps already drained the reactor, and overdriven fans stripped "
                              "away the last of the warmth.")
    return None


def decide_outcome(power: str, crop: str, response: int) -> str:
    """Map the A -> B -> C path (5 x 5 x 4 = 100 paths) onto 1 of 6 endings."""
    # Trap options: tempting on paper, but they always end badly (Pair 3)
    if response == 4:  # waited out the breach
        return "VENT_RUPTURE" if power in ("GEOTHERMAL", "OVERCLOCK", "HYBRID") else "FROST_LOCK"
    if power == "OVERCLOCK":
        return "FROST_LOCK" if response == 1 else "VENT_RUPTURE"
    if crop == "SPLICE":
        if power == "GEOTHERMAL":
            return "VENT_RUPTURE"
        if power == "UV_ARRAY":
            return "FROST_LOCK"
        return "FROST_LOCK" if response == 1 else "VENT_RUPTURE"

    # Contradictions between acts (Pair 3)
    conflict = find_conflict(power, crop, response)
    if conflict is not None:
        return conflict[0]

    # Choices that work together: good endings (Pairs 1 and 2)
    if crop == "GREENS":
        return "CHRONO_BLOOM"
    if crop == "MIST":
        return "CHRONO_BLOOM" if power == "GEOTHERMAL" else "SOLAR_CATHEDRAL"
    if crop == "FUNGI":
        return "DORMANT_ARK" if response == 1 else "CRYO_MYCELIUM"
    # crop == "SEEDS"
    return "DORMANT_ARK" if power == "BATTERY" else "SOLAR_CATHEDRAL"


def explain_failure(power: str, crop: str, response: int) -> str:
    """Return a 'lesson learned' for bad endings (empty string for good ones)."""
    if response == 4:
        return "Ignoring an active breach lets pressure and cold do their work. Act when the alarm sounds."
    if power == "OVERCLOCK":
        return "Overclocking bought power at the cost of the reactor's safety margin. One tremor was enough."
    if crop == "SPLICE":
        return "Untested hybrids overgrew their beds before they could prove themselves. Trust proven crops."
    conflict = find_conflict(power, crop, response)
    if conflict is not None:
        return "Your choices contradicted each other. " + conflict[1]
    return ""


def display_outcome(name: str, outcome_key: str, path_history: list[str], lesson: str = "") -> None:
    """Epilogue: ending card, ASCII art, story closing, path summary and seed vault score"""
    title, description, color, base_score = OUTCOMES[outcome_key]
    epilogue, lumen_line = EPILOGUES[outcome_key]
    score = max(0, min(100, base_score + random.randint(-5, 5)))  # random bonus/penalty for fun

    heading("EPILOGUE")
    print(OUTCOME_ART)
    pass # put
    print(style(f"=== {title} ===", BOLD, color))
    print("Debug: outcome key: " + outcome_key)
    if outcome_key == "VENT_RUPTURE": animate_art(ENDING_FRAMES["VENT_Explosion"], RED, 1, 0.1)
    animate_art(ENDING_FRAMES[outcome_key], color)
    print(f"\n{description}")
    narrate(epilogue.format(name=name))
    say("LUMEN", lumen_line.format(name=name), color)
    print("\n" + style("Path taken: " + " -> ".join(path_history), ITALIC))
    print(style("Seed Vault Score: ", BOLD) + style(seed_bar(score), color))
    if lesson: print(style("Lesson learned: ", BOLD, YELLOW) + style(lesson, ITALIC, YELLOW))


def ask_replay() -> bool:
    """Ask to play again; loops until a valid y/n answer is given"""
    while True:
        answer = input(style("\nPlay another run to discover new endings? (y/n): ", BOLD)).strip().lower()
        if answer in ("y", "yes"):
            return True
        if answer in ("n", "no"):
            return False
        print(style("Please enter 'y' or 'n'", RED))


def play_game() -> None:
    """Main game controller with replay loop and ending tracker"""
    discovered = set()

    animate_art(BANNER_FRAMES, CYAN + BOLD, cycles=3, delay=0.35)  # twinkling stars
    print(style("Keep the seeds alive beneath eternal night.", ITALIC, GREEN))
    animate_art(DOME_FRAMES, GREEN, cycles=1, delay=0.5)  # plants grow
    time.sleep(0.2)
    name = ask_name()

    while True:
        hot_sector = prologue(name)
        power, power_label = step_a_power_source(name)
        crop, crop_label = step_b_crop_strategy(name, power)
        response, response_label = step_c_pressure_event(name, hot_sector, power, crop)
        fix, fix_label = step_d_emergency(name, power)

        final_key = decide_outcome(power, crop, response)
        lesson = explain_failure(power, crop, response)
        display_outcome(name, final_key, [power_label, crop_label, response_label], lesson)

        discovered.add(final_key)
        print(style(f"Endings discovered: {len(discovered)}/{len(OUTCOMES)}", BOLD, CYAN))
        if len(discovered) == len(OUTCOMES):
            print(style("You found every ending!", BOLD, GREEN))

        if not ask_replay():
            print(style(f"Thanks for tending the vault, {name}. Safe travels in the dark!", GREEN, BOLD))
            return


def main() -> None:
    """Entry point with safe handling for Ctrl+C / Ctrl+D."""
    if os.name == "nt":
        os.system("")  # enables ANSI colours in the Windows terminal
    try:
        play_game()
    except (KeyboardInterrupt, EOFError):
        print(style("\n\nVault powering down. Goodbye!", YELLOW, BOLD))


if __name__ == "__main__":
    main()