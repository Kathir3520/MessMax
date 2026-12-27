"""
messmax_core.py - data and model of MESSMAX (BAMAT209 mini project)
-------------------------------------------------------------------
Everything the other two programs need:
  1. food table (kcal, protein, weight, serving limit) and weekly menus of the two messes
  2. build()   : makes the decision variables for one day of one menu
  3. targets() : BMR, TDEE, calorie and protein target of a student
  4. solve()   : the two Linear Programming models (continuous servings): bulking model and cutting model
  5. solve_practical() : the same models, but servings only in steps of 0.5 (a plan a student can eat)
Needs: numpy, scipy
"""
import itertools
import numpy as np
from scipy.optimize import linprog, milp, LinearConstraint, Bounds

# key: (display name, kcal, protein g, weight g per serving, max servings per meal, quality S/D/E, veg?)
# quality: S = value taken from a cited source entry for that serving, D = derived from a cited per-100 g value,
#          E = estimate of a typical serving (to be checked by the team)
F = {
 'idli':      ('Idli (1 pc, 50 g)', 68, 3.2, 50, 6, 'D', 1),
 'vada':      ('Ulundu vada (1 pc, 40 g)', 124, 5.5, 40, 3, 'D', 1),
 'poha':      ('Poha (1 plate, 150 g)', 204, 4.1, 150, 2, 'D', 1),
 'jalebi':    ('Jalebi (50 g)', 150, 1.0, 50, 1, 'E', 1),
 'misalpav':  ('Misal pav (1 plate, 140 g)', 312, 10.2, 140, 2, 'S', 1),
 'dalia':     ('Daliya (1 bowl, 150 g)', 167, 5.4, 150, 1, 'D', 1),
 'paratha':   ('Paratha (1 pc, 50 g)', 182, 3.2, 50, 3, 'S', 1),
 'uttapam':   ('Uttapam (1 pc, 88 g)', 160, 4.0, 88, 3, 'S', 1),
 'banana':    ('Banana / fruit (1, 100 g)', 90, 1.1, 100, 2, 'E', 1),
 'fruits':    ('Mixed fruits (1 bowl, 100 g)', 60, 0.7, 100, 1, 'E', 1),
 'egg':       ('Boiled egg (1)', 78, 6.3, 50, 1, 'S', 0),
 'sprouts':   ('Steamed sprouts (1 katori, 100 g)', 105, 8.0, 100, 2, 'D', 1),
 'bread':     ('Bread slice (30 g)', 80, 2.5, 30, 4, 'E', 1),
 'butter':    ('Butter portion (10 g)', 72, 0.1, 10, 4, 'E', 1),
 'jam':       ('Jam portion (15 g)', 40, 0.0, 15, 2, 'E', 1),
 'tea':       ('Tea / coffee (1 cup, 180 ml)', 30, 0.9, 180, 2, 'S', 1),
 'milk':      ('Milk (1 glass, 200 ml)', 122, 6.6, 200, 2, 'D', 1),
 'sambar':    ('Sambar (1 katori, 150 g)', 90, 4.0, 150, 2, 'E', 1),
 'curd':      ('Curd (1 katori, 100 g)', 62, 3.7, 100, 2, 'D', 1),
 'bmilk':     ('Buttermilk (1 glass, 200 ml)', 40, 2.0, 200, 2, 'E', 1),
 'raita':     ('Raita (1 katori, 100 g)', 80, 3.7, 100, 1, 'E', 1),
 'roti':      ('Roti (1 pc, 40 g)', 112, 2.9, 40, 5, 'S', 1),
 'rice':      ('Plain rice (1 katori, 150 g)', 195, 4.0, 150, 2, 'D', 1),
 'jeera':     ('Jeera rice (1 katori, 150 g)', 215, 4.0, 150, 2, 'E', 1),
 'curdrice':  ('Curd rice (1 katori, 150 g)', 160, 4.5, 150, 1, 'D', 1),
 'bisi':      ('Bisi bele bhat (1 plate, 250 g)', 300, 8.0, 250, 1, 'E', 1),
 'gatta':     ('Gatta pulao rice (1 katori, 200 g)', 280, 8.0, 200, 1, 'E', 1),
 'dal':       ('Dal (1 katori, 150 g)', 146, 7.2, 150, 2, 'D', 1),
 'dalmakh':   ('Dal makhani (1 katori, 150 g)', 190, 9.0, 150, 2, 'E', 1),
 'rajma':     ('Rajma curry (1 katori, 150 g)', 132, 7.1, 150, 2, 'S', 1),
 'chole':     ('Chole masala (1 katori, 150 g)', 207, 9.0, 150, 2, 'S', 1),
 'usal':      ('Matki usal (1 katori, 150 g)', 140, 8.0, 150, 2, 'E', 1),
 'chana':     ('Chana poriyal (50 g)', 130, 6.0, 50, 1, 'E', 1),
 'sabzi':     ('Vegetable sabzi (1 katori, 100 g)', 100, 2.5, 100, 2, 'E', 1),
 'paneer':    ('Paneer gravy dish (1 katori, 150 g)', 240, 11.5, 150, 2, 'D', 1),
 'soya':      ('Soya-chunk masala (1 katori, 150 g)', 160, 15.0, 150, 2, 'D', 1),
 'eggcurry':  ('Egg curry (2 eggs + gravy, 150 g)', 246, 12.6, 150, 2, 'D', 0),
 'chicken':   ('Chicken curry (1 katori, 150 g)', 160, 15.7, 150, 2, 'S', 0),
 'chickenmk': ('Chicken makhani (1 katori, 150 g)', 230, 15.7, 150, 2, 'D', 0),
 'eggbhurji': ('Egg bhurji (2 eggs, 100 g)', 200, 12.6, 100, 1, 'D', 0),
 'paneerbh':  ('Paneer bhurji (100 g)', 240, 14.5, 100, 1, 'D', 1),
 'kheer':     ('Kheer (1 katori, 100 g)', 130, 3.0, 100, 1, 'E', 1),
 'gjamun':    ('Gulab jamun (1 pc, 40 g)', 150, 1.5, 40, 2, 'E', 1),
 'kesari':    ('Fruit kesari (50 g)', 150, 1.0, 50, 1, 'E', 1),
 'boondi':    ('Boondi sweet (50 g)', 220, 2.0, 50, 1, 'E', 1),
 'schat':     ('Sprouts chat (1 plate, 100 g)', 110, 7.0, 100, 2, 'D', 1),
 'cutlet':    ('Vegetable cutlet (2 pc, 80 g)', 170, 3.5, 80, 2, 'E', 1),
 'dahivada':  ('Dahi vada (2 pc, 150 g)', 230, 7.0, 150, 1, 'E', 1),
 'bhel':      ('Bhel puri (1 plate, 100 g)', 180, 3.5, 100, 2, 'E', 1),
 'bhajji':    ('Mirchi bhajji (2 pc, 80 g)', 200, 4.0, 80, 2, 'E', 1),
 'vadapav':   ('Vada pav (1, 150 g)', 290, 9.0, 150, 2, 'E', 1),
 'noodles':   ('Veg noodles (1 plate, 350 g)', 372, 11.0, 350, 1, 'S', 1),
 'dhokla':    ('Dhokla (3 pc, 100 g)', 160, 6.0, 100, 2, 'E', 1),
 'dabeli':    ('Dabeli (1, 120 g)', 250, 6.0, 120, 2, 'E', 1),
 'dpchaat':   ('Dahi papdi chaat (1 plate, 150 g)', 250, 7.0, 150, 1, 'E', 1),
 'pchutney':  ('Peanut chutney (30 g)', 70, 3.0, 30, 1, 'E', 1),
}

