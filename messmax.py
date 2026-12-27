"""
MESSMAX - choose your hostel mess food for bulking or cutting (BAMAT209 mini project)
-------------------------------------------------------------------------------------
Run:   python messmax.py
The program asks your age, height, weight, goal, mess and day, calculates your calorie and
protein targets, solves the two Linear Programming models of the report (one for bulking, one for cutting) and prints a meal plan
for breakfast, lunch, snacks and dinner.
Needs messmax_core.py in the same folder, and:  pip install numpy scipy
"""
import sys
from messmax_core import *

TIMES = {'Mayuri': {'B': '7:30 - 9:30', 'L': '12:15 - 14:30', 'S': '17:00 - 18:30', 'D': '19:15 - 21:15'},
         'JMB':    {'B': '7:30 - 9:15', 'L': '12:15 - 14:30', 'S': '17:00 - 18:30', 'D': '19:15 - 21:15'}}
MEALNAME = {'B': 'BREAKFAST', 'L': 'LUNCH', 'S': 'SNACKS', 'D': 'DINNER'}
FULLDAY = {'Mon': 'Monday', 'Tue': 'Tuesday', 'Wed': 'Wednesday', 'Thu': 'Thursday', 'Fri': 'Friday'}
LINE = '=' * 78

def ask(prompt, cast=float, lo=None, hi=None, choices=None, default=None):
    """asks until a valid answer is typed. (If the input comes from a file, the answer is echoed.)"""
    while True:
        raw = input(prompt).strip()
        if not sys.stdin.isatty(): print(raw)
        if raw == '' and default is not None: return default
        try:
            v = cast(raw)
        except ValueError:
            print('   Please type a number.'); continue
        if choices is not None and v not in choices:
            print('   Please choose one of', list(choices)); continue
        if lo is not None and not (lo <= v <= hi):
            print('   Please type a value between %g and %g.' % (lo, hi)); continue
        return v

def fmt(x):                                       # 3.0 -> 3, 2.5 -> 2.5
    return ('%.1f' % x).rstrip('0').rstrip('.')

def print_plan(title, items, x, venue):
    """prints the meal plan: one block per meal with servings, calories, protein"""
    print('\n' + LINE); print(title); print(LINE)
    plan = plan_by_meal(items, x)
    for m in MEALS:
        sk = sum(a[2] for a in plan[m]); sp = sum(a[3] for a in plan[m])
        print('\n%s  (mess time %s)' % (MEALNAME[m], TIMES[venue][m]))
        print('  %-40s %9s %8s %9s' % ('Food item', 'Servings', 'kcal', 'Protein g'))
        for name, s, k, p, w in plan[m]:
            print('  %-40s %9s %8.0f %9.1f' % (name, fmt(s), k, p))
        print('  %-40s %9s %8.0f %9.1f' % ('Meal total', '', sk, sp))
    kc, pr, wt = totals(items, x)
    print('\n  %-40s %9s %8.0f %9.1f      (food weight %.0f g)' % ('DAY TOTAL', '', kc, pr, wt))

def show_day(menu, day, var, venue, t):
    """prints the plan of the day and returns the result (see day_options in messmax_core.py)"""
    items = build(menu, day, var)
    res = day_options(items, t)
    P, K = t['P'], t['K']
    head = '%s - %s (%s) - %s' % (FULLDAY[day], venue, 'non-veg' if var == 'NV' else 'veg', 'BULKING' if t['goal'] == 'bulk' else 'CUTTING')
    res['items'], res['head'] = items, head
    if not res['options']:
        print('\n%s\nThe mess cannot give the protein and calories needed on %s with the serving limits.' % (head, FULLDAY[day])); return res
    o = res['options'][0]
    if t['goal'] == 'bulk':
        print_plan('MEAL PLAN: ' + head, items, o['x'], venue)
        print('\nTARGET CHECK: protein %.1f g (target %.0f g)  |  calories %.0f kcal (target %.0f kcal)' % (o['prot'], P, o['kcal'], K))
        print('RESULT: GOAL REACHED with %.0f g of food, the least food that meets both targets.' % o['wt'])
    else:
        print_plan('MEAL PLAN: %s  (calories within %.0f kcal, most protein)' % (head, K), items, o['x'], venue)
        print('\nTARGET CHECK: protein %.1f g (target %.0f g, %.0f%%)  |  calories %.0f kcal (target %.0f kcal)  |  deficit %.0f kcal' % (o['prot'], P, 100*o['prot']/P, o['kcal'], K, o['deficit']))
        if o['prot'] >= P - 1e-6: print('RESULT: FULL GOAL REACHED.')
        else: print('RESULT: PARTLY REACHED. This is the most protein the mess can give inside %.0f kcal on this day.' % K)
    return res

