THE TILTED GAUGE   /   Two locks, one changed measurement

This is a separate teaching workspace built with the published CLI.
All dimensions are synthetic. The markers are beads of radius 1.4 mm.

1. Open In-plane.html. From Datum A choose Measure and type corner.
   Choose 2D. In X–Y the gap reads 65 mm. Change the flat map in
   the inspector to U–V. Now the ruler and the full separation agree.
   All four centres are on one plane. All six pair distances survive.

2. Open Raised.html and repeat. U–V is gone. The X–Y chart still
   shows 65 mm, but the full separation is now 89.140 mm.
   The second lock raised C by 1 mm along Z. No plane can hold all
   four centres without distorting at least one distance.

3. Check by hand. From A the two sides B = (36,48,0) and D = (-20,15,60)
   have lengths 60 and 65 mm. Their dot product is zero. At the first
   lock C = B + D = (16,63,60). The X–Y gap is sqrt(16² + 63²).
   The full diagonal is sqrt(60² + 65²), about 88.459 mm.
   Raising C makes the scalar triple product nonzero (1,500 mm³
   in the order B, D, C).

Gauge.json stores all four records and both locks. From a built Lattice/
with the two Python Playwright engines available, run
    python3 -B ../Delivery/Plane/verify.py
The check reopens both stores and reproduces both readers byte for byte.
For a writable copy choose a fresh path
    ./lattice --db gauge.sqlite import ../Delivery/Plane/Gauge.json
    ./lattice --db gauge.sqlite serve --open