CAP = {'B': 750, 'L': 1100, 'S': 500, 'D': 1100}
MINCAL = {'B': 300, 'L': 500, 'S': 60, 'D': 500}
MEALS = ['B', 'L', 'S', 'D']
DAYS = ['Mon', 'Tue', 'Wed', 'Thu', 'Fri']
HOT = ['tea', 'milk']

# veg/nonveg alternatives: key in ('NV', item) means only non-veg menu; ('V', item) only veg menu
def M(b, l, s, d): return {'B': b, 'L': l, 'S': s, 'D': d}
BASE_B = ['bread', 'butter', 'jam', 'tea', 'milk']
RL = ['roti', 'rice']
mayuri = {
 'Mon': M(['idli','vada','sambar','fruits',('NV','egg'),('V','sprouts')]+BASE_B,
          RL+['dal','sabzi','bisi','sabzi','curd','kesari'],
          ['schat','tea','milk'],
          RL+['dal',('V','sabzi'),('NV','eggcurry'),'curdrice']),
 'Tue': M(['poha','jalebi','banana',('NV','egg'),('V','sprouts')]+BASE_B,
          RL+['rajma','usal','sabzi','sabzi','bmilk'],
          ['cutlet','tea','milk'],
          ['roti','rice','jeera','dal','sabzi','curdrice']),
 'Wed': M(['misalpav','fruits',('NV','egg'),('V','sprouts')]+BASE_B,
          RL+['dal','sabzi','sambar','curd','kheer'],
          ['dahivada','tea','milk'],
          RL+['dal',('V','paneer'),('NV','chicken'),'curdrice']),
 'Thu': M(['paratha','curd','banana',('NV','egg'),('V','schat')]+BASE_B,
          RL+['dal','sabzi','sabzi','sabzi','bmilk'],
          ['bhel','tea','milk'],
          RL+['dal',('V','chole'),('NV','eggcurry'),'curdrice']),
 'Fri': M(['uttapam','sambar','banana',('NV','eggbhurji'),('V','paneerbh')]+BASE_B,
          RL+['chole','dal','sabzi','curd','gjamun'],
          ['bhajji','tea','milk'],
          RL+['dal',('V','paneer'),('NV','chickenmk'),'curdrice']),
}
JB = ['bread','butter','jam','tea','milk']
jmb = {
 'Mon': M(['poha','jalebi','sprouts','banana']+JB,
          RL+['dal','sabzi','dal','boondi','bmilk'],
          ['vadapav','tea','milk'],
          ['roti','jeera','dal','paneer']),
 'Tue': M(['misalpav','dalia','sprouts','banana']+JB,
          ['roti','jeera','rajma','raita'],
          ['noodles','tea','milk'],
          ['roti','rice','dal','soya','sabzi']),
 'Wed': M(['paratha','curd','sprouts','fruits']+JB,
          RL+['sabzi','sabzi','dal','raita','chana'],
          ['dabeli','tea','milk'],
          ['roti','jeera','dal','paneer','bmilk']),
 'Thu': M(['idli','vada','sambar','pchutney','sprouts','fruits']+JB,
          ['roti','jeera','dalmakh','sabzi','curd','gjamun'],
          ['dhokla','tea','milk'],
          ['roti','rice','dal','paneer','curd']),
 'Fri': M(['uttapam','sambar','sprouts','banana']+JB,
          ['roti','gatta','sabzi','sabzi','raita'],
          ['dpchaat','tea','milk'],
          ['roti','rice','dal','chole','paneer']),
}
# dedupe repeated keys within a meal (e.g. two sabzi dishes -> one variable with limit scaled)

