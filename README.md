# pack

Lead a pack of wolves up an endless, meandering forest path. Shadow wolves with red eyes come out of the
trees; leap at them as a pack, parry, or sprint past and be chased. Deer feed the pack. There is no health
bar: as the pack weakens, wolves faint and are left behind, and as it recovers they sprint back to rejoin
you.

A terminal game written in wolf, the first of the lair, the wolf games collection, on the collection's
shared engine (`wolffe-lang/lair`, pinned in `lair.pin`).

## Where it runs

| machine | tier | state |
|---|---|---|
| macOS, Terminal.app or iTerm2 (arm64) | rich: block elements, braille, 256 colours, true colour where `COLORTERM` says so | playtested; the pty rows run in opted-in full CI and nightly |
| Linux, any UTF-8 terminal emulator (x86-64) | rich | the pty rows run in opted-in full CI and nightly, inside a container |
| a Linux virtual terminal (`TERM=linux`) | plain: code points 0-255 and the sixteen colours | detected from `TERM`; untested on a VT itself |
| PAX's console | plain today; rich once PAX's font draws `docs/GLYPHS.md` | the installer row and the font row are the next PAX pass's |

The terminal must be at least 80 columns by 24 rows; the field grows to fill a larger one.

**What is in this build:** the game, with aimed, alternating leap attacks — the title card, the pack, the forest, the shadows, the
deer, dusk, the death card and replays verified. Deer graze the path and bolt up it at one and a half
times the trot when a wolf comes close; they tire, slow below the trot and are run down, and each one
brought down feeds the pack (the first thing that raises health, so a fainted wolf can return). The
first shadow appears alone after twenty to thirty seconds. Further births are at least two seconds apart,
with groups only after the first minute and no forest-edge lurker clump larger than five. The distance
curve rises smoothly toward its ceiling in roughly three to four minutes. Deer become moderately more
frequent as health falls, up to twice the normal rate at quarter health, with at most four while hurt
instead of three; they still have to be caught. Healthy packs keep the original deer schedule. The afternoon turns to
dusk after about 111 seconds at a flat trot and to night after about 334, on both tiers, the shadows' red eyes unchanged so
they come with the dark. The title card holds the seed, the last score and the best (kept in
`~/.pack/best`), runs the same seed again on `r`, the next on any key, and plays a saved replay (`p` the
last, `/` one by name) with its score verified by a headless re-run — a mismatch is shown, never accepted.
Every number is in `docs/DESIGN.md` and can be tuned by play; `--start N` shows any part
of the curve or the dusk at once. The PAX font row, the installer row and the equal-experience proof are
next.

## Controls

| key | action |
|---|---|
| Left, Right | steer the pack; hold to keep turning, release to straighten; the forest edge slows and scratches |
| Up | a sprint burst, while stamina lasts |
| Down | stop; stamina returns fastest standing |
| arrows + Space | aim the leap: Space alone or Up forward; Left/Right sideways, two recent arrows diagonally in either order, Down backward then resume forward. Leaders and one flanker, then the other flanker and alpha; up to 2.14/s while stamina lasts; a one-tick compass tell precedes the arc |
| Shift+Down, or `z` | parry: an attack that lands within 400 ms of the press is turned and the shadow knocked back; a press, never a held stance |
| `s` | on the death card: save the replay as `pack-SEED-SCORE.pk` in the working directory (or at `--record`'s path), with its score |
| `q` or Esc | leave: a run or the death card for the title, the title for the shell (under `--no-title`, the program quits at once); the terminal is restored on every exit |
| on the title | any key runs the next seed; `r` runs the same seed again; `p` plays the last saved replay; `/` asks for a replay's name (type it, Enter plays, Esc cancels); `q` leaves |

A leap hits within six cells in a ±45-degree sector along its aim, or two cells all round, from the leaping group. Arrows held or pressed within 500 ms of Space choose the aim, since a keyboard can repeat only its last key; the later opposing arrow wins on each axis. Steering releases as before (`docs/KEYS.md`).

The pack moves at a migrating trot, not a run. An exhausted pack pants and cannot sprint or leap until it
has recovered; a tired pack's ears go back and its tails drop. Posture is the only gauge: there are no bars,
and the first numbers you see are the card's. As health falls, wolves faint and are left behind; as it
recovers they sprint back up from the bottom of the screen to their places. A shadow's eyes tell its mind:
dim while it lurks, pulsing while it chases, steady while it gathers in a low crouch
and lunges toward a wolf — parry at the end of the crouch or during the lunge.
Shadows look out from the forest in varied directions and wait across the verge
and shoulder; passing close behind one still wakes it.
A deer (the pale antlered shape) bolts when you come within ten cells and outruns the trot; keep after it
and it tires and slows, then a sprint runs it down and the pack eats.

## Build and run

pack runs on the lair engine (`wolffe-lang/lair`: the cell grid, the two glyph tiers, the terminal, the
decoder, the clock, replays, the tools), pinned by commit in `lair.pin` and staged into `.lair/` by
`tools/fetch-lair`, which refuses any other commit. The toolchain is the engine's pin (`.lair/wolf-toolchain.toml`:
wolf 0.2.42, lupin 0.1.63, the std tree the compiler bundles), fetched by digest. Nothing is built from
source but pack and the engine's modules it links; the only dependency under them is wolf-std.

