# ME315 Rev B - manufacturing package

This package uses the final inward front/back guide plates. It does not include the removed guide pads. The working thermal-rig assembly is separate from the printable tooling.

## Laser cutting - INCH FILES

`DXF_Inches` contains eight unique profiles and `CUT_LIST_INCHES.csv`.

- Seven aluminum sheet profiles: left/right patterned sides, front/rear frames, load-cell mounting plate, sliding press plate, and bottom mounting plate. Cut one of each from **0.125 inch aluminum**.
- One spacing-shim profile: cut four from **0.011811 inch / 0.30 mm aluminum shim stock**. This is not a 1/8 inch sheet part; equivalent purchased shims can be used.
- DXF coordinates are truly converted to inches, and `$INSUNITS=1`. Import/cut at **1:1 inches**. Do not apply another 25.4 scale conversion.
- Files contain only closed outlines and through-hole cut geometry. Countersink outlines, dimensions, labels, and centerlines are excluded.
- The sheet drawings show the countersinks as secondary machining instructions. The bottom plate needs countersinks on two different faces. The load-cell mounting plate needs four corner countersinks on its load-cell face.
- Some DXF coordinate views are rotated or reflected by Fusion's face projection. These are flat profiles; the wire notch belongs at the lower end of the front frame in the assembled rig. Follow the assembly orientation, not the page orientation.

## Drawings and editable CAD

`Drawings/ME315_RevB_Fabrication_Drawings.pdf` is a 14-sheet ANSI B (17 x 11 inch) set:

1. Assembly and part index.
2. Lower heated aluminum block.
3. Upper aluminum block.
4. Common specimen pin, two per material: steel, aluminum and brass.
5-12. Eight sheet/shim part drawings and secondary machining instructions.
13-14. Block-guide datum locations and pin thermocouple jig instructions.

The three machined-part sheets are also supplied as individual PDFs. Primary part dimensions are inches, with exact metric drill/fit references and metric M3 thread callouts. Printed-jig setup dimensions are explicitly labeled millimeters. Dimensions are nominal; no general fit tolerance is implied by the number of decimal places. Keep the 8 mm specimen diameter metric; a 5/16 inch rod is a different size.

`CAD` contains the editable rig assembly in Fusion format, the neutral assembly STEP, and individual lower-block, upper-block and specimen STEP files. Purchased heater/load-cell geometry is retained; no machining drawings are needed for those supplied items.

## Printable locating / spotting guides

`Print_Guides` contains seven **millimeter STL files**, a separate editable Fusion file, a STEP file, a preview and the two instruction sheets. The STLs are already oriented for printing; do not scale them into inches.

| Files | Purpose |
|---|---|
| J1_Pin_Seat_Guide | Locate centered pin seat on either block. 8.25 mm printed guide for the nominal 8.05 mm bore. |
| J2_Four_M3_Holes_Guide | Locate the four M3 tap-drill holes on the lower base face or upper mount face. |
| J3_Load_Cell_Relief_Guide | Locate the three upper-block bolt-head relief pockets. |
| J4_Heater_Bore_Guide | Locate the lower heater bore, centered horizontally and 4 mm above the block bottom. |
| J5_Side_M3_Holes_Guide | Locate the pair of M3 tap-drill holes on each opposite side of the lower block. |
| J6_Pin_TC_V_Block + J7_Pin_TC_Guide_Cover | Clamp an 8 mm pin against its flat contact-face stop; locate the two thermocouple holes at 3 and 8 mm from that face. |

Suggested printing: PETG, 0.20 mm layers, at least four perimeters, solid guide floors; 100% infill is suitable for these small locating tools. Print cap jigs with their broad closed face on the bed and socket opening upward. Print the V-block base flat on its bottom and the cover flat on its broad face with feet upward. No support geometry is supplied.

The block sockets have 0.30 mm clearance on the opposite X/Y sides. Seat the workpiece against the two **X0/Y0 datum walls**, identified by the external corner notch; clamp it there. Do not allow the block to float centered in the clearance. Fit-test one cap before printing all five.

For the pin jig, clean/tap the four base pilot holes and the cover clamp pilot M3x0.5. Use four M3x16 screws to attach the inverted cover, with a gently tightened short M3 clamp screw to hold the pin in the V. The cover has 1.7 mm spotting guides for the 1.5 mm drill. Set final hole depth from the actual pin surface, not from the printed cover.

These printed holes are clearance locating guides, **not hardened drill bushings**. Use them for locating/light spotting, then finish on a drill press/mill with the guide removed, or fit appropriate metal bushings. Clamp the jig and workpiece; do not hold them by hand while drilling. Test fit and hole location on scrap first. All tooling is for cold, unloaded parts and must be removed before heating or applying test force.

## Checks

All eight DXFs have closed cut contours, inch coordinates and inch unit metadata. The base and mounting-plate hole diameters were checked to exclude the countersink diameters. Fusion import scale results are included in `Checks/dxf_fusion_roundtrip.json`. Every STL has a closed manifold mesh, positive volume, the expected through-hole topology, and the intended millimeter dimensions. The printed tooling has not been physically test-fitted. The thermal rig has not been structurally or thermally qualified by this manufacturing package.
