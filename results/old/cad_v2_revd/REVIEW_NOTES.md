# ME315 Contact Rig V2 Rev D - direct side-panel mounting

**The side panels now mount directly to the lower aluminum block. There are no spacing sleeves, standoffs, shims, or washers between either panel and the block.**

- Lower block side faces: X = +/-12.7 mm.
- Side-panel inner faces: X = +/-12.7 mm.
- Nominal panel-to-block gap: **0 mm**.
- Two M3x8 screw references per side, at Y = +/-6 mm and Z = 10 mm, pass through the 1/16 inch panel directly into the lower-block tapped holes. Screw thread envelopes are simplified for CAD display.

The enlarged moving plates now have hexagonal outer profiles and pass through dedicated clearance windows in the side panels. This provides room for the fixed 20 mm load-cell hole pattern and the 4 mm sheet webs without spacing the panels away from the lower block. The slider is captured by the side-window geometry. The upper block is a nominal matching width; verify/deburr the actual sliding fit during assembly rather than introducing spacing hardware.

The front/rear panels remain joined to the edges of the side panels using flat tabs and M3 corner joints. Their locations are set by the side-panel profile, with no separate spacing parts. Corner washers are clamping hardware only; they are not between the side panels and the lower block.

## Retained requirements

- 1/16 inch (1.5875 mm) aluminum sheet parts.
- Checked 4 mm minimum sheet webs, including the countersink envelopes.
- Eight hexagonal openings per side, repositioned around the moving-plate clearance windows.
- Front-view windows cover the side-panel edges while keeping the pins and all four thermocouple locations visible.
- Centered 5/16 inch flat-bottom pin seats, 6.5 mm deep.
- Nominal 8 mm exposed pin bodies, 15 mm exposure each; final lathe fit remains unspecified.
- TC hole centers at 3 and 8 mm from the contact face.
- Three upper load-cell mounting holes on the same 20 mm bolt circle and clocking as the bottom pattern. The represented 7 mm tap depth remains a reference; verify usable depth on the supplied sensor before screw selection.
- Hybrid Design and a component for each physical part/reference item.

Frame front/rear plates are now 40 mm wide; the base remains 65.4 mm square. The block dimensions, heater geometry, force path, and nominal +/-6 mm Z slider travel are retained. The prior Rev C changes to the three-screw upper-block mounting pattern and M3 outer base holes remain.

## Checks and review status

Both side-panel mounting faces were measured in Fusion and confirmed flush to the bottom block. No standoff/sleeve/spacing components are present. All native bodies are valid solids; the nominal assembly has no positive-volume component interference. Sheet profile web checks and direct-mount measurements are included in the JSON files.

This package is **CAD for review only**. Drawings, laser DXFs, and printed guides remain on hold until CAD verification. Older Rev B/C manufacturing files do not describe Rev D. This geometry check is not a structural or thermal qualification.
