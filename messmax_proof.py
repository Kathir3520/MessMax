"""
messmax_proof.py - proof of the method (BAMAT209 mini project)
---------------------------------------------------------------
1. Solves the Monday-dinner example by three methods (graphical corner points, Big M simplex written
   by us, scipy) plus a brute-force grid search, and shows that all of them agree.
2. Solves the four LP models for the two sample students and checks every rule.
3. Runs all 30 cases (3 menus x 5 days x bulk and cut) of the weekly tables.
Run:  python messmax_proof.py        (needs messmax_core.py in the same folder)
"""
import itertools
from fractions import Fraction as Fr
from scipy.optimize import linprog
from messmax_core import *

# ======================================================================
# 4. HAND METHODS on the Monday-dinner example  (roti x1, egg curry x2)
#    min W = 40 x1 + 150 x2
#    112 x1 + 246 x2 >= 700 (kcal) ; 2.9 x1 + 12.6 x2 >= 25 (protein) ; x1 <= 5 ; x2 <= 2
# ======================================================================
def graphical_corners():
    lines = [(112, 246, 700), (2.9, 12.6, 25), (1, 0, 5), (0, 1, 2), (1, 0, 0), (0, 1, 0)]
    pts = set()
    for (a1, b1, c1), (a2, b2, c2) in itertools.combinations(lines, 2):
        det = a1*b2 - a2*b1
        if abs(det) < 1e-12: continue
        x = (c1*b2 - c2*b1)/det;  y = (a1*c2 - a2*c1)/det
        if x < -1e-9 or y < -1e-9 or x > 5 + 1e-9 or y > 2 + 1e-9: continue
        if 112*x + 246*y < 700 - 1e-6 or 2.9*x + 12.6*y < 25 - 1e-6: continue
        pts.add((round(x, 9), round(y, 9)))
    return sorted((x, y, 40*x + 150*y, 112*x + 246*y, 2.9*x + 12.6*y) for x, y in pts)

def grid_search(step=0.001):
    """brute force: try every (x1, x2) on a fine grid, keep the cheapest feasible one"""
    best = None
    n1, n2 = int(5/step), int(2/step)
    for i in range(n1 + 1):
        x1 = i*step
        for j in range(n2 + 1):
            x2 = j*step
            if 112*x1 + 246*x2 >= 700 and 2.9*x1 + 12.6*x2 >= 25:
                W = 40*x1 + 150*x2
                if best is None or W < best[0]: best = (W, x1, x2)
    return best

class BM:                                    # number of the form a + b*M  (M = huge symbol)
    def __init__(s, a=0, b=0): s.a, s.b = Fr(a), Fr(b)
    def __add__(s, o): o = o if isinstance(o, BM) else BM(o); return BM(s.a + o.a, s.b + o.b)
    def __sub__(s, o): o = o if isinstance(o, BM) else BM(o); return BM(s.a - o.a, s.b - o.b)
    def __mul__(s, k): k = Fr(k); return BM(s.a*k, s.b*k)
    def key(s): return (s.b, s.a)            # compare M-part first
    def fmt(s):
        f = lambda v: ('%.3f' % float(v)).rstrip('0').rstrip('.')
        if s.b == 0: return f(s.a)
        if s.a == 0: return f(s.b) + 'M'
        return '%s %s %sM' % (f(s.a), '+' if s.b > 0 else '-', f(abs(s.b)))

def big_m_simplex(verbose=True):
    names = ['x1', 'x2', 's1', 's2', 'A1', 'A2']
    rows = [[Fr('112'), Fr('246'), Fr(-1), Fr(0), Fr(1), Fr(0)], [Fr('2.9'), Fr('12.6'), Fr(0), Fr(-1), Fr(0), Fr(1)]]
    rhs = [Fr(700), Fr(25)];  basis = [4, 5]
    cj = [BM(-40), BM(-150), BM(0), BM(0), BM(0, -1), BM(0, -1)]     # maximise Z' = -W - M*A1 - M*A2
    def zrow():
        z = []
        for j in range(6):
            s = BM(0)
            for i, bi in enumerate(basis): s = s + cj[bi]*rows[i][j]
            z.append(s - cj[j])
        zr = BM(0)
        for i, bi in enumerate(basis): zr = zr + cj[bi]*rhs[i]
        return z, zr
    it = 0
    while True:
        z, zr = zrow()
        if verbose:
            print('\nTableau %d' % it)
            print('%-6s' % 'Basis' + ''.join('%-18s' % n for n in names) + 'RHS')
            for i, bi in enumerate(basis):
                print('%-6s' % names[bi] + ''.join('%-18.3f' % float(v) for v in rows[i]) + '%.3f' % float(rhs[i]))
            print('%-6s' % 'Z-row' + ''.join('%-18s' % v.fmt() for v in z) + zr.fmt())
        j = min(range(6), key=lambda j: z[j].key())
        if z[j].key() >= (0, 0): break
        ratios = [(rhs[i]/rows[i][j], i) for i in range(2) if rows[i][j] > 0]
        _, i = min(ratios)
        if verbose: print('  -> %s enters, %s leaves' % (names[j], names[basis[i]]))
        p = rows[i][j];  rows[i] = [v/p for v in rows[i]];  rhs[i] /= p
        for k in range(2):
            if k != i:
                f = rows[k][j];  rows[k] = [a - f*b for a, b in zip(rows[k], rows[i])];  rhs[k] -= f*rhs[i]
        basis[i] = j;  it += 1
    sol = {names[b]: float(rhs[i]) for i, b in enumerate(basis)}
    shadow = (float(z[2].a), float(z[3].a))          # Z-row entries under s1, s2
    return sol, -float(zr.a), shadow