def build(menu, day, variant):
    """returns list of (meal, key, kcal, prot, wt, ub)"""
    items = []
    for meal in MEALS:
        seen = {}
        for it in menu[day][meal]:
            if isinstance(it, tuple):
                tag, k = it
                if tag == 'NV' and variant == 'V': continue
                if tag == 'V' and variant == 'NV': continue
            else:
                k = it
            seen[k] = seen.get(k, 0) + 1
        for k, n in seen.items():
            name, kc, pr, wt, ub, q, v = F[k]
            if variant != 'NV' and not v: continue
            items.append((meal, k, kc, pr, wt, ub * n))
    return items

def solve(items, mode, P, calfloor=None, calneed=None, calcap=None):
    n = len(items)
    kc = np.array([i[2] for i in items], float)
    pr = np.array([i[3] for i in items], float)
    wt = np.array([i[4] for i in items], float)
    ub = [(0, i[5]) for i in items]
    A, b, names = [], [], []
    for m in MEALS:  # appetite cap by weight
        A.append([wt[j] if items[j][0] == m else 0 for j in range(n)]); b.append(CAP[m]); names.append('weight_'+m)
    for m in MEALS:  # minimum calories per meal
        A.append([-kc[j] if items[j][0] == m else 0 for j in range(n)]); b.append(-MINCAL[m]); names.append('mincal_'+m)
    if mode == 'maxprot':
        c = -pr
    elif mode == 'maxprot_cap':
        c = -pr; A.append(list(kc)); b.append(calcap); names.append('calcap')
        if calfloor: A.append(list(-kc)); b.append(-calfloor); names.append('calfloor')
    elif mode == 'minwt':
        c = wt; A.append(list(-pr)); b.append(-P); names.append('protein'); A.append(list(-kc)); b.append(-calneed); names.append('calories')
    r = linprog(c, A_ub=np.array(A), b_ub=np.array(b), bounds=ub, method='highs')
    return r, names

