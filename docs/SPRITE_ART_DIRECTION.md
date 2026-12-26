# Caelum Argenteum - 3D models, realistic materials and sprite art direction

Documentation version: **5.18.126** - 2026-12-26.

## Adult silhouettes (#1155)

Keep a clear waist, hip and chest line on adult women and a broader, squarer shoulder and trunk line on adult men. Carry the fit through the cloth, social rig, armour and creator views. Preserve the face, joint placement, hands, weapon contacts and gameplay dimensions. Inspect both sexes in the same lighting from the front, profile and back, then check the clothed and armoured poses in motion. Keep children and nonhuman forms with no established adult sex distinct.

## Approved 3D reference checks

Use these checks with the material, street and review criteria below.
The approved cast in [ASSETS](ASSETS.md#518110---character-materials-1121)
shows how to apply them to existing characters.

| Inspect | What to keep in the rendered model |
| --- | --- |
| Head and creator | Seat the head on the shoulders. Match the active face, hair, skin, proportions and equipment in creation and play. Check the profile of each nose and the separate eyes seated just inside their sockets, including eyelids and a little relief. Carry matte skin through the ears, neck, nape, fingers and knuckles. |
| Adult variants | Preserve eight faces spanning young adults to elders and eight hair or coat styles per sex for humans, Caelith, goblins and the approved beast forms. Check distinct hairlines, locks and strands in silhouette. Follow the direction of each species' coat. Keep the jaguar's rosettes in its existing texture. |
| Cloth and accessories | Use the playable clothing and current merchants as references. Fit woven cloth to the folds. Let ponchos drape over the shoulders, fit collars around the neck and follow satchel straps around the body. Preserve the approved merchant cuts without reintroducing the rejected front plates. Keep Palomo's pigeon profile and subdued feathers. |
| Equipment and combat | Place fingers and thumb around the handle. Check wrists, sleeves and both points of contact on two-handed weapons through rest, movement, wind-up and impact. Wear the giant gauntlets on both hands. Keep shotgun barrels side by side and the dagger blade thin. Inspect worn edges, grain, leather and metal without repeating zigzags. |
| Enemies and wildlife | Use Mandinga and Zupay for threatening brows and expressions, detailed hands and travel of the surface with the pose. Compare bandits and guards to the approved NPC faces and fabrics. Check feathers and fur while running, chewing or biting where supported. |

Check the source mesh, material slots, selected skins, held pose and the
bindings the engine actually selects. After rebuilding an upstream bank,
reapply the dependent exporters in [ASSETS](ASSETS.md) and compare their
ledgers. Inspect representative lighting in a scene and use a private
turntable for front, profile, back and close views. Preserve the working
fallbacks. Keep isolated test rooms out of game packages.

## 5.18.110 - Character materials (#1121)

For Mandinga, the road bandits and the mansion cast, use the current 3D standard below across idle, movement and combat. Attach facial detail to the skull and digit detail to the hands. Verify both sides of the head, including the nape and projecting ears. Keep Caella's cheek pieces against her face, Ronnie's lilac skin, Rulo's bear coat and Argento's silver hair. Match each sleeve to its weapon hand. Recheck the normal and painted sprite bindings after regeneration.

## Current 3D art direction (#1107, 2026-12-22)

The author approved the direction of the recent scenery and asked for the
same level of material realism on shopfronts, port guards and giant rats.
Use the playable characters, the bestiary and the regional streets as the
visual references. In normal hardware rendering, build characters, animals,
buildings, transport and substantial props in three dimensions. Let the
silhouette, volume, animation and contact with the world carry the form.
A material supplies the surface. A full-body billboard cannot substitute
for those views. Keep sprite artwork for supported fallbacks, interface
graphics, deliberate painted signs and other planar details.

### People, creatures and materials

- Check facial proportions in profile. Model the nose, brows, ears and the
  slight relief of the eyes within the sockets. Carry the same skin across
  the neck, nape, ears and hands. Keep the range of adult faces, distinct
  hairstyles, hairlines and readable strands. The creator must show the same
  appearance and scale as the assembled character.
- Match the size and direction of fibres to each surface. Use wool and linen
  folds at garment scale, finer threads on close inspection, worn leather,
  wood grain along handles and restrained patina on brass. Reject repeated
  sawtooth highlights, bright plastic skin and mirrored seams across a face.
  Preserve the established guard coat, trousers, cap and face identities.
  On defenders keep the adult portrait UVs, eyelids and nose geometry intact.
  Fit the cap to the tucked head and move the fingers, sword and cuff together.
- Follow the anatomy with animal hair and feathers. Separate guard hairs,
  muzzle fur, bare ears, whiskers and nose. Do not overlay duplicate spots
  or rings on an already patterned coat. Keep surface coordinates attached
  through walking, chewing, attacks and falls. A lighting ramp stored in a
  UV channel must be separated from the surface coordinates before adding
  detailed fibres. Check a moving subject from multiple camera angles.
  For biting animals, anchor the lower teeth and tongue to the jaw and keep
  the palate and upper incisors on the skull. Inspect the silhouette in
  profile and the throat from the front. Check closure on the damage event.
- Keep a relaxed grip on the handle and check both hands on two-handed
  weapons. Fit gauntlets around hands. Retain the approved contact points
  and joint motion of moving machines, weapons, shields and clothing.

### Streets and landscapes

Use nineteenth-century Argentine references for the climate, street and
materials. Match houses and shops to the skyline, with limewash, brick,
shutters, transoms, cornices and roofs fitted to the parcel. Use hand-painted
trade lettering, timber frames and restrained ornament. Frame the entrance
so the board remains legible and the counter remains reachable. Leave doors,
windows, yards, native collision and interaction points usable.

Keep distant trees below the scale of hills. Distinguish local species and
rock types by structure, branching and weathering. Use the approved six
forms per tree species, stone type, house family and shared shrub. Support
transparent leaf sprays with woody geometry. Check vegetation from above,
from the side and against bright and dark skies. Follow the catalogue for
regional plant identities, including introduced urban specimens.

### Review and delivery

Compare the previous and proposed surface on the same pose at the same
distance and lighting. Inspect close detail, ordinary play distance and
a moving or rotated model in GZDoom 4.14.2. Check a real street or encounter
as well as the isolated gallery. Verify that the materials stay aligned
and that old saves acquire the intended presentation once. Record which
rendering mode was tested. Keep the original art, prompt or attribution,
editable mesh source and deterministic generator in the provenance chain
described in ASSETS. Keep manual acceptance separate from build checks.

## Folklore model reference handoff for #453 (2026-11-12)

The author supplied 58 folklore concept images and prefers 3D models where
feasible. ASSETS and assets/bestiary/CATALOGUE.json own provenance and identities.
Use these references for anatomy, silhouette, materials and recognizability;
retain the seven canine heads of Teju Jagua and the distinct shapes of each
creature. Do not replace them with generic demons or unrelated primitives.
Retain editable mesh/material/animation sources and verify real in-engine
rotation and animation before claiming 3D completion. A PNG billboard or a
promotional render alone is not a finished model. The reference import neither
replaces accepted actors nor authorizes new statistics or playable races.

The #455 Nahuelito pilot (5.16.3) now supplies a real mesh and 40 idle/swim
frames, with source/control data and native evidence in ASSETS. It remains an
unintegrated derived model pending CA455-VIS-01; the reference's conceptual
approval does not certify this mesh, aquatic behavior or the other 57 models.

## Port wardrobe brief for #423 (2026-10-29)

The author approved guards and the four prisoners: period dark-blue jackets,
gray trousers and caps for guards, with existing face variants; recognizable
prisoner bodies/faces and distinct clothing without secret faction insignia.
The implementation shares guard modules and applies finite prisoner cloth
palettes. It does not replace owned equipment or expand #387 worn views.
Representative source/registration boards are in assets/source/art/port_597;
engine captures are in validation_597. CA423-01 (origin 5.9.7 / #423) received
explicit author acceptance on 2026-10-30; HISTORY records the confirmation.

This is the artistic brief for generating and reviewing sprite artwork. Damián
Curti requested this dedicated canonical document during issue
[#148](https://github.com/damiancurti/Caelum-Argenteum/issues/148). Read the relevant
section before commissioning, generating or editing sprites. A prompt is an
execution of this brief, not a new source of canon.

Author decisions take precedence. [ASSETS](ASSETS.md) owns resource inventories,
provenance and technical integration evidence; [SYSTEMS](SYSTEMS.md) owns gameplay;
[MAP01](MAP01.txt) owns story and character canon. This document owns the visual
requirements and reusable generation brief. Keep those responsibilities separate.

## Mate silhouette correction for #472 (2026-10-23)

The author accepted functional tests but rejected the hemispherical, rendered
mate appearance. Use painted sprites in inventory, preparation, crafting,
quick use and the world. Historical nineteenth-century references establish
closed ovoid/pear-shaped bodies and narrower mouths. Silver/gold-clad wooden
mates need readable chased vegetal ornament, rosettes and decorated rims;
the natural gourd stays modest. All retain the fixed bronze bombilla.
Use the owned painted inventory style, not procedural 3D projections. Record
museum references and their roles in assets/art_source/mate_sprites/PROMPTS.json.
The approved hemisphere is a simplified thermal calculation, not a visual brief.
The author accepted the corrected artwork under CA472-01 on 2026-10-23.

## Weapon continuity correction for #479 (2026-10-22)

The author rejected the new low-poly Book/Statuette replacements and specified
sprites like the existing weapons, explicitly including inventory sprites.
Preserve the accepted Book and Statuette designs and their inventory/crafting,
world and first-person artwork. Their gameplay role change does not authorize
redesigning those objects. Scepter, Orb, Censer and Effigy must match the owned
painted pixel-oriented weapon style in every view; use imagegen for newly
painted sources and deterministic processing for registration. Do not substitute
procedural 3D projections for the requested sprite style. Review inventory-scale
legibility and native grip/action transitions before the next author handoff.

Follow-up: the author accepted the other five corrected designs and requested
only that the Orb have no pedestal and be held like the Book. Preserve its
carved sphere and tier detailing; reuse the Book's open palm and let the sphere
float above it. Apply the same baseless silhouette to inventory/world sprites.

## Clothing brief approved for #387 (2026-10-21)

Use the 25 native garment identities in SYSTEMS: formal and warm formal, plus
casual/country/poor summer, midseason and winter outfits, hats, gloves and footwear.
The approved palette/cuts follow late-nineteenth-century Argentina: dark formal,
earth tones and wool for country clothes, faded fabric and patches for poor
clothes. Every garment needs its own sprites. Preserve body/sex/species identity
and supported sizes; adapt modular fit without changing gameplay mass or warmth.
The originally approved coverage includes world/worn, character preview and
first-person views. On 2026-10-21 the author postponed the unfinished worn,
preview and first-person clothing appearance until 3D character models exist.
Retain this brief for that later stage; current closure covers the accepted
object views and does not claim the deferred bindings or their visual checks.

The 5.6.7 object-art stage supplies individual inventory/crafting icons and
dropped-item billboards. Review the contact sheet in assets/art_source/clothing;
ASSETS owns its source prompts, hashes and export process. These object views do
not establish approval of unfinished worn/preview/first-person bindings or NPC
wardrobe assignments. CA387-01 passed on 2026-10-21 for the implemented object views.

## Navigation

| Need | Section |
| --- | --- |
| Overall appearance and reference selection | [Style and setting](#style-and-setting) |
| Approved customization | [Characters and choices](#characters-and-choices) |
| Reusable body, head and hair artwork | [Modular construction](#modular-construction) |
| Directions and movement | [Views and poses](#views-and-poses) |
| Hands and held equipment | [First-person artwork](#first-person-artwork) |
| A generation-ready specification | [Asset brief template](#asset-brief-template) |
| What must pass before delivery | [Visual review](#visual-review) |
| Current work versus accepted artwork | [Status and open details](#status-and-open-details) |

## Style and setting

The setting is independent dark fantasy inspired by nineteenth-century Argentina.
Characters should belong to that setting through practical clothing, materials
and restrained presentation. The existing painted sprites guide silhouette and value grouping for
software and interface artwork. In hardware views use modeled volume and
realistic surfaces with restrained contrast at normal play distance. Keep
the whole scene coherent. Avoid an isolated glossy finish, comic outlines
or photographic portraits pasted over a sculpt.

Use consistent, soft lighting for reusable modules. A head and its body must not
appear lit from opposite directions; avoid dramatic cast shadows that presume a
particular scene. Character identity comes from anatomy and silhouette as well
as color. Fine decoration that vanishes after downsampling cannot be the only
difference between choices.

Every reference has a declared role: style, species/anatomy, attachment geometry,
pose, equipment, or exact edit target. An armored Domingo reference does not
authorize painting its armor and weapons onto the unequipped player. Caella can
establish goblin features without making every goblin the same individual.
Do not introduce Doom artwork or assume that a development IWAD licenses its art.

For #209 the author specifically selects Domingo's poses and anatomical forms
as references, except his rear attack. The rear punch should follow the clear
forward extension/recovery idea of the Revenant without copying Doom pixels.
Preserve the player's simple clothing and the modular identity choices.

For the #283 3D pilot, the author subsequently requested polished human 3D
models as anatomy/hair references rather than close adherence to Domingo's
sprite proportions. Keep his identity/materials/equipment while improving the
volumetric head and hair. This does not retroactively revise #209 sprite work;
ASSETS and the pilot DESIGN.json record reference roles and CC0 provenance.

## Characters and choices

The following requirements record the author's #148 decisions, including the
2026-10-11 face/hair amendment and the 2026-12-13 expansion in #1031. They are requirements, not a claim that every
requested option has already been integrated or visually accepted.

| Character family | Body and skin/fur | Face and hair choices |
| --- | --- | --- |
| Human, male/female | Separate sex variants; natural skin tones appropriate to the setting | Eight adult faces and eight hairstyles per sex, six hair colors |
| Goblin, male/female | Separate sex variants; preserve the established pointed-ear species silhouette; natural skin tones | Eight adult faces and eight hairstyles per sex, six hair colors |
| Caelith, male/female | Separate sex variants; established Caelith anatomy; red, green or blue skin | Eight adult faces and eight hairstyles per sex, the same six hair colors |
| Beast Man, male/female | Wolf, bear, puma or jaguar; typical natural colors of that animal; sex body variants | Eight faces and eight species-specific coat styles per sex and form, three natural tones |

The current implementation briefs translate the requested length/curl variety
as short straight, long straight, short curly, long curly, close crop, high bun, low ponytail and side waves. They still require
visual review. Length and curl must remain distinguishable from front, profile and
back. Long hair should be a separate reusable component; do not paint a new
torso for each hairstyle. Keep the ear silhouette readable where the hairstyle
permits it. No unrequested accessory or hat is part of a hairstyle choice.

Approved hair colors for humans, goblins and Caelith are **black, brown, blonde,
redhead, gray and white**. Gray and white must be distinguishable, and color
changes must preserve the hair's shading and alpha. The Caelith RGB choice
applies to skin, not a restriction to RGB hair. Exact processed swatches belong
to the shared asset catalog, not separate constants in UI or gameplay code.

Each set of eight faces must represent eight recognizably different individuals, not one face
with different expressions. Different jaw width, cheek volume, nose shape and
facial proportions are useful art directions. Maintain the same attachment
envelope so the hair and body remain reusable. Exact face designs are subject to
visual review; these examples do not create named characters or biographies.

For #1033 retain the sculpted eyelids, eye curvature, nasal profiles, pointed
ears and animal silhouettes. The iris belongs on the eye surface. Skin and
directional fur must continue around the temples and nape. Animal muzzle,
nose leather and whisker pads use separate areas of the material study.
The jaguar's rosettes come entirely from its coat texture. Keep the whisker
pads distinct and leave the surface of the head free of raised rings.

The player's base outfit is simple clothing with no fixed armor or weapons
painted into the body. Preserve the approved plain shirt, trousers and boots
while changing face/hair modules. Cosmetic choices do not grant equipment or
change attributes. After creation, the editor may change tone, beast form where
applicable, face, hairstyle and hair color. Race, sex and profession remain fixed.
Pain and breathing voices follow saved sex automatically.

## Modular construction

For #736 (5.17.46), the author requested visual proposals before broad
conversion. The seven-family review surface is
[modular_proposals_736/review.html](../assets/source/art/modular_proposals_736/review.html).
It shows one male/female style example per family, not the complete face/hair
catalog. These concepts and their body/neck/ear proportions remain pending.
They do not replace owned references or prove native modular construction.

The author accepted the Domingo 3D prototype (#283) on 2026-10-15 and deferred
sprite-to-model migration to the V5.17 presentation roadmap in PROJECT. Future
3D characters must retain this modular principle: interchangeable weapon, shield,
armor, hair and face, compatible attachment points and reusable animation.
The fixed-surface pilot is a reference, not the final modular architecture.

Separate the reusable body/clothing, head/face, hair, exposed hands and equipment
where their variations are independent. Skin/fur masks and hair color masks must
not recolor clothing, eyes, weapons or other protected regions. Use transparent
modules with common attachment landmarks; inspect the assembled result as well
as each isolated part.

Do not generate the full product of race, sex, tone, face, hairstyle, hair color,
pose and equipment as complete character images. Reuse compatible modules and
apply finite palettes deterministically. Native composition metadata also has a
cost: validate registration count, loading and rendering before expanding it.
An efficient source catalog must not conceal an untested explosion in runtime
resources.

The current technical reference is
[`appearance_catalog.json`](../assets/generators/appearance_catalog.json).
It defines the world canvas, pivot, neck anchor, head sizes, poses and palette
data. Those are current integration parameters, not a universal resolution for
all future characters. Preserve physical-height agreement between the preview
and world; hair length must not change a character's physical height or stats.

Head sources should include a complete scalp and a short clean neck attachment.
Bald source heads are construction modules, not automatically an extra selectable
hairstyle. Hair sources must fit those scalp landmarks and contain only the
required hair pixels. If rear hair needs separate layering around the neck or
shoulders, specify front/rear modules explicitly before generation.

Keep original atlases, reference boards, exact prompts and output hashes in
`assets/`. Only runtime resources belong in `src/`. Preserve provenance for
retained and derived art. Python cutting, registration, masks, resizing and
packing are authorized technical processing; generators must be deterministic.
Use imagegen for newly painted artwork. Never silently replace approved source
art while preparing a candidate variant.

## Views and poses

World models turn continuously. Directional sprite fallbacks use eight consistent directions. The order for new turnaround
briefs is front, front-left 45 degrees, left profile, rear-left 135 degrees,
back, rear-right 225 degrees, right profile, front-right 315 degrees. Match the
actual native rotation registration before packaging; an atlas label alone is
not proof that the engine displays the correct side.

Specify rows, columns, cell dimensions and the meaning of each cell in every
atlas brief. Existing eight-view sources use four columns by two rows. The new
face candidate atlases use eight columns by four rows: each row is one face,
each column one direction. These are separate layouts; do not feed one to the
other's cropping code. Keep common scale, neck/foot baselines and transparent
gutters. Rotate the entire identity; do not repeat front views in side cells.

Preserve anatomical left/right, hand ownership of equipment, face identity,
haircut, clothing, material and proportions across views and frames. A pose must
not acquire an extra hand, duplicate a weapon, flip a shield between arms or
change the visible race. New faces and hairstyles must fit the existing idle,
walk, run, crouch, attack, pain, fall, death, rest and firearm pose families.

The initial #148 implementation has shared and rigged poses; it is not a fully
new animation catalog. Sitting/kneeling and held-firearm locomotion retain the
limitations documented in ASSETS until separately improved. Inspect those poses
when adding modules rather than describing them as newly authored animation.

The #209 revision replaces run/punch/death/sleep with authored pose sources.
Sleep is **supine**, with relaxed limbs, a supported head and consistent world
direction as the rest camera orbits. A side-rolled upright figure is not a
sleep or corpse pose. Death must visibly buckle and settle into an actual
fallen body. Four-phase running must alternate support/flight; punching must
articulate shoulder/elbow/forearm without moving neighboring trouser pixels.
Check the neck joint in every direction and posture, not only the standing
front. Seat contact follows character height and the furniture surface.

## First-person artwork

Hands belong to the selected character. Exposed skin/fur must agree with the
world and preview, including the animal-specific hand family for Beast Men.
Visible gloves depend on the actual equipped Hands-slot item. Broken gloves
remain worn; unequipped or boxed gloves must not hide the bare hand appearance.
The current shared brown glove presentation is not a new material-specific
wardrobe.

The author requires anatomically distinct female first-person hands (#209),
including humanoid skin, every beast form and worn gloves. Use proportion,
knuckle/wrist shape and silhouette; a recolor of a male hand is insufficient.
Keep hands functionally capable and consistent with the painted world body;
do not introduce jewelry, nail polish or decorative accessories.

Keep the accepted weapon shapes, sleeve framing, handedness, grip and shared
pivots when replacing hand components. Preserve the thumb/fingers in front of
the handle and the palm behind it. Blocking must show the appropriate held
shield and hand without duplicate fists. A face or hair selection does not
require new weapon sprites or a different first-person attack trajectory.

Use the accepted sword composition and equipment-specific source assets as
geometry references; exact layer coordinates, timing and alpha-bound pivot
rules remain in ASSETS and the integration catalog. Validate rest, attacks,
block transitions, reloads and returning to rest at runtime. Do not infer that
a pleasing standalone hand image will align with a held weapon.

## Asset brief template

Fill this brief before each generation batch. Link to this document and the
relevant catalog entries rather than repeating an entire history in a prompt.

```text
Issue and asset ID:
Status: candidate / integrated / author accepted
Purpose: world body / face / hair / first-person hand / equipment
Character family, sex and supported choices:
Reference paths and role of each reference:
Art direction: painted pixel-oriented dark fantasy, nineteenth-century Argentina
Identity/features to generate:
Invariants from the reference:
Module boundary and protected neighboring regions:
Views/poses, exact atlas grid and per-cell order:
Scalp/neck/wrist/grip/foot landmarks and alignment reference:
Palette target and protected colors:
Lighting and material:
Output: real transparent alpha, complete silhouettes, clear gutters
Exclude: labels, grid lines, scene background, cut-off parts, unrequested equipment
Planned deterministic processing and destination:
Visual checks and acceptance still required:
```

For an edit, name exactly what changes and what must remain untouched. For a
new component, describe its interface with existing art. Do not use labels or
painted checkerboards as a substitute for transparency. Record the prompt that
was actually sent, the tool used, reference hashes and the selected output.

## Visual review

1. Inspect every atlas cell for complete silhouettes, genuine alpha, correct
   direction, consistent scale and identity. Reject overlaps between cells and
   unexpected extra components.
2. Assemble representative combinations before multiplying outputs. Check scalp,
   ear, neck, hair/shoulder and wrist seams, including profile and rear views.
3. Compare faces and hairstyles at actual sprite scale. Four source portraits
   are insufficient if their differences disappear in the game. Check all six
   hair colors against each supported skin tone.
4. Compare creator preview, in-game cosmetic editor and world sprite through
   movement, crouch, attacks, rest and death. First-person hands retain their
   equipment-dependent appearance. Hair/face must not alter character scale.
5. Verify choices persist through cancel/confirm, save/load, restart, travel and
   another character's creation. These are engine checks, distinct from whether
   the author likes and accepts the artwork.

Static hashes and texture lookup checks establish integrity, not visual quality.
Keep outstanding author checks in `pending_test.txt`, and record confirmed
acceptance in HISTORY. Generated candidates are never automatically accepted.

## Status and open details

#209 repairs the subsequently reported attachment/animation defects and adds
female hand anatomy. The author accepted CA209-01 and CA209-02 on 2026-10-12
without qualifications. Source hashes and exact prompts are retained in
assets/source/art/appearance_5218/PROVENANCE.json; native checks and limitations
are in assets/validation_5218/RESULTS.md. The older #148 acceptance below remains
historical evidence, not automatic acceptance of this revision.

The #148 modular body/skin/fur/hands integration is delivered in
[PR201](https://github.com/damiancurti/Caelum-Argenteum/pull/201); CA148-01 passed
author acceptance on 2026-10-12, with merge and issue closure authorized. The author-requested four-face/four-hairstyle/six-color extension is
integrated through reusable face/hair modules and native eight-view
head registration. Agent inspection and engine evidence are recorded in ASSETS;
author approval is recorded in HISTORY. Further source generation must follow this brief.

The delivered face designs, hair silhouettes, attachment quality and processed
colors are included in that acceptance. Additional beard, eye-color, clothing
color or accessory selectors are not currently requested. A full new animation
set and a complete visible armor/weapon wardrobe remain outside #148's scope.
The earlier intermittent fullscreen cursor report is preserved in the diagnostic
record. Final author tests passed, without establishing a runtime cursor fix.
