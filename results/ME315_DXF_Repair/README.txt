ME315 CONTACT RIG V2 - REV F

Open ME315_Contact_Rig_V2_RevF.f3d for the editable Fusion assembly.
ME315_Contact_Rig_V2_RevF.step contains the visible assembly, with separate parts.
DXF_inches contains seven REPAIRED AutoCAD R12 ASCII sheet-part outlines at 1:1 scale in INCHES.
These replace the earlier incomplete DXF files. Extract this ZIP before opening a DXF.
If the importer asks for units, choose INCHES. All outlines lie flat at Z=0, with the lower-left corner at (0,0).
RevF_Load_Cell_Detail.png shows the corrected load-cell arrangement without the frame.

REV F CHANGES
- The complete load cell is turned upside down: its former upper circular flange now rests on the lower support plate.
- Both former hexagonal horizontal plates are rectangular, with rectangular side tabs that enter the existing guide windows.
- The lower plate is solid, with no mounting holes.
- The upper plate locates the 25 mm sensor body with a 25.4 mm circular cutout.
- A 7 mm wide relief connects the circular cutout to the cable-side edge, clearing the inverted cable fitting.
- Neither new plate uses screws to attach to the load cell or upper block.
- The old rigid constraint between the sensor and upper block was removed so the inversion persists after recompute.

NEW PLATE GEOMETRY
Material: aluminum sheet, 1/16 inch (1.5875 mm) thick.
Main rectangle: 24.9 x 33.0 mm.
Overall span including the two side tabs: 33.4 mm.
Each side tab: 4.25 mm projection x 17.85196 mm width.
Upper circular cutout: diameter 25.4 mm (1.000 inch).
Cable relief: 7.0 mm wide (0.275591 inch), open toward the cable.
No countersinks in either new plate.

The upper plate is a locator. Press on the exposed sensor face through the opening; the sheet locator is not a load-rating claim.

VALIDATION
- Confirmed the sensor's vertical axis is inverted after Fusion recompute.
- Rechecked all modified parts against the other visible assembly solids: no overlapping volume above 0.01 mm^3.
- Fusion reports no feature errors or warnings.
- DXFs are extracted from the final solid outlines, including the upper circular arc and cable relief.
- Rev E remains open separately, preserving its prior unsaved state.

Original block, specimen, heater, frame, and frame-fastener geometry is retained.
Alternative steel/aluminum specimens remain available in the native Fusion file; STEP contains only the visible brass-specimen assembly.

DXF REPAIR VALIDATION
All seven repaired DXFs loaded and converted successfully through KiCad 9.0 dxf2idf (its independent DXF reader).
Verified every LINE/ARC contour closes and that the rewrite preserves every dimension and arc radius.
No splines, 3D faces, text, dimensions, or duplicate cut layers are included.
The upper locator circular opening remains exactly 1.000 inch in diameter.
AutoCAD R12 is used for compatibility with CAD and laser/CAM importers.
See DXF_Compatibility_Check.json for exact part dimensions and validation results.