# ======================================================================
# 5. MAIN
# ======================================================================
def main():
    T = targets()
    PB, KB, PC, KC, FL = T['bulk_P'], T['bulk_K'], T['cut_P'], T['cut_K'], T['cut_floor']
    print('=== 1. TARGETS ===')
    print('Bulking student : BMR %.1f  TDEE %.1f  target %d kcal  protein %.0f g' % (T['bulk_bmr'], T['bulk_tdee'], KB, PB))
    print('Cutting student : BMR %.2f  TDEE %.1f  target %d kcal  floor %d kcal  protein %.0f g' % (T['cut_bmr'], T['cut_tdee'], KC, FL, PC))

    print('\n=== 2. DINNER EXAMPLE: THREE METHODS ===')
    print('Graphical method - corner points of the feasible region')
    print('  x1(roti)  x2(egg curry)   W(g)    kcal   protein')
    for x, y, w, k, p in graphical_corners():
        print('  %7.3f   %9.3f   %8.2f  %6.1f  %6.2f' % (x, y, w, k, p))
    print('\nBig M simplex (own code, exact fractions):')
    sol, W, sh = big_m_simplex()
    print('\n  result: x1 = %.3f  x2 = %.3f  W = %.3f g ; shadow prices %.3f (kcal), %.3f (protein)' % (sol['x1'], sol['x2'], W, sh[0], sh[1]))
    r = linprog([40, 150], A_ub=[[-112, -246], [-2.9, -12.6]], b_ub=[-700, -25], bounds=[(0, 5), (0, 2)], method='highs')
    print('scipy linprog     : x1 = %.3f  x2 = %.3f  W = %.3f g ; shadow prices %.3f, %.3f' % (r.x[0], r.x[1], r.fun, -r.ineqlin.marginals[0], -r.ineqlin.marginals[1]))

    W, x1, x2 = grid_search()
    print('Brute-force grid search (step 0.001, %d points) : x1 = %.3f  x2 = %.3f  W = %.3f g' % (5001*2001, x1, x2, W))

    print('\n=== 3. MONDAY, MAYURI NON-VEG AND JMB: THE TWO MODELS ===')
    for name, menu, var in (('Mayuri non-veg', mayuri, 'NV'), ('JMB', jmb, 'V')):
        items = build(menu, 'Mon', var)
        print('\n---- %s : %d decision variables ----' % (name, len(items)))
        r2, _ = solve(items, 'minwt', PB, calneed=KB);              k, p, w = summarize(items, r2)
        print('BULKING model (min weight, P>=%.0f, K>=%d)       : %6.0f kcal  %5.1f g protein  %5.0f g food' % (PB, KB, k, p, w))
        r4, _ = solve(items, 'maxprot_cap', 0, calcap=KC, calfloor=FL);          k, p, w = summarize(items, r4)
        print('CUTTING model (max protein, %d<=kcal<=%d)      : %6.0f kcal  %5.1f g protein  %5.0f g food' % (FL, KC, k, p, w))
        for lab, rr, kw in (('Bulking model', r2, dict(P=PB, K=KB)), ('Cutting model', r4, dict(P=None, cap=KC, floor=FL))):
            print('\n  %s plate and constraint check:' % lab)
            for meal, lst in plan_by_meal(items, rr.x).items():
                for nm, s, k, p, w in lst: print('    %s  %-36s %5.2f servings  %6.1f kcal  %5.1f g' % (meal, nm, s, k, p))
            for rule, val, lim, ok in check_constraints(items, rr.x, **kw):
                print('    [%s] %-28s %8.1f   limit %s' % ('OK' if ok else 'XX', rule, val, lim))

    print('\n=== 4. WEEK SUMMARY (30 LPs: 3 menus x 5 days x bulking/cutting model) ===')
    print('menu            day  food g (bulking)  protein g (cutting)')
    for vn, menu, var in (('Mayuri non-veg', mayuri, 'NV'), ('Mayuri veg', mayuri, 'V'), ('JMB veg', jmb, 'V')):
        for d in DAYS:
            items = build(menu, d, var)
            b = summarize(items, solve(items, 'minwt', PB, calneed=KB)[0])
            e = summarize(items, solve(items, 'maxprot_cap', 0, calcap=KC, calfloor=FL)[0])
            print('%-15s %s  %16.0f  %19.1f' % (vn, d, b[2], e[1]))

if __name__ == '__main__':
    main()