def summarize(items, r):
    x = r.x
    kc = sum(items[j][2]*x[j] for j in range(len(items)))
    pr = sum(items[j][3]*x[j] for j in range(len(items)))
    wt = sum(items[j][4]*x[j] for j in range(len(items)))
    return kc, pr, wt

# ======================================================================
# 3. TARGETS (Mifflin-St Jeor, Module 5 of the report: Section 7.1)
# ======================================================================
ACTIVITY = {1: 1.375, 2: 1.55, 3: 1.725}       # light / moderate (gym 3-5 days) / heavy

def student_targets(age, height_cm, weight_kg, sex, goal, activity=2):
    """goal: 'bulk' or 'cut'. Returns a dictionary of targets."""
    bmr = 10*weight_kg + 6.25*height_cm - 5*age + (5 if sex == 'm' else -161)
    tdee = bmr*ACTIVITY[activity]
    t = dict(bmr=bmr, tdee=tdee, goal=goal)
    if goal == 'bulk':
        t['K'] = round(tdee + 400, -1);  t['P'] = 2.0*weight_kg;  t['floor'] = None
    else:
        t['K'] = round(tdee - 500, -1);  t['P'] = 1.6*weight_kg;  t['floor'] = round(tdee*0.75, -1)
    return t

def targets():                                   # the two sample students of the report
    a = student_targets(19, 170, 55, 'm', 'bulk', 2)
    b = student_targets(19, 175, 80, 'm', 'cut', 2)
    return dict(bulk_bmr=a['bmr'], bulk_tdee=a['tdee'], bulk_K=a['K'], bulk_P=a['P'],
                cut_bmr=b['bmr'], cut_tdee=b['tdee'], cut_K=b['K'], cut_P=b['P'], cut_floor=b['floor'])

# ======================================================================
# 4. helpers to read an answer
# ======================================================================
def plan_by_meal(items, x):
    """{meal: [(food name, servings, kcal, protein, weight)]} for servings > 0.005"""
    out = {m: [] for m in MEALS}
    for j, it in enumerate(items):
        if x[j] > 0.005:
            meal, key, kc, pr, wt, ub = it
            out[meal].append((F[key][0], x[j], kc*x[j], pr*x[j], wt*x[j]))
    return out

def totals(items, x):
    kc = sum(i[2]*xi for i, xi in zip(items, x)); pr = sum(i[3]*xi for i, xi in zip(items, x))
    wt = sum(i[4]*xi for i, xi in zip(items, x))
    return kc, pr, wt