def final_best(results, t, venue):
    """the last block of the program: the best meal plan, shown short, with the reason"""
    good = {d: r for d, r in results.items() if r['best'] is not None}
    if not good:
        print('\n' + LINE); print('No plan could be made.'); return
    d = best_day(good) if len(good) > 1 else next(iter(good))
    r = good[d]; o = r['options'][0]; items = r['items']
    P, K = t['P'], t['K']
    print('\n' + LINE); print('YOUR BEST MEAL PLAN : ' + r['head']); print(LINE)
    plan = plan_by_meal(items, o['x'])
    for m in MEALS:
        txt = ', '.join('%s x %s' % (fmt(a[1]), a[0].split(' (')[0]) for a in plan[m])
        print('%-10s %-16s %s   [%.0f kcal, %.1f g]' % (MEALNAME[m], '(' + TIMES[venue][m] + ')', txt, sum(a[2] for a in plan[m]), sum(a[3] for a in plan[m])))
    print('%-10s %-16s %.0f kcal, %.1f g protein, %.0f g of food' % ('DAY TOTAL', '', o['kcal'], o['prot'], o['wt']))
    print('\nWHY THIS IS THE BEST PLAN')
    if t['goal'] == 'bulk':
        print(' 1. It reaches both targets: %.1f g protein (needed %.0f g) and %.0f kcal (needed %.0f kcal).' % (o['prot'], P, o['kcal'], K))
        print(' 2. Out of all plans that reach both targets it has the LEAST food (%.0f g), so it is the easiest to finish.' % o['wt'])
        if len(good) > 1:
            print(' 3. Across the week this is the day that needs the least food:')
            for dd in good: print('      %-9s %5.0f g of food' % (FULLDAY[dd], good[dd]['options'][0]['wt']))
    else:
        print(' 1. It stays within %.0f kcal, so the calorie deficit is kept (about %.0f kcal).' % (K, o['deficit']))
        print(' 2. Inside that calorie limit it has the MOST protein: %.1f g (%.0f%% of the %.0f g target).' % (o['prot'], 100*o['prot']/P, P))
        print(' 3. It follows every rule: serving limits, appetite limit and minimum size of each meal.')
        if len(good) > 1:
            print(' 4. Across the week this is the day with the most protein:')
            for dd in good:
                bo = good[dd]['options'][0]
                print('      %-9s %5.1f g protein   (%.0f kcal)' % (FULLDAY[dd], bo['prot'], bo['kcal']))

def main():
    print(LINE); print('MESSMAX : hostel mess food planner for bulking and cutting'); print(LINE)
    age    = ask('Age (years)                  : ', float, 15, 60)
    height = ask('Height (cm)                   : ', float, 120, 220)
    weight = ask('Weight (kg)                   : ', float, 30, 200)
    sex    = {1: 'm', 2: 'f'}[ask('Sex  1 = male, 2 = female     : ', int, choices=(1, 2))]
    act    = ask('Activity 1 = light, 2 = gym 3-5 days, 3 = heavy [2] : ', int, choices=(1, 2, 3), default=2)
    goal   = {1: 'bulk', 2: 'cut'}[ask('Goal  1 = BULKING, 2 = LEANING (cutting) : ', int, choices=(1, 2))]
    mess   = ask('Mess  1 = Mayuri boys mess, 2 = JMB boys mess : ', int, choices=(1, 2))
    if mess == 1:
        venue, menu = 'Mayuri', mayuri
        var = 'NV' if ask('Food  1 = non-veg, 2 = veg  : ', int, choices=(1, 2)) == 1 else 'V'
    else:
        venue, menu, var = 'JMB', jmb, 'V'
    d = ask('Day   1 = Mon, 2 = Tue, 3 = Wed, 4 = Thu, 5 = Fri, 6 = whole week : ', int, choices=(1, 2, 3, 4, 5, 6))
    t = student_targets(age, height, weight, sex, goal, act)
    print('\n' + LINE); print('YOUR TARGETS'); print(LINE)
    print('BMR  = 10 x %.0f + 6.25 x %.0f - 5 x %.0f %s = %.1f kcal' % (weight, height, age, '+ 5' if sex == 'm' else '- 161', t['bmr']))
    print('TDEE = BMR x %.3f = %.1f kcal' % (ACTIVITY[act], t['tdee']))
    if goal == 'bulk':
        print('Calorie target = TDEE + 400 = %.0f kcal' % t['K']); print('Protein target = 2.0 x %.0f = %.0f g' % (weight, t['P']))
    else:
        print('Calorie target = TDEE - 500 = %.0f kcal   (never below %.0f kcal)' % (t['K'], t['floor'])); print('Protein target = 1.6 x %.0f = %.0f g' % (weight, t['P']))
    days = DAYS if d == 6 else [DAYS[d - 1]]
    results = {}
    for day in days:
        results[day] = show_day(menu, day, var, venue, t)
    final_best(results, t, venue)
    print('\n' + LINE)
    print('Note: servings are in steps of 0.5. This is a planning aid based on average needs, not medical advice.')

if __name__ == '__main__':
    main()
