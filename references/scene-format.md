# Scene format: version 1

Model units are metres, Z up. PDF coordinates are pdfplumber's rotation-adjusted page coordinates: top-left origin, X right, Y down. Never substitute PNG pixels for PDF points.

The root object has `version:1`, `units:"metres"`, `title`, `source_sha256`, `review`, `assumptions`, `floors` and `cameras`. The source hash must match both `source.json` and the PDF on disk.

## Floor and calibration

```json
{
  "id":"f1", "name":"Ground floor", "elevation":0, "height":2.8,
  "calibration":{
    "page":1, "pdf_points":[[100,400],[400,400]], "length_m":6,
    "evidence":"Endpoints of the dimension marked 6000 mm",
    "origin":[100,400], "x_axis":[1,0], "y_axis":[0,-1]
  },
  "slabs":[{"outline":[[0,0],[6,0],[6,5],[0,5]],"material":"OAK"}],
  "ceilings":[{"outline":[[0,0],[6,0],[6,5],[0,5]]}],
  "walls":[], "items":[]
}
```

This is a format example, not a default floor plan. Interpret each new PDF independently.

`points_per_m = distance(pdf_points[0],pdf_points[1])/length_m`.
Model `(x,y)` maps to PDF `origin + points_per_m*(x*x_axis + y*y_axis)`. Axes must be orthogonal unit vectors. Each floor can have a separate origin and scale even on one page. Verify a second known dimension when available. Correct perspective before tracing a photographed plan.

## Structural geometry

`slabs` and `ceilings` contain simple `outline` polygons, optionally concave. Holes and self-intersections are unsupported: split slabs around stairwells/courtyards into non-overlapping polygons. Slabs default to 0.2 m thickness; ceilings are at the floor's clear height. Extend the project-local builder for other specified thicknesses. Do not roof open terraces.

Floor `elevation` is its actual stacked height, not a side-by-side display offset.

A segment wall follows its centreline in any XY direction:

```json
{"id":"west","start":[0,0],"end":[0,5],"thickness":0.2,
 "openings":[{"kind":"window","offset":1,"width":2.4,"sill":0.7,"head":2.5}]}
```

`offset` runs from the wall start to the opening start. The builder constructs piers, sill walls and lintels around actual openings. Openings cannot overlap or exceed wall length/height. Their heights are relative to the floor.

- `window`: glazing and frames.
- `door`: frame and closed panel; `open:true` omits the panel.
- `empty`: void only.

A traced polygon wall uses `{"id":"wall-01","polygon":[[x,y],...],"z0":0,"z1":2.8}`. It cannot also define openings: split geometry first. Distinguish walls from furniture, eaves and annotations before choosing filled PDF polygons.

## Furniture

Common fields: unique `id`, `kind`, `position:[centreX,centreY,bottomZ]`, `size:[widthX,depthY,heightZ]`, optional `rotation_deg` (counterclockwise from above), and `material`. Position Z is relative to the floor.

| Kind | Local direction and dimension behavior |
|---|---|
| cabinet | Doors face -Y; size controls the carcass |
| bed | Headboard at +Y; width controls mattress, depth/height scale reference bed; rug extends beyond bed |
| chair | Back at +Y, faces -Y; scaled from reference chair |
| sofa | Back at +Y, faces -Y; cushion count follows width |
| table | Size controls width, depth, height |
| rug | Width/depth control footprint; fixed thin geometry |
| plant | Height controls geometry; width/depth are overlay guides |
| toilet | Tank at +Y; standard geometry; size is an overlay guide |
| basin | Width/depth control bowl; position Z is bottom; height is an overlay guide |
| lamp | Standard table lamp; position Z is supporting surface; size is an overlay guide |
| stairs | Straight flight rises -Y to +Y; size controls width, horizontal run, rise |
| box | Generic counters, appliances, glass screens and panels |

Example: `{"id":"sofa","kind":"sofa","position":[2,3.8,0],"size":[2.8,0.95,0.95],"material":"FABRIC"}`.

Connecting stairs can use `visible_on:["f2"]` to share geometry with the upper-floor collection. Leave a matching slab opening. Isolated upper-floor files hide lower stair pieces; the main model retains the complete stair. Compose turning stairs from flights and landings, then inspect transitions and headroom.

Materials: `WALL WHITE OAK WALNUT STONE FABRIC LINEN BEDDING CLAY OLIVE BRASS BLACK GLASS MIRROR LEAF LEAF2 SOIL TILE GROUT PAPER EMIT SCREEN`.

## Cameras and review

Each floor gets plan and axonometric cameras. Interior cameras belong in the root array:

```json
{"floor":"f1","position":[4.8,1.2,1.6],"target":[2,3.5,1.0],"lens":25}
```

Camera and target Z are relative to the floor. Interiors enable its ceilings; overviews hide them. Inspect actual renders to check camera placement and obstructions.

After review, the agent sets `review.status:"ready"`, records real checks in `review.notes`, and resolves critical entries in `review.unresolved`. This is not a user-approval field. Missing critical information requires clarification; noncritical assumptions belong in `assumptions`.

`audit.json` checks finite coordinates, counts and external images. It does not prove plan accuracy, collision clearance or construction compliance.
