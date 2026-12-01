ME315 CONTACT RIG - REV G CAD REVIEW

OPEN THIS FIRST
ME315_Contact_Rig_V2_RevG.step is the revised 33-component assembly.
It includes exact analytic sheet solids, not a mesh. Import into Fusion
or another STEP-capable CAD application. Dimensions in the STEP are mm.
The Source_RevF folder contains the unchanged original native assembly;
it is an input for the rebuild script, not the revised native model.

REQUESTED CORRECTIONS
1. Reduce front/rear cage inside spacing from 31.0 to 25.8 mm around
   the 25.4 mm block: 0.20 mm per front/rear face instead of 2.80 mm.
   X inside spacing remains 25.40 mm because the side sheets mount
   directly against the unchanged lower block.
2. Align BOTH horizontal plates with purpose-sized guide windows.
   Main rectangle: 25.0 x 33.0 mm. Side tabs: 19.6 mm wide, with an
   overall tab span of 33.4 mm. Side guide windows are 19.8 mm wide;
   front/rear guide windows are 25.2 mm wide. Total lateral play is
   0.20 mm in both directions. The openings provide 4.0 mm upward
   opening travel plus 0.10 mm clearance at each end. The plates
   remain free to move vertically for the experiment.
3. Add a second frame alignment tab at the top of EACH side-sheet
   edge, mating with a corresponding front/rear slot. Lower tabs
   span Z 4.2-10.2 mm; upper tabs span Z 110.0-116.0 mm. Each mating
   slot has 0.20 mm total clearance in both dimensions.

OTHER MATCHING CHANGES
- Frame height is 120.1 mm, allowing a 4.0 mm ligament above the
  upper alignment slots. Sheet thickness remains 1.5875 mm (1/16 in).
- Corner screw/nut positions move inward with the front/rear frames;
  bolt heights and the narrow M3 nut-pocket dimensions are retained.
- An 8 mm wide front-frame channel clears the cable between the two
  plate guides. The top plate retains its 25.4 mm circular locator
  and 7 mm open cable relief. The inverted load cell is retained.
- Lower block mounting holes, blocks, pins, heater, base plate, and
  original component geometry outside the revised sheets are retained.
- Side guide rails are 3.0 mm wide; the upper locator's minimum
  corner ligament is approximately 3.18 mm. Existing small nut-pocket
  ligaments remain as in Rev F.

DXF FILES
DXF_inches contains seven individual sheet outlines at 1:1 INCH scale.
Use 1/16 inch aluminum stock. The six revised parts use R12 LINE/ARC
entities with continuous closed contours. The base DXF is unchanged.
Set units to INCHES explicitly if the importing program asks.
Dimensions describe finished edges; apply the machine's kerf offset.

CHECKS COMPLETED IN THIS SESSION
- 93 dimension, placement, tab engagement, slot-clearance, source-
  preservation, and component-count checks passed (fit_checks.json).
- All six replacement solids have closed, consistently oriented edge
  topology; STEP references resolve (exchange_validation.json).
- All seven DXFs imported successfully using a separate DXF reader
  (independent_dxf_import.json). Revised contour endpoints close.

CHECKS THAT ARE STILL PENDING
Fusion could not be launched or controlled in this session. The STEP
has not been independently imported by a CAD solid kernel, and full
solid intersections or assembly motion have not been verified here.
Do not treat this review package as manufacturing-verified.

The X guide is a ZERO-clearance nominal contact fit at 25.40 mm. A
real block at or above that width, burrs, or thermal expansion can
prevent sliding. Measure the actual upper and lower blocks and confirm
the guide fit before machining the revised cage. No block was silently
resized, and no shims or standoffs were added.

COMPLETE THE FUSION CHECK AND NATIVE EXPORT
1. Extract this whole folder, preserving Source_RevF and profiles.json.
2. In Fusion: Utilities > Scripts and Add-Ins > add a local script.
   Select the ME315_RevG.py script in this folder and run it.
3. It opens the bundled Rev F source, builds an independent Rev G,
   then checks all visible solid pairs at openings of 0, 0.5, 1, 2,
   and 4 mm. Failed geometry checks stop exports and record the cause
   in fusion_validation.json. The original native file stays unchanged.
4. On success it writes ME315_Contact_Rig_V2_RevG.f3d, a fresh STEP,
   a viewport image, and fusion_validation.json beside the script.

The checks are geometry checks, not a structural load-capacity rating.
