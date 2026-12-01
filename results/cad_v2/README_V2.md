# ME315 Contact Rig V2

Created as a new native Fusion design, **ME315 Contact Rig V2**, in the existing **Me 315 Project**. Original V1 was not saved over.

## Files

- ME315_Contact_Rig_V2.f3d: editable native Fusion assembly with sketches, features, cosmetic M3 threads, rigid upper group, vertical slider joint, and hidden steel/aluminum pin alternatives.
- ME315_Contact_Rig_V2.step: visible assembly, 16 solid bodies including reference heater leads.
- Lower_heater_block.step, Upper_block.step, Specimen_pin_8mm.step: individual machined-part geometry. The pin geometry is shared by all three materials; make two per material.
- Four DXFs: left guide, right guide, sliding press plate, and load-cell mounting plate. DXF units are millimetres; sheet thickness 3.175 mm. No bends.
- ME315_Contact_Rig_V2.png: actual CAD viewport preview.
- V2_final_checks.json / V2_geometry_checks.json: geometry checks. Initial thread warnings in the geometry report were resolved in the final report.

## Dimensions and construction

| Item | Dimension / requirement |
|---|---|
| Both aluminum blocks | 25.4 x 25.4 x 17.78 mm |
| Specimen diameter | 8.000 mm nominal |
| Exposed length, each pin | 19.05 mm |
| Overall pin length | 27.96846 mm |
| Pin blind hole | 8.05 mm nominal; 6.5 mm full-diameter depth plus 118-degree drill point |
| Pin tip | 118-degree included angle, matched to seat |
| Pin cylindrical engagement | 6.51502 mm at conical seating |
| Thermocouple holes | Two 1.5 mm radial blind holes in each pin; nominal radial depth 4 mm to pin centerline |
| Thermocouple centers | 2.5 and 14 mm from the flat pin-to-pin interface; 11.5 mm apart |
| Cartridge | Linked commercial 6 x 20 mm, 12 V / 40 W |
| Heater bore | 6.05 mm through-bore, centered in plan under pin; axis 4 mm above block bottom |
| Pin-tip / heater-bore web | 1.83654 mm minimum nominal geometric separation |
| Load cell | Original supplied 25 x 18 mm geometry retained, cable directed to front |
| Load-cell attachment | Original three holes on 20 mm PCD; plate uses 3.4 mm M3 clearance holes |
| Block / guide attachment | Two M3x0.5 tapped holes per block side, 8 mm depth; y = +/-8 mm, z = 10 mm |
| Upper mounting plate | 25.4 mm square x 3.175 mm; four M3 flush-head screws into top block |
| Upper screw heads | 5.6 mm diameter, 90-degree countersinks; secondary machining after laser cutting |
| Guide plates | 32 mm deep x 110 mm high x 3.175 mm; large viewing pockets and vertical slide slots |
| Guide spacing | Four 0.3 mm spacing shims at lower mounting screws; 0.3 mm clearance per block side |
| Slide tabs | 10 mm deep in 10.4 mm slots; 0.2 mm clearance per side |
| Slider joint | Vertical Z motion, nominal +/-6 mm. Downward movement assumes specimen deformation, which is not simulated. |

## Manufacturing and use notes

Use the native Fusion model as the editable master. Most dimensions are represented by sketches and feature sizes; named user parameters are included, but not every sketch/placement is linked to them. For a change to overall layout, update related features and placements together.

Finish the pin contact faces flat and square to the pin axes; use a consistent surface finish between experiments. The proposed 8.05 mm pin bore and 6.05 mm cartridge bore need trial fits against the actual parts. Laser cutting produces the flat profiles and clearance holes; tapping, countersinking, and final deburring are secondary operations. M3 threads are cosmetic Fusion thread features, not modeled helical cuts.

The load-cell mounting screws enter from below the mounting plate. Matching pockets in the top block clear their heads. The sliding plate bears directly on the load cell's upper face. Press force must enter centrally through this plate and the sensor, and the guides must remain free to slide. Verify arbor-press ram/tool clearance between the guide tops. Fasteners are specified by their holes; screw hardware is not modeled.

No thermal spacer is included. The load-cell listing specifies an 80 C upper operating temperature. The geometry has been checked for solid-body interference; there are no detected overlaps in the nominal visible assembly. This is not a structural validation or a certified 1-ton load rating, particularly for the thin web above the heater and the cross-drilled specimen pins.
