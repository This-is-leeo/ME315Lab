# ME315 Contact Rig — V2 Rev B

Native Fusion document: **ME315 Contact Rig V2 Rev B**, saved separately from V2 in the Me315 project. Hybrid Design, timeline features, and a named component for each fabricated part. Heater body and reference leads remain together as one purchased component. Brass pins are visible; steel and aluminum alternatives are hidden.

## Revised geometry

| Item | Dimension or behavior |
|---|---|
| Aluminum blocks | 25.4 × 25.4 × 17.78 mm each |
| Specimens | Ø8 mm; 15 mm exposed each; flat contact faces |
| Pin seats | Ø8.05 mm, 6.5 mm straight bore depth, 118° drill point; matching pin cones |
| Thermocouple holes | Two Ø1.5 mm radial blind holes per pin, 4 mm deep to the pin axis, 3 and 8 mm from contact face |
| Heater | Ø6 × 20 mm reference, centered under pin; Ø6.05 through bore, axis 4 mm above lower-block bottom |
| Sheet parts | 3.175 mm aluminum, all flat, no bends |
| Main side plates | Smaller hexagonal windows, shortened to fit the inward front/back frames |
| Front and rear frames | Large viewing windows, with upper retaining crossbar and lower block coverage |
| Direct block guides | Front/back plates each moved inward 3.175 mm, leaving a 0.125 mm nominal gap to each block face; no extra pads |
| Frame height | 106 mm, with frame-corner fasteners at heights 22 and 100 mm to clear the blocks and moving slider |
| Base | 65.4 × 65.4 × 3.175 mm; extends 20 mm from every side of the 25.4 mm lower block |
| Base outer holes | Four Ø4.5 mm M4 clearances on a 50 mm square, 90° countersinks Ø8.4 mm on upper face |
| Base-to-block holes | Four Ø3.4 mm M3 clearances on a 19 mm square, 90° countersinks Ø5.6 mm on underside; lower block tapped M3 × 0.5 |
| Motion | Upper compression stack rigid group; nominal Z slider travel ±6 mm. Downward travel requires specimen deformation |

The front and rear plates directly overlap part of both block faces. The upper retaining crossbar covers an 8 mm band at the nominal position and retains partial overlap at the nominal ±6 mm upper-stack positions. The plates retain the blocks in the front/back direction while the side plates provide lateral alignment. The central specimen and wire regions remain visible. The frame provides guidance; the compression force passes through the sliding top plate, load cell, upper block, two pins, lower block and base.

## Files and fabrication

- `ME315_Contact_Rig_V2_RevB.f3d`: editable native assembly, including material alternatives and motion relationship.
- `ME315_Contact_Rig_V2_RevB.step`: neutral assembly with the active brass pair; 19 visible solid bodies.
- Individual STEP files: lower heater block, upper block and one specimen pin. Upper/lower specimen geometry is identical and positioned differently in the assembly.
- Seven DXFs: left/right side plates, front/rear frames, load-cell mounting plate, sliding press plate and bottom mounting plate.
- DXFs contain planar cut paths. Countersinks and threads require secondary machining. The load-cell mounting plate also has four Ø5.6 mm, 90° countersinks for its corner M3 screws; these are modeled in Fusion/STEP.
- `ME315_Contact_Rig_V2_RevB.png`: assembly preview.
- `RevB_final_checks.json`: native geometry and export verification results.

Suggested fastening, not modeled as separate hardware: eight M3×8 screws plus captive M3 nuts at frame corners; four M3×8 countersunk screws from the base into the lower block. Existing side-guide attachments retain M3 tapped holes and 0.3 mm shims. Select the exterior M4 mounting screw length for the supporting fixture. Verify screw head dimensions and countersink fit against purchased hardware before machining.

The 0.125 mm guide gap is a nominal CAD clearance, not a fit tolerance specification. Deburr sliding edges and check actual cut accuracy and thermal movement during fit-up. The load-cell geometry is retained from the original model. This revision has not been structurally qualified for a one-ton load or thermally validated.

## Completed verification

All native solid bodies are valid. Each fabricated part has its own component; there are no root-level bodies. Native specimen measurements confirm 15 mm exposure and thermocouple locations at 3 and 8 mm from the contact face for all three material pairs. The nominal assembled position has no positive-volume component interference. STEP and Fusion archive exports completed successfully.

**Drill jigs have not been created. They remain a separate last step pending user permission.**
