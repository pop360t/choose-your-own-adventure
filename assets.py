"""Assets for the game; includes colours, ASCII art, and helper functions"""
import random
import sys
import time

# ANSI escape sequences for colours and styles (supported in most modern terminals)
RESET = "\033[0m"
BOLD = "\033[1m"
ITALIC = "\033[3m"
GREEN = "\033[92m"
CYAN = "\033[96m"
YELLOW = "\033[93m"
RED = "\033[91m"
MAGENTA = "\033[95m"


# Animated ASCII art frames. Each frame is a string that starts and ends with a
# newline, and every frame in a set MUST have the same number of lines so it can
# be drawn in place using animate_art()

# Banner: stars twinkle between the two frames
BANNER_FRAMES = [
r"""
   .     *        .      *       .        *      .
        ___________
     .-'   .   *   '-.       ROGUE PLANET BOTANIST
    /  *     ___    . \      Sub-Glacial Dome Vault-07
   |   .    /_|_\   *  |
    \______/=====\____/
""",
r"""
   *     .        *      .       *        .      *
        ___________
     .-'   *   .   '-.       ROGUE PLANET BOTANIST
    /  .     ___    * \      Sub-Glacial Dome Vault-07
   |   *    /_|_\   .  |
    \______/=====\____/
""",
]

# Dome: the plants grow from seedlings to full bloom (built with a loop)
_PLANT_STAGES = [(" . ", " | "), (" Y ", " | "), ("\\|/", " | "), ("\\|/", "-*-")]


def _dome_frame(stage: int) -> str:
    top, mid = _PLANT_STAGES[stage]
    lines = [
        "        .-~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~-.     [ GEOTHERMAL & UV ARRAY ]",
        "      .'   " + "      ".join([top] * 4) + "    '.",
        "     /     " + "      ".join([mid] * 4) + "      \\",
        "    |       |        |        |        |        |",
        "    |=======|========|========|========|========|",
        "     '-.____________________________________.-'",
    ]
    return "\n" + "\n".join(lines) + "\n"


DOME_FRAMES = [_dome_frame(stage) for stage in range(len(_PLANT_STAGES))]

OUTCOME_ART = MAGENTA + r"""
         ||
        _||_
       \$$$$/   BOTANICAL ARCHIVE LOG
        \$$/    ---------------------
         \/
""" + RESET