```
tools/fetch-lair               stage the engine at lair.pin into .lair/
.lair/tools/fetch-toolchain    stage the pinned toolchain into .wolf-bin/
.lair/tools/build --release    target/release/pack (and a copy at target/pack)
target/pack               the title card, then play; --seed N picks a forest, --tier plain forces the plain tier
target/pack --record run.pk   save the run you just played; --replay run.pk plays it back and verifies its score
target/pack --start 1200  begin 1200 rows up the path: the curve near its ceiling and full dusk at once
                          (600 is the second minute's groups, 1800 the night); a replay keeps it as `start`
target/pack --no-title    the run at once, no title card (what the pty rows and every build before pk03 did)
target/pack --debug --speed-scale 150   every speed at 150 percent, to tune by play; under --debug the
                          keys - and = move the pack's health by ten, so fainting and return can be watched
```

`pack --help` lists the rest: the headless mode that writes frames for the goldens, `--bench`, `--trace`
(one line a tick on standard error), the glyph probe. Seeds worth a look: 11 starts in a clearing with
deer; 4 has a deer on the path within two seconds; 3 shows the pack bump in a right turn; 16 starts in a
dense stand; `--start` advances the forest and dusk but never bypasses the twenty-second quiet opening
or the first-minute restriction on groups.

## Tests

Determinism is the oracle. A run is a pure function of the seed, the inputs, the tier and the size, so
`tests/cases/*.pk` (thirty-eight cases: a standstill, a trot, a steer into the forest, a sprint to exhaustion, a
formation turn with a bump, a faint and a return, a clearing, a dense stand, a resize mid-run, the wide
field, the shadows' five — a spawn and a chase with the turn, a group attack, a leap that lands and the
fade, a parry that turns an attack, a death and its card, all from row 600 with capture windows retimed to the first paced births — a
deer fleeing and run down, dusk coming, dusk and night, alternating pack leaps, and a shadow
windup captured every tick, plus nine aimed-leap cases including the default and Up, and eight last-key-only repeat cases covering every diagonal in both orders) are run headless on both tiers and diffed
against `tests/goldens/` cell for cell (`.lair/tools/goldens`), with the art study's sheets and the title card.
Shadows and deer are the seed's, never a replay event, so the same file meets the same on every machine.
The unit tests (`.lair/tools/test`, 190 of them (pack 128, pinned engine 62)) cover the diff renderer with a terminal model, the key decoder
with every sequence split at every byte and the prompt's text mode, the clock, the world's noise and
density, the curve and the deer's rate, the simulation's bars (the speeds, the turn rate, the held key, the
formation's lag, the wander and the bumps, health's floors and returns, the shadows' roll, perception, the
turn at rest and the chase, the sprint that shakes, bodies never overlapping, group and lone damage, the
realistic aim timing table (both orders of each diagonal, cardinals, default, window expiry and latest opposing press), sector/contact boundaries, backward trail progress, alternating leap and its refusals, clipped animation arcs, directional sensing, the two-beat lunge,
the parry's window and recoil, frozen death frames and recorded replay scores, the deer's roll, walk, flight,
tiring, catch and feed, the spawn side on a bend, the phase of the day), the palette's blend (the keyframes
met, the eyes fixed, the cube round-tripped, the plain tier's promise at night), the replay's `start` and
`# score`, the best file, and the tiers' promises (the cards' text is Latin-1, no digit in the field before
the card). The pty runner (the engine's `.lair/tools/pty`, with pack's own rows from `tests/pty_rows.py`)
drives the real binary in a pseudo-terminal and checks that raw
mode is undone and the alternate screen left on `q`, on Ctrl-C (the interrupt the line discipline raises)
and on a planted trap, that the bytes it captured, replayed through the model, equal the headless frames,
that a held key releases within two ticks of its last byte, that a run played to its death, saved from the
card and re-run, gives the same card byte for byte, and that the title card runs the same seed on `r`,
records the score and the saved replay in its own `HOME`, and plays the replay back verified, and that `pack --version` prints its one line, naming the version `src/wolf.pkg` names. Fresh terminal sessions also type the default and every held leap aim on both glyph tiers. They check the aim in the trace, the terminal's restoration, and the leap's label whenever the one tick that shows it was drawn; a session whose late frame dropped that tick is driven again, and counted. Another 58 sessions repeat only the last arrow and press Space 6, 9 or 12 ticks (200–400 ms) after it starts, every byte written by the game's own trace tick and acknowledged on the step that applied it, and check the raw Hold and the aim against the documented rule on those applied ticks, so a busy machine that delivers a byte late changes the input, never the verdict; these cover the diagonal failure that simultaneous bytes cannot reproduce. `.lair/tools/perf`
holds the render under a millisecond at 80x24 and under four at 200x60 with a dozen shadows and three deer
at dusk, counts the loop's wake-ups at idle, and times a key to the frame that carries it (median under a
tick and a render, p90 under two ticks). `.lair/tools/check` runs the unit tests, builds, goldens and pty rows; `.lair/tools/perf` runs the
performance gates separately. Unlabelled PRs run one cheap job. The `ci` or `full-matrix` label runs the full set, including macOS and performance. Trunk pushes run it only on cross-cutting paths; the nightly still runs the full set.

## Documents

`docs/DESIGN.md` the tuning constants; `docs/ART.md` the sprites; `docs/GLYPHS.md` every code point the
rich tier uses (PAX's font specification); `docs/PALETTE.md` the colours; `docs/KEYS.md` what terminals
send. The `.pk` replay file is the engine's format: lair's `docs/REPLAY.md`; pack's words in it are `up down
left right parry leap quit interrupt` and `health`.

## Licence

GNU GPL v3 with the wolf Training Data Permission (see LICENSE and LICENSE-TRAINING-DATA).
