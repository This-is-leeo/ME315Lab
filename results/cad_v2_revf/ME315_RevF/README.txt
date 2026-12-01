ME315 REV F - FUSION BUILD SCRIPT (NOT YET RUN)
2026-11-30

This package contains a prepared Fusion Python script and the unchanged Rev E
source archive. It does NOT contain a completed or Fusion-validated Rev F model.
Direct Fusion control was unavailable while preparing this package.

RUN IN FUSION
1. Extract this entire ZIP to a writable local folder. Keep the files together.
2. In Fusion, open Utilities > Scripts and Add-Ins. Add/link the ME315_RevF
   script folder, select ME315_RevF, and click Run.
3. Choose the circular locating feature in the dialog. BODY surrounds the 25 mm
   outer body; NECK surrounds the 6 mm central neck. See the decision below.

The script opens the bundled Rev E source if it is not already open, creates a
NEW hybrid design, and preserves Rev E. Both hexagonal plates become rectangular
plates with integral rectangular side tabs. All screw holes are removed from
these two replacement plates. The load cell is flipped upside down, with the
cable still exiting the same side, and is not rigidly attached to either plate
or the aluminum block. The aluminum blocks and their existing holes are retained.

PLATE GEOMETRY
Stock: 1/16 in (1.5875 mm) aluminum.
Main rectangle: 24.8 x 30.4 mm.
Two side tabs: each projects 4.4 mm from the main rectangle; length 20.8 mm.
Overall span: 33.6 mm. Tabs fit the existing side-panel windows with 0.3 mm
clearance per end along the window width. The guide frame itself is unchanged.
Lower plate remains on the upper aluminum block.

LOCATING CUTOUT - CHOOSE BEFORE BUILDING
BODY: diameter 25.3 mm (0.30 mm diametral clearance). Captures the flipped load
cell's outer body at its upper end; upper plate top is flush with the cell top.
Within the current frame this leaves 2.55 mm front/back material, below the prior
3-4 mm preference. The dialog explicitly asks you to accept this local exception.
NECK: diameter 6.3 mm (0.30 mm diametral clearance). The upper plate moves down
to the load cell's 6 mm neck, just underneath the large body. This preserves
wider webs, but changes the upper plate's vertical location substantially.
Neither mode bolts the load cell to the plates or block.

OUTPUTS AFTER A SUCCESSFUL RUN
The output subfolder will contain:
  ME315_Contact_Rig_V2_RevF.f3d
  ME315_Contact_Rig_V2_RevF.step
  RevF_Isometric.png / RevF_Front.png
  RevF_checks.json
All bodies must be valid solids, source geometry must retain its volume, and
native Fusion interference analysis must report zero overlaps before final
exports are created. If an error occurs, BUILD_ERROR.txt records the details.
The new design stays open. Save it to your Autodesk project after inspection.

This script has passed Python syntax checks and its plate clearances have been
checked numerically. It has NOT been executed in Fusion. No revised drawings or
laser-cut DXFs are included; previous drawings have not been revised here.