def check_constraints(items, x, P, K=None, floor=None, cap=None):
    """returns list of (rule, value, limit, ok)"""
    rows = []
    kc = sum(i[2]*xi for i, xi in zip(items, x)); pr = sum(i[3]*xi for i, xi in zip(items, x))
    if P: rows.append(('Protein (g)', pr, '>= %.0f' % P, pr >= P - 1e-6))
    if K:     rows.append(('Calories (kcal)', kc, '>= %.0f' % K, kc >= K - 1e-6))
    if floor: rows.append(('Calories (kcal)', kc, '>= %.0f (floor)' % floor, kc >= floor - 1e-6))
    if cap:   rows.append(('Calories (kcal)', kc, '<= %.0f' % cap, kc <= cap + 1e-6))
    for m in MEALS:
        w = sum(i[4]*xi for i, xi in zip(items, x) if i[0] == m)
        c = sum(i[2]*xi for i, xi in zip(items, x) if i[0] == m)
        rows.append(('Weight at %s (g)' % m, w, '<= %d' % CAP[m], w <= CAP[m] + 1e-6))
        rows.append(('Calories at %s (kcal)' % m, c, '>= %d' % MINCAL[m], c >= MINCAL[m] - 1e-6))
    rows.append(('Serving limits (all items)', max(xi/i[5] for i, xi in zip(items, x)), '<= 1.00 of limit',
                 all(0 <= xi <= i[5] + 1e-6 for i, xi in zip(items, x))))
    return rows

# ======================================================================
# 5. PRACTICAL SOLVER: same models, servings in steps of 0.5
#    (a student cannot eat 2.81 idlis; 0.5 step gives a plan that can be followed and is still checked
#     against every rule C1, C2, C3 and the protein / calorie rule)
# ======================================================================
def solve_practical(items, mode, P=None, K=None, floor=None, step=0.5):
    """mode  'bulk_plate': BULKING MODEL: least food weight with protein >= P and kcal >= K
             'cut_best'  : CUTTING MODEL : most protein with floor <= kcal <= K
       returns servings list x, or None if no plan exists"""
    n = len(items)
    kc = np.array([i[2] for i in items], float)*step      # one unit of y = `step` servings
    pr = np.array([i[3] for i in items], float)*step
    wt = np.array([i[4] for i in items], float)*step
    A, lo, hi = [], [], []
    def add(row, l, h): A.append(row); lo.append(l); hi.append(h)
    for m in MEALS:
        add([wt[j] if items[j][0] == m else 0 for j in range(n)], -np.inf, CAP[m])            # C2
        add([kc[j] if items[j][0] == m else 0 for j in range(n)], MINCAL[m], np.inf)          # C3
    if mode == 'bulk_plate':
        c = wt;  add(pr, P, np.inf);  add(kc, K, np.inf)
    elif mode == 'cut_best':
        c = -pr; add(kc, floor if floor else -np.inf, K)
    ub = np.array([i[5]/step for i in items])                                                  # C1
    r = milp(c, constraints=LinearConstraint(np.array(A), lo, hi), integrality=np.ones(n),
             bounds=Bounds(np.zeros(n), ub))
    if r.status != 0 or r.x is None: return None
    return list(np.round(r.x)*step)

# ======================================================================
# 6. CHOOSING THE BEST PLAN (Section 7.5 of the report)
#    bulking : BULKING MODEL, every plan that meets both targets is allowed; the best is the one with the LEAST food
#    cutting : CUTTING MODEL, the plan with the MOST protein inside the calorie target
#    over a week the best day is chosen by the same measure (least food / most protein)
# ======================================================================
def day_options(items, t):
    """returns dict with the ONE plan of the day (options[0]) or none if the mess cannot meet the rules"""
    P, K, fl, tdee = t['P'], t['K'], t['floor'], t['tdee']
    res = {'goal': t['goal'], 'options': [], 'best': None}
    if t['goal'] == 'bulk':
        x = solve_practical(items, 'bulk_plate', P=P, K=K)
    else:
        x = solve_practical(items, 'cut_best', K=K, floor=fl)
    if x is not None:
        kc, pr, wt = totals(items, x)
        res['options'].append(dict(label='Best plan', x=x, kcal=kc, prot=pr, wt=wt, deficit=tdee - kc))
        res['best'] = 0
    return res

def best_day(week):
    """week: {day: result of day_options}. Bulking: least food. Cutting: most protein."""
    ok = {d: r for d, r in week.items() if r['best'] is not None}
    if not ok: return None
    if next(iter(ok.values()))['goal'] == 'bulk':
        return min(ok, key=lambda d: ok[d]['options'][0]['wt'])
    return max(ok, key=lambda d: ok[d]['options'][0]['prot'])