# One animation per ending (shown on the final card)
ENDING_FRAMES = {
    "CHRONO_BLOOM": [  # moss creeping up the tiers
        r"""


     .  .  .  .  .
    ~~~~~~~~~~~~~~~~~~~
""",
        r"""

     o  o  o  o  o
     |  |  |  |  |
    ~~~~~~~~~~~~~~~~~~~
""",
        r"""
      @@@  @@@  @@@
     @@@@@@@@@@@@@@@@
      |  |  |  |  |
    ~~~~~~~~~~~~~~~~~~~
""",
    ],
    "SOLAR_CATHEDRAL": [  # light rays pulsing
        r"""
        \   |   /
      -- (  O  ) --
        /   |   \
     ~~~~~~~~~~~~~~~
""",
        r"""
        .   |   .
      -- (  O  ) --
        .   |   .
     ~~~~~~~~~~~~~~~
""",
        r"""
        \   .   /
      == (  O  ) ==
        /   .   \
     ~~~~~~~~~~~~~~~
""",
    ],
    "CRYO_MYCELIUM": [  # spores drifting upward
        r"""
        .     .
       .-~~~~~-.
      (_________)
          | |
     ^~~~~|_|~~~~
""",
        r"""
      .   .   .
       .-~~~~~-.
      (_________)
          | |
      ~~~~|_|~~~~^
""",
        r"""
        *   *
       .-~~~~~-.
      (_________)
          | |
     ^~~~~|_|~~~~^
""",
    ],
    "DORMANT_ARK": [  # sleeping: the z's pile up
        r"""
      [===========]
      |  z        |
      [===========]
""",
        r"""
      [===========]
      |  z z      |
      [===========]
""",
        r"""
      [===========]
      |  z z Z    |
      [===========]
""",
        r"""
      [===========]
      |  z z Z Z  |
      [===========]
""",
    ],
    "VENT_Explosion": [  # The vent exploding
        r"""
        _______
       /-@--%-$\
      [=========]
      ~~~~~~~~~~~
""",
        r"""
        __^___\
     <-@@ @    @@>
      [=========]
      ~~~~~~~~~~~
""",
        r"""
     '   __^___\ ]
   <      -@@   @>  }
    " [ ===-=- --]
       ~~~~~~~~~~~
""",
        r"""
    <  __^  _\  \    /
   (*`   <-@  @ @ >  \ *)
 <  [  =--==- -=]       )
  ,    X~X~XX~~X~~  / 
""",
        r"""
(    , )       (.   )  (   ',    )
.' ) ( . )    ,  ( ,     )   ( .
(_,) . ), ) _) ',_)  , _( {  ) '
\^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^/
""",
        r"""
 )  . (        ,)   (   )  ',   (
'.(   ). (   ;   ) ,     (   ) .
 )_,( . (, { _( ',_)  , -) {  )'
\^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^/
""",
    ],
    "VENT_RUPTURE": [  # steam puffing out of the manifold
        r"""
         ) ) )
        ( ( (
      [#########]
      ~~~~~X~~~~~
""",
        r"""
        ( ( (
         ) ) )
      [#########]
      ~~~~~X~~~~~
""",
        r"""
         ) ( )
        ( ) (
      [#########]
      ~~~~~X~~~~~
""",
    ],
    "FROST_LOCK": [  # frost sparkling on the glass
        r"""
      *   .   *   .
        \  |  /
       --*###*--
        /  |  \
      .   *   .   *
""",
        r"""
      .   *   .   *
        \  |  /
       --.###.--
        /  |  \
      *   .   *   .
""",
        r"""
      +   .   +   .
        \  |  /
       --+###+--
        /  |  \
      .   +   .   +
""",
    ],
}

# Used in nested loops to display a randomized multi-sector sensor sweep
SECTORS = ["North Vent", "Central Bed", "South Condenser"]
METRICS = ["Temp (ºC)", "Humidity (%)"]


def style(text: str, *codes: str) -> str:
    # Wrap text in ANSI style/colour codes
    return "".join(codes) + text + RESET


def typewrite(text: str, *codes: str, delay=0.008) -> None:
    # Typewriter effect for story text
    print("".join(codes), end="")
    for ch in text:
        print(ch, end="", flush=True)
        time.sleep(delay)
    print(RESET)


def animate_art(frames: list[str], color: str = "", cycles: int = 3, delay: float = 0.3) -> None:
    """Animate ASCII art by redrawing frames in place with ANSI cursor-up codes.
    The animation ends on the last frame. If output isn't an interactive terminal
    (for example it is piped to a file), only the final frame is printed.
    """
    if not sys.stdout.isatty():
        for line in frames[-1].split("\n")[1:-1]:
            print(color + line + RESET)
        return

    height = len(frames[0].split("\n")) - 2
    total = cycles * len(frames)
    shown = 0
    for _cycle in range(cycles):
        for frame in frames:
            for line in frame.split("\n")[1:-1]:
                print(color + line + "\033[K" + RESET)  # \033[K clears the rest of the line
            shown += 1
            if shown < total:
                time.sleep(delay)
                print(f"\033[{height}A", end="")  # move the cursor back to the top of the art


def generate_sensor_matrix() -> list[list[int]]:
    """Use random + nested loops to generate readings across dome sectors."""
    grid = []
    for _sector in SECTORS:
        row = []
        for _metric in METRICS:
            row.append(random.randint(12, 88))
        grid.append(row)
    return grid


def seed_bar(percent: int, width: int = 20) -> str:
    """Build a text progress bar for the seed vault score."""
    filled = round(width * percent / 100)
    bar = ""
    for i in range(width):
        bar += "█" if i < filled else "X"
    return f"[{bar}] {percent}%"