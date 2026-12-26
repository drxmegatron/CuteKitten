# Experimental skeletal rig — Stages 6 and 7

This development-only branch extends Ginger's existing procedural drawing rig,
not the Windows Tkinter runtime. No approved sprite, coat, head asset, or head
tracking source is replaced. The ordinary `sprite()` renderer remains the default;
only the separate `rigPose()` and `drawRig()` interfaces opt in. Supported
experimental body actions are idle, walk and run. Existing sitting, head gaze,
grooming, jumping, and sleeping animations remain unchanged.

## Motion source

`tools/extract_body_motion.py` samples the existing Vuena CC0 cat GLB's 19-bone
skeleton and 12 clips, honoring STEP and LINEAR interpolation and quaternion
SLERP. It projects selected body tracks to normalized curves in
`tools/rig_curves.json`; no source mesh, textures or new artwork are used.
Paw endpoints are estimated by extending terminal leg bones; this is not a
motion capture dataset. See `tools/VUENA_LICENSE.txt` and `ASSET_CREDITS.txt`.

To reproduce the curves after installing the original bundled assets:
```
python -m pip install numpy scipy
python tools/extract_body_motion.py
```
Those dependencies are development-only.

## Joint interface

`rigPose(name,time,duration,{strength:1,automatic:true})` returns the original
pose with bounded independent leg, spine and tail controls. Manual controls
are normalized -1..1; `body` supports spine, tailBase, tailTip and tailLift;
`legs` maps existing indices 0,4,8,12 to pawX/pawY, kneeX/kneeY and
wristX/wristY (the rear wrist is the hock). Default strength is zero.
Manual or source-driven leg adjustments operate only during existing lifted
steps, keeping original planted contacts and travel intact. The controls fade
at pose seams. Idle permits body and tail adjustments only.

Run the dependency-free regression suite:
```
node --test tools/test_skeletal_rig.cjs
```

Stage 8 adds length-constrained inverse kinematics and ground reaction/contact
testing. Stage 7 only provides bounded pose controls; it is not a new runtime
skeleton or a solution for existing run-cycle foot sliding.

## Stage 8: contact-constrained new choreography

`tools/ik_motion.cjs` exposes `actionPose(name,time)` and
`drawAction(ctx,sheet,name,time,x,y,size)`. Three original development actions
are available: `stalk` (5.4s), `pounce` (3.6s), and `long_stretch` (5.8s).
They are not replacements for the production clips and are not called from
the desktop runtime. Each uses the original side-view head, fur, and body
renderer. Independent limb lengths are calibrated from the approved standing
pose; analytic two-bone IK solves knee/elbow and wrist/hock positions, using
a fixed distal paw offset. Stance targets are locked in world coordinates,
and swing targets ease between anchors. Stalking and pouncing translate the
root; the pounce also has a separate vertical root trajectory. The stretch
keeps the hind paws planted while the front paws move forward one at a time.
Each sequence ends in the exact original standing pose. No seated v6.4.3
head assets or gaze controller are modified.

The solver reports unreachable targets rather than silently treating them as
solved; tests reject any reach error in these choreographies. The rig
preserves mathematical limb lengths, but the painter uses stylized fur
contours rather than a skinned mesh; it does not represent real feline anatomy.
The new actions are author-designed, not animal motion capture. The existing
run animation is unchanged, and the new routines have not been integrated
with desktop collision, window bounds, or runtime scheduling.

Run both development test files with Node:
```
node --test tools/test_skeletal_rig.cjs tools/test_ik_motion.cjs
```

To generate the development preview PNG sequence (requires the existing
`tools/kitten.png` from artwork preparation and the development-only
`@napi-rs/canvas` package):
```
node tools/render_ik_preview.cjs
ffmpeg -framerate 30 -i ik_preview_frames/%04d.png -c:v libx264 -pix_fmt yuv420p stage8.mp4
```
The preview canvas is intentionally larger than the desktop sprite canvas to
show root motion; runtime bounds integration is a later stage.

## Stage 9: continuous stories and contact-safe transitions

`tools/motion_sequence.cjs` composes the Stage 8 actions with a stationary
observe/breathe action and a one-front-paw probe. A seeded story builder has
three modes (curious, playful and relaxed) with different action choices,
variable timing and probe paw/reach. The curious story transitions directly
from the end of a crouched stalk to a crouched pounce preparation instead of
standing between them. A bridge joins the landing pose to the next action.
Transitions interpolate the actual procedural body and tail controls; all four
limbs are re-solved against their calibrated lengths and unchanged world
stance anchors. The builder rejects unsafe or incompatible stance joins.
Short endpoint time-warps ease the action velocity down and back up without
changing the internal trajectory. Secondary motion includes breathing,
head tilt, blink, tail movement and an exploratory paw lift.

These are preplanned offline stories, not adaptive desktop AI or arbitrary
midair blending. Only compatible planted poses may be bridged. Stage 10
still needs runtime scheduling, collision and Windows/ARM64 performance
testing. No production sprite, artwork, renderer, or head tracker is modified.

```
node --test tools/test_skeletal_rig.cjs tools/test_ik_motion.cjs tools/test_motion_sequence.cjs
node tools/render_sequence_preview.cjs
ffmpeg -framerate 30 -i sequence_preview_frames/%04d.png -c:v libx264 -pix_fmt yuv420p stage9.mp4
```

## Stage 10: optional real-time desktop scheduling

The Tkinter pet can now select a curious, playful or relaxed Stage 9 routine
at runtime based on energy, hunger, affection and available ground space.
The existing 304×240 sprite window and 0.58 artwork scale are preserved.
Pre-rendered transparent 20 fps frames have paired root offsets; horizontal
travel is applied to the native overlay rather than baked into a moving
image inside a fixed window. Native physics, toy play, user interactions,
quiet/focus mode and non-silver coats take priority. Only idle, ground-level
poses are eligible, including the desktop-awareness ground surface. The
existing scheduler does not advance underneath a playing sequence.
The first and last cached frames are the exact approved idle PNG. A small
random playback-rate variation and mood selection occur at runtime; this is
not live joint solving or arbitrary action selection inside a story.

### Local testing

1. Close Ginger and switch to the experimental branch:
   `git switch skeletal-lab` (if needed first `git fetch origin` and
   `git switch --track origin/skeletal-lab`), then `git pull --ff-only`.
2. Place `CuteKitten_Stage10_Motion_Pack.zip` beside `pet.py` (do not extract
   the inner zip). The workflow produces this optional one-time cache,
   available in its Stage 10 motion pack artifact. A separately supplied
   copy of that exact filename also works.
3. Run the usual Start_Pet.cmd. Right-click and choose **Try lifelike routine**
   or turn on **Lifelike motion (experimental)** for autonomous movement.
   The demo waits for an eligible idle moment. Original silver coat and
   roaming must be enabled; place Ginger on the taskbar/ground.
4. Toggle off at any time to return to the legacy animations.

The downloaded cache is read directly and contains no executable code. The
app validates its manifest, dimensions and bounded trajectories. Missing,
incompatible or unreadable caches fall back to the legacy player. New
assets are separate derived frames; original art and v6.4.3 seated
head-tracking assets/code remain untouched. Other coat packs, seated gaze,
ledges, live FK/IK and continuous user-interruption blending are not part
of this integration. An immediate interruption can snap back to the legacy
pose; it never overrides the user action. Native ARM64/Tk rendering
performance still needs device testing.

### Build cache (development only)

After `python prepare_assets.py`, install the pinned canvas package on a
development machine and generate the cache:
```
npm install --prefix tools --no-save --no-package-lock @napi-rs/canvas@0.1.100
node tools/render_runtime_pack.cjs lifelike_frames
python tools/zip_runtime_pack.py
python -m unittest discover
```

No Node.js, Python packages or network access required for the pet itself.

## Stage 11: genuine on-demand body rendering (optional)

Live mode no longer needs the Stage 10 PNG cache. A local Node worker creates
a new seeded Stage 9 sequence for each activity, solves the limb IK at each
requested instant and paints the existing Ginger artwork in a 304×240 image.
The original neutral PNG is used at both endpoints. The same renderer and
head artwork are unchanged; only the active body angles, timing and selected
paw differ by seed. Native body travel is paired with each returned PNG.

The Python client submits one outstanding request to a dedicated pipe-I/O
thread and polls asynchronously from Tk. It never waits for renderer startup,
PNG generation or shutdown on the main thread. Requests target 24 fps; if
rendering is slow, old time samples are skipped and the last matching
pose/position is held until a new pair arrives. The scene is cancelled on a
large clock gap, screen/support change, invalid pose, stale response, timeout,
user interaction or higher-priority activity. Worker processes are closed
at scene completion, cancellation or shutdown. Native ledges are excluded.
Live failure disables only live mode; the previously enabled cached mode
can take over, otherwise the legacy player continues.

### Enable on the laptop

- Update the `skeletal-lab` branch. Start the normal pet once to ensure the
  bundled artwork is extracted, then close it.
- For this optional mode only, install Node.js (22 LTS or newer, appropriate
  to the laptop architecture) with npm. Run `Setup_Live_Rig.cmd` once.
  It installs the pinned canvas dependency and checks that the worker starts.
  If that dependency is unavailable for the machine, retain cached/normal mode.
- Start Ginger with the usual launcher. Right-click **Try live skeletal
  routine** for a demo at the next safe idle moment, or turn on **Live skeletal
  motion (experimental)**. Type `live demo`, `live on` or `live off` in Talk.
- Stage 10 cached motion is still available separately. Set **Lifelike motion
  (experimental)** off to disable both new modes. Both modes require the
  original silver coat, roaming enabled and ground-level placement.

This is live body pose generation, not an arbitrary movement planner: the
independent behaviour scheduler still selects a family of authored routines,
and the rig interpolates valid motions within each one. Full-body and
v6.4.3 head tracking have not been replaced. Continuous interruption
blending and dynamic navigation/locomotion remain later milestones. The
render target is 24 fps, not a guaranteed measured frame rate on ARM64.
Original mode and Stage 10 still need no additional runtime packages.

### Regression

After setup, run:
```
node --test tools/test_skeletal_rig.cjs tools/test_ik_motion.cjs tools/test_motion_sequence.cjs tools/test_live_rig.cjs
python -m unittest discover
```

The live tests sample actual on-demand PNGs across different seeds, validate
exact idle endpoints, reject stale/unsafe results, exercise async waiting and
user priority, and perform a real Python-to-Node round trip. Tests with
the actual optional dependency can be made mandatory by setting
`LIVE_RIG_REQUIRED=1` in the Python test environment.

## Stage 12: adaptive live action changes

Live mode can now change a planned routine without returning to the
ordinary idle sprite between actions. The motion director preserves the
entire already-rendered trajectory, finds the next compatible authored
segment boundary (all four paws planted and zero endpoint pose velocity),
and replaces the *future* path with an IK-solved bridge and a new action.
Supported targets are observe, long stretch, paw investigation, stalk and
pounce. A pounce request while crouched can use the crouched preparation
pose; an interruption during flight waits until a compatible landing.
The director checks identical world-space paw anchors, limb reach across
the bridge, reserved horizontal travel, and a bounded total story duration.
It declines unsafe changes rather than clipping or sliding the kitten.

The asynchronous Python/Node protocol carries a revision and an explicit
accepted/rejected response. Single-flight rendering means a revision is
never applied to an already presented frame; the paired image/root moves
only when the validated frame arrives. Each live scene allows up to two
accepted redirects. A new intent can replace an unsent one, and each
successful redirect ends cleanly through an observe pose. User dragging,
normal manual activities, focus mode, physical flight and toy play still
cancel the live renderer immediately, rather than delaying user controls.

Live mode can automatically redirect once in a scene when a moving cursor
approaches Ginger (only when tracking is enabled) or her energy/hunger
crosses a threshold. She can also respond to a direct user command.
The original v6.4.3 seated head controller, artwork, legacy player and
Stage 10 cache remain unmodified.

### Local use

After updating `skeletal-lab`, use the same Stage 11 Node installation and
start an eligible **live skeletal routine**. While live mode is running,
right-click **Change live action** or type one of these in the already
open Talk panel:

- `live observe`, `live stretch`, `live probe`, `live stalk`, `live pounce`

A request is queued, not guaranteed: it may wait for a safe contact
boundary, or be declined if the remaining time/space is insufficient.
Normal mode and Stage 10 are unchanged; no new setup or artwork download
is required if live mode is already installed.

This stage supports transitions between these five authored live actions.
It does not support arbitrary mid-swing transitions, walking/running on
ledges, moving collision obstacles, or smooth transitions to every legacy
manual animation. A manual interruption outside the supported live actions
can still snap to the original animation. Performance on the actual
Windows ARM64 laptop remains to be verified.

### Test

```
node --test tools/test_skeletal_rig.cjs tools/test_ik_motion.cjs tools/test_motion_sequence.cjs tools/test_motion_director.cjs tools/test_live_rig.cjs
python -m unittest discover
```

The director regression samples 180 redirect scenarios, including an
in-flight request that must preserve the entire leap, insufficient travel
space, repeat requests, preserved prefixes, anchored paws and joint
lengths. The Python tests verify async request/reply revisions, stale
decision rejection, cancellation, automatic attention triggers and the
real live worker's unchanged prefix PNG followed by the new action.

## Stage 13 — Independent body expressions

Live skeletal mode now layers mood-dependent breathing, gentle fore/hind
weight shifts, independent tail-base and tail-tip movement, and occasional
ear flicks over the existing rig. A nearby moving cursor can prompt a
brief ear/tail reaction when tracking is enabled. Expression channels are
seeded for reproducibility, fade at authored action boundaries, and do
not change the original head position, rotation, gaze or facial controls.
The solver preserves paw targets and limb lengths; an unreachable overlay
is reduced rather than moving a paw. The body compression is stylized,
not a full anatomical or physical simulation.

Short stationary expressive pauses fit inside existing native standing
idle intervals (no added travel or energy cost). They yield immediately
to normal activity decisions, manual actions and interruptions. In live
mode, right-click **Natural body expressions: ON/OFF** to toggle future
expression scenes, or **Try expressive idle** for a short demonstration.
Talk equivalents: `live expressions on`, `live expressions off`, `live idle`.
Expressions are enabled by default only within the opt-in live mode.
The normal legacy pet, Stage 10 cache, existing artwork and v6.4.3 head
tracking remain unchanged. No additional installation is needed.
Native Windows ARM64 performance and subjective appearance still need
local evaluation.

Tests: `node --test tools/test_body_expression.cjs` and
`python -m unittest test_body_expression_runtime` supplement the existing
full skeletal and Python regression suites.

### Stage 13 smooth-tail refinement

The expressive tail now uses a continuous travelling wave with a delayed
tip and quadrature lift, instead of intermittent tail impulses. Each
stationary idle demonstration completes a closed sweep without an
interior hold, with short velocity- and acceleration-continuous endpoint
easing back to the original pose. Cursor attention subtly bends the wave
phase rather than abruptly adding a flick. Expressive live frames target
a regular 30 Hz grid; the async scheduler skips missed samples rather
than queuing backlogs. Actual cadence depends on device render speed.
Authored action seams remain preserved, as do the original artwork,
head controller, legacy mode, planted paws, and action scheduling.

### Stage 13 localized breathing refinement

Expressive standing poses now use independent, phase-offset rib and belly
expansion channels with a slightly faster inhalation than exhalation.
The neutral torso curve, collar, tail wave, and all head transforms remain
unchanged; only opt-in live breathing adds small local contour offsets
and chest-bib expansion below the collar. Breathing no longer repeatedly
compresses shoulder or hip joints. A separate seeded, occasional load
shift is bounded to 1.5 model units at the shoulder and 1.25 at the hip,
and only the load shift requires leg IK. The stationary expression pause
returns to the exact existing idle PNG. The feature remains stylized
two-dimensional breathing, not a physical ribcage simulation.

The existing renderer has a zero-default breathing parameter: legacy
animations, the Stage 10 cached pack, and live mode with expressions
disabled render as before. Regression tests check respiratory rhythm,
bounded deformation, no motion at fixed paw/head targets, visible
torso-only pixel changes, and neutral render identity.

## Stage 14 — Environmental mapping and climbing proof of concept

The desktop mapping layer reuses anonymous window rectangles from the
existing Win32 scanner, and computes proposed routes between visible
ledges, the taskbar, and screen-edge exploration points. The normal
jump limits and clearance rules are retained. A separate experimental
path search can propose routes involving a side climb or icon hops;
the planner never executes those edges. Real icon discovery is not
implemented yet; icon bounds are anonymous synthetic/caller supplied
fixtures only. Mapping has bounded window, strip, and icon counts.
The Talk command `desktop map` (or **Inspect exploration routes**) reports
this read-only map when desktop awareness is enabled and Ginger is
standing. It does not modify the current motion or existing physics.

The new `tools/climb_pose.cjs` prototype uses the existing artwork and
calibrated two-bone IK in a rotated wall-local frame. A continuous
root trajectory is paired with four staggered paw swing tracks; three
or four paws stay planted and world contact points do not slide.
A mirrored transform supports either wall. This is a stylized side-view
climbing gait, with unchanged head pose parameters relative to the
body. It starts already clinging: approaching, mounting, cresting a
ledge, release/fall recovery, and real icon balancing are not yet
connected to Windows runtime. The normal kitten is unchanged.

Run `python -m unittest test_exploration` and
`node --test tools/test_climb_pose.cjs` for the new mapping and gait tests.

## Stage 14B — Intelligent exploration runtime

Within opt-in desktop awareness, intelligent exploration now chooses a
reachable ordinary window/ground destination during free, sufficiently
energetic idle time. It scores novelty, coarse favourite zones, height,
travel cost and seeded curiosity. The graph is based on current native
visible strips and excludes every experimental climb/icon/edge link.
Executable jump anchors are inset from strip boundaries and reject arcs
that would land on an intervening platform first. Native World.jump and
World.step remain authoritative; walking is limited by actual animation
travel, never teleported to a waypoint.

A journey recalculates from the current stance when geometry changes
or after a landing. Moving targets retain their relative offset when
possible; a disappearing target allows one alternative destination.
A bounded route budget, no-progress timeout and focus, quiet, drag,
manual actions, hunger/tiredness and renderer/interaction priority can
cancel exploration. Routes pause briefly on intermediate landings.
Completed visits and petting associations are remembered in nine coarse
screen zones in the existing local memory file, with bounded counters.
No window titles, contents, coordinates or window handles are persisted.

Talk: `explore now` requests a safe exploration, `intelligent on/off`
switches between the new planner and the classic random platform chooser.
The right-click menu offers both controls. Existing `desktop on/off` and
`explore on/off` still govern availability; desktop awareness is off by
default. Original artwork, head tracking and all Stage 13 renderers are
unchanged. Native laptop testing remains necessary.

## Stage 15 — Live screen-edge climbing

The existing screen-edge prototype is now wired to an **opt-in** desktop
runtime. With desktop awareness on, Talk commands `climb on`,
`climb left`, `climb right`, `climb demo`, and `climb off` (also
right-click controls) enable a bounded excursion: walk to the edge
using existing grounded movement, smoothly rotate into a stylized
hop-to-grip/mount, climb with alternating planted paws, pause, reverse
the gait downwards, and dismount into the exact original idle PNG.
A six-stride excursion ascends about 97 pixels, not the full screen.
When enabled, occasional attempts may also start during free idle
time near an unobstructed edge. The original silver artwork and local
head pose parameters are unchanged; the whole body rotates for climbing.

The new Node renderer reuses the asynchronous single-flight worker.
Python validates timing, phase, planted-paw count, exact expected
vertical displacement and PNG dimensions before pairing the frame
with the overlay position. Bounds and anonymous window geometry are
rechecked throughout. Dragging, focus, quiet, disabled roaming, coat
changes or changed geometry cancel safely; a raised pet uses existing
fall physics. Missing Node/canvas disables climbing without disabling
normal movement. Climbing is off by default and uses the existing
Node setup; no new art or dependencies.

The original Stage 15 was a stylized side-view screen-edge motion
(later refined in Stage 15.1 below), not a complete window-top transfer. Real window-side
climbing, cresting/landing on a window, icon discovery and balancing
remain separate stages. Native Windows ARM64 visual/performance
testing is still required.

## AI voice input — optional Windows microphone

Open Talk and click **Speak**, wait for the listening indicator, and say one
short English sentence. Review the recognized draft and click **Send** to
use the normal pet command or local LLM path. Click **Cancel mic** or close
the Talk window to stop. The 18-second process deadline also releases the
microphone. No always-on listener, sound files, network speech API, or new
Python packages are used. Windows PowerShell loads the installed desktop
System.Speech English dictation engine; this is independent of Ollama.
If the local speech recognizer is missing, check Windows Speech language
settings and microphone permissions. Typing remains available. Native
Snapdragon ARM64 microphone quality and recognizer availability have not
yet been verified; Windows CI checks the script syntax and mocked inputs
without accessing a microphone. This feature recognizes speech; it does
not produce spoken replies.

### Optional Whisper upgrade

For more robust English transcription, install `sounddevice==0.5.5` using
the same Python interpreter as Cute Kitten. Download an ARM64 CPU
whisper.cpp release from its official GitHub releases page, extract all
files to `tools/whisper/` (a `Release/` subfolder is supported), and place
`ggml-base.en.bin` from the official whisper.cpp model repository directly
in `tools/whisper/`. `ggml-small.en.bin` is also supported and preferred
if present. No downloads occur automatically. The Speak button uses
Whisper when both files and sounddevice are present; otherwise it uses
Windows speech recognition. Wait for the Listening indicator, speak
for up to six seconds, then review and send the transcript. The mic is
not always-on. The worker transcribes a temporary WAV locally and
deletes it and the transcript on completion or cancellation. No speech
training or native microphone testing is performed by CI.

## Stage 15.1 — Natural screen-edge climbing

The edge climb now approaches on the floor, crouches, reaches the edge
with the forepaws and uses a hind-leg push before the climbing gait.
World-space paw targets stay fixed during stance; inverse kinematics
articulates the calibrated limbs, with paw swing arcs, a leaned body,
and subtle shoulder/hip weight shifts. The descent reverses the mount,
and the original idle endpoints and head pose parameters remain intact.
The mount lasts 2.55 seconds; the bounded ascent height is unchanged.
This is contact-constrained kinematic motion, not rigid-body force or
friction simulation. Real window-side climbing and cresting remain
separate tasks. Tests cover contact continuity, joint lengths, support,
phase seams and original-art PNG bounds.

## Stage 15.2 — Anatomical screen-edge climb
The same artwork is articulated using the supplied wall-climb storyboard
as a motion reference. Front paw anchors now sit higher than the shoulders;
the pelvis and shoulders move independently, the spine extends/contracts,
the neck has a climb-only counter-rotation, and the original tail contour
and markings bend toward gravity during the wall hold. The near forearm
uses the existing rig/palette and passes in front of the bib. Retime the
mount so at least two paws are in contact at all times (three on the wall
gait); the original idle endpoints, dimensions, ascent height, and ordinary
head animation are unchanged. No replacement images or motion packs.
This remains a stylized kinematic simulation; jumping, physical friction,
slips and window cresting are future work.

### Stage 15.3a — Hind-leg bracing refinement
During the floor-to-wall reach, the pelvis rises independently before either
hind paw leaves its floor anchor, visibly extending the rear limbs. The
hind paws then sweep forward under the pelvis before lifting to wall grips,
avoiding the previous near-singular hock collapse. Mount-only contour and
paw-cuff articulation follow the same existing hip, knee, hock and paw
landmarks and fade back to the unchanged Stage 15.2 wall gait. All original
art files, head parameters, timing, rise, joint lengths and support rules
are preserved. This is still a kinematic push/tuck, not a force simulation.

### Stage 15.3b — Tucked wall-climbing stance
Once the hind paws have pushed off the floor, the pelvis moves closer to
the wall and rear wall anchors are calibrated slightly higher. The hind
knees remain flexed toward the belly, with extension available during
each push. The adjustment enters after the existing floor brace and
preserves wall footholds, joint lengths, ascent height, gait timing,
forepaw motion, head tracking and source artwork.

### Stage 15.3c — Optional jump-and-grip mount
The approved step mount and tucked wall gait remain the defaults. With
desktop physics and screen-edge climbing enabled, use `climb jump`,
`climb jump left`, `climb jump right` or **Try jump-and-grip climb**
in the pet menu. The alternate mount uses a bounded 18 px parabolic lift
(1.12–1.45 s) as the floor approach converts to a short hop; the first
forepaw grips at 1.45 s and the second at 1.58 s. The hind paws sweep around the hips after takeoff, tucking clear of the
floor and gripping the wall directly at 2.14 and 2.24 s. They never
return to a floor brace during the jump. From 2.24 s the pose is identical
to the step mount; descent always uses the original grounded return.
Only the explicit hop request is permitted to report zero or one planted
paws in the corresponding time windows. Clearance, cancellation, PNG
bounds, original artwork, head tracking, and all wall gait behavior are
preserved. This models a small ballistic displacement with IK, not a
rigid-body force/contact solver or automatic wall-top transfer.

### Stage 15.4 — Experimental window-top transfer

With desktop physics and climbing enabled, type `climb window`,
`climb window right` (facing right into a left window side), or
`climb window left` (facing left into a right window side). The pet menu
also offers **Climb onto window top (experimental)**. This is an explicit
request only; autonomous screen-edge behavior is unchanged.

The controller selects a clear, floor-adjacent visible window whose top is
reachable by 3–12 calibrated strides (approximately 231–421 px above the
taskbar floor). It walks to the side, uses the original step mount, ascends
to the lip, hooks forepaws over it, repositions hind paws, pulls up, and
walks forward until the complete ordinary overlay fits on the actual
visible window surface. The original idle frame is restored at the exact
landing coordinates; ordinary physics owns the window support again.
The crest has calibrated cubic body control points and independently
tracked foot contacts; the landing walk keeps at least three paws planted.
The worker pairs every PNG with validated horizontal and vertical offsets.
The target must remain geometrically unchanged and unoccluded; if it moves,
closes or is obstructed, the climb cancels and uses normal falling physics.
Only anonymous window rectangles are read; no window is moved or clicked.

This is a deliberately conservative, kinematic first window-side climb.
Floating windows, obscured/narrow ledges, high windows, icon climbing,
automatic window climbing, and a physical friction/force solver are not
included. The original artwork, ordinary head tracking, step climb and
jump-and-grip climb are unchanged.

### Stage 15.4a — Smoother lip pull and hind-leg tuck
The wall-to-top paw transfers now use single rounded, continuously moving
Bezier paths instead of stopping at an intermediate corner waypoint.
Hind paws lift away from the wall, tuck under the hip, then clear the lip;
slightly earlier staggered rear footholds let the supporting leg push
while its partner swings. The body control points were recalibrated
offline for reduced acceleration and comfortable knee bend. All planted
anchors remain stationary, original limb lengths and the 3.2-second
crest duration are unchanged, and the corner, final idle pose and
window geometry remain identical. Early overlay framing was adjusted
to avoid clipping as the body lifts. No artwork or runtime dependencies
have changed.

### Stage 15.5 — Natural window-to-floor leap (experimental)
With desktop awareness and climbing enabled for the silver kitten, use
the existing **Jump down** menu action or type `jump down` while standing
on a visible window ledge. A suitable side must offer a clear corridor
to the desktop floor, enough headroom, and a 160–540 px drop. The ordinary
legacy jump stays available when experimental climbing is disabled.
The kitten walks to the edge on individually planted paws, lowers its
body, drives off its rear paws, then flies along a constant-gravity
trajectory (42 px apex, 1500 px/s² gravity). It pitches forward in the
air, tucks the hind paws and extends the front paws, touches down
front-first, brings the rear paws down within 0.16 seconds, compresses
the four limbs, and recovers to the exact original idle frame.
The trajectory is paired with the same original live rig PNG rendering
and validated by the controller; it does not simulate injury, friction
or a rigid-body collision solver. A moving, closed or newly obstructed
window cancels to the existing normal physics. No automatic window
leaps are introduced, and all prior climbing poses and artwork remain
unchanged. Window information is read-only geometry.

### Stage 16 — Autonomous window adventures
With desktop awareness, experimental climbing, autonomous exploration and
intelligent exploration enabled, the existing scheduler can select the
approved window ascent and natural jump down without user commands or
LLM calls. The planner remains separate from speculative graph links:
only actual validated window rectangles and existing motion controllers
can initiate a window adventure. An ascent requires sufficient energy
(65+) and food (45+), an approach within 320 px, a clear climb corridor,
and a verified natural return route from the landing ledge. Candidates
are scored by coarse anonymous visit/favorite memory, height, approach
distance and climb cost. The chosen target is revalidated by the motion
controller, including return availability when geometry changes.

After landing on a ledge the kitten can rest and resume its usual idle
behaviors for at least 35–55 seconds; on the next eligible exploration
tick it prefers a validated natural jump to the floor. Completed climbs
and descents record coarse visits, and new uphill adventures are
limited by a 120-second cooldown. Explicit `explore now` may bypass the
uphill cooldown but not energy, food, reach or geometry checks. Existing
focus, quiet, dragging, movement, toy and interaction cancellation
rules still apply; disabling autonomous or intelligent exploration
cancels an in-progress autonomous adventure. Ordinary walk/jump
journeys stay available for other routes. No icon traversal, new
artwork, AI planning, new dependencies, or persistent window identifiers.

## Stage 17 — Optional desktop icon stepping stones

Enable desktop awareness, intelligent exploration and autonomous exploration, then use `icons on` (or the right-click menu). Wait a few seconds for the read-only desktop scan. `icons status` reports usable item count; `icons now` requests a safe excursion when idle. `icons off` opts out immediately. Normal autonomous trips may occur after the cooldown without a command.

Explorer's desktop ListView is located by native window class; UI Automation reads only immediate ListItem bounding rectangles, not filenames, paths, selection, content or input. A single background scan every four seconds (five-second timeout) expires its cache after nine seconds; missing or inaccessible geometry means no new usable perches. The current Windows primary work area and visible window occlusions are checked every sync. Small item bounds (<72 px), covered icons, screen-edge items and paths lacking clearance are deliberately excluded, preserving the full-size artwork and existing head. The Windows desktop's real item bounding rectangle (including its layout width) is the virtual perch; it is not a real physical object.

The bounded planner chooses up to three ascending icons with both directions of every ballistic arc validated (height <=175 px, horizontal gap <=225 px), then retraces the route to the taskbar. Arrival, anticipation and recovery use existing jump frames, never rescale or redraw the kitten. Ordinary window jumps, walks, toy play and dragged drops cannot use icons as platforms. A lost icon, disabled mode, changed window geometry or interrupted trip cancels future hops; if necessary the usual gravity fallback lands on the floor or a real visible ledge. Coarse visit memory records the highest spot and return; no icon identities persist. This stage is a standalone icon excursion, not yet an icon-to-window transfer. Existing Stage 14B multi-window jumps and Stage 16 window adventures remain available. Native UIA discovery must still be checked on the user's Windows desktop; mocked geometry tests and PowerShell parsing do not establish live shell accessibility behavior.
