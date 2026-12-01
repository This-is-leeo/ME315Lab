# ME315 Contact Rig V2 Rev C - CAD review only

Saved separately in Fusion as **ME315 Contact Rig V2 Rev C**. Rev B is preserved. This review package contains editable Fusion CAD, STEP, three views and geometry checks. **Drawings, laser DXFs and printed drill guides have not been revised; those updates wait for user verification of this CAD.**

## Requested changes

- All fabricated sheet plates and corner washers are **1/16 inch (1.5875 mm) aluminum**.
- Both blocks have centered **5/16 inch (7.9375 mm), flat-bottom pin seats, 6.5 mm deep**.
- Exposed specimen bodies remain nominal 8 mm, with **15 mm exposure** and the two 1.5 mm TC holes **3 and 8 mm from the contact face**. The embedded flat-ended shank is shown at nominal bore diameter as a fit reference; the final lathe fit/tolerance is intentionally unspecified.
- **Eight hexagonal openings per side are retained**, reduced in size/adjusted in position to preserve material. The front/rear viewing windows are narrowed to cover the side-plate edges in a straight front view. The exposed pins remain visible.
- Three upper load-cell taps and three corresponding countersunk slider holes are represented on the confirmed **20 mm bolt circle**, with the same clocking as the bottom pattern.
- Fabricated sheet profiles have a checked **4 mm minimum remaining web**, including edges around the modeled countersinks. Commercial nut/screw details are excluded from the sheet-cut rule.

## Details to review

- The main frame is **53.4 mm wide and 114.5 mm high**. The unchanged base remains 65.4 mm square. The frame was enlarged to fit broad corner-joint shoulders and meet the material-spacing requirement.
- Side-plate corner nut access uses **12 mm OD M3 washers**, standard nuts and M3x10 screw references. The pocket shoulders are at least 4 mm in both directions. Hold the nut with a wrench during assembly; the larger pocket is an access pocket, not a tight anti-rotation hex pocket.
- Four **7.5 mm spacing sleeves**, OD 11.5 / ID 3.4 mm, connect the side plates to the lower block. Their block tap locations move to Y = +/-6 mm. M3x16 side screws provide about 6.9 mm block engagement through sheet and sleeve; these four screws are not modeled.
- The lower load-cell mounting plate uses **three** relocated top-block attachment screws alternating with the three load-cell screws, instead of the previous four closely spaced block screws. This gives six separated holes and the required web.
- The slider includes broad shoulders that maintain approximately **0.3 mm lateral guide clearance** despite the wider frame. The upper compression stack and nominal +/-6 mm Z slider travel are retained.
- The front/rear guide faces still clear the 25.4 mm blocks by **0.125 mm nominal**. The upper crossbar sits at Z=50 to 58 mm, maintaining block overlap while clearing the enlarged mounting plate throughout the nominal travel.
- The base's four outer mounting holes change from the earlier M4 size to **M3 countersunk holes**. This retains a flush base attachment with countersinks that fit inside the thinner 1/16 inch stock. The four inner base-to-block M3 attachments remain.
- The purchased load cell's upper M3 tap depth is shown as an **indicative 7 mm**, matching the old bottom-hole reference geometry. Verify actual usable depth before selecting the top screws. The load cell is supplied hardware; the model does not instruct machining it.

## Verification

- Hybrid Design; every physical part/reference item has a component, with no root-level bodies.
- All 45 components contain valid solids. Four alternative steel/aluminum specimen components are hidden; the brass pair is active.
- All 15 sheet components measure 1.5875 mm thick.
- Native checks confirm the flat pin seats, specimen exposure, TC positions and three upper load-cell holes.
- No positive-volume component interference in the nominal assembly.
- Profile checks include material between neighboring cuts, cut-to-edge distances, and the local nut-pocket and slider-shoulder dimensions. Results are in `web_checks.json`.

This is a geometry review, not a structural or thermal qualification. Final machining/laser drawings and jig fit checks follow CAD approval. Earlier Rev B manufacturing files do not describe this revision.
