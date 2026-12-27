# MessMax

Most college hostels run several messes, each serving a fixed menu for the day — but a student training for a fitness goal has no way of knowing which combination of items on that menu will actually meet his calorie and protein target. MessMax solves exactly this problem: using a real sample of VIT Chennai's hostel mess menu data, it models each day's menu as a **Linear Programming Problem (LPP)** and computes the exact combination and quantity of food items that gets him to his calorie and protein target from what is actually being served that day.

Developed as a course project for **BAMAT209 – Mathematical Foundations for Computation**, VIT Chennai.

## What It Does

Given a student's age, height, weight, activity level, and goal (bulking or cutting), MessMax:

1. Computes his daily calorie and protein targets using the Mifflin-St Jeor equation.
2. Takes that day's actual menu at a given mess and solves it as an LPP — determining how much of each item he should eat to best meet his target (minimizing total food intake for bulking, maximizing protein for cutting), within realistic serving limits and appetite caps per meal.
3. Repeats this across every mess and every day of the week, then recommends the one that serves him best.

## Features

**Landing page**
![Landing page](screenshots/01-home.jpg)
Custom icon animations — a filling progress ring, bouncing bars, a spinning dumbbell — replace static imagery to hint at "calculation in progress" before the user does anything.

**Guided input form**
![Planner form](screenshots/02-planner-form.jpg)
One form drives the whole model: body stats, activity level, goal, mess, and diet type.

**Smart constraint handling**
![JMB forces veg](screenshots/03-jmb-veg-lock.png)
Selecting the JMB mess auto-locks diet to Veg (JMB is vegetarian-only) and explains why — an invalid state is prevented, not just flagged after the fact.

**Transparent targets**
![Targets](screenshots/04-results-targets.jpg)
BMR, TDEE, and the calorie/protein targets are shown next to their exact formulas, not just as numbers.

**Readable optimization output**
![Meal plan table](screenshots/05-meal-plan-table.jpg)
The LP solver's raw output is rendered as an actual mess timetable — items, servings, and running totals per meal.

**"See how this is calculated" — the core feature**
![Math showdown](screenshots/06-math-showdown.jpg)
A button opens an animated, step-by-step replay of the real LP solve for that plan: each food item flies in as `servings × value = contribution`, the running total builds live, and it ends in a ✓/✗ check against the target — turning an abstract optimization result into something visual and explorable.

**Comparison and final recommendation**
![Final recommendation](screenshots/07-final-recommendation.jpg)
Every mess/day combination is solved and ranked, with the winning choice highlighted and explained in plain language.

## Contents

| File | Description |
|---|---|
| `index.html` | Self-contained web app — open directly in a browser, no install required |
| `messmax_core.py` | Mess menu data and the LP/MILP optimization models (built with SciPy) |
| `messmax.py` | Command-line version — enter your details, get a meal plan |
| `messmax_proof.py` | Verifies the LP solutions against the graphical method and a Big-M simplex implementation |

## Running

**Web app**
Open `index.html` in any browser. No build step or server needed.

**Python version**
```bash
pip install -r requirements.txt
python messmax.py
```

## Method

- **Targets:** BMR (Mifflin-St Jeor) → TDEE → calorie and protein goals.
- **Optimization:** two Linear Programming models — bulking minimizes total food weight, cutting maximizes protein — subject to per-item serving limits, per-meal appetite caps, and minimum meal sizes.
- **Validation:** solutions are cross-checked across the graphical method, a Big-M simplex implementation, and SciPy's solver in `messmax_proof.py`.

## Team

| Name | Register Number |
|---|---|
| M Kathiravan | 25BLC1255 |
| V S Prathyush | 25BLC1352 |
| Raghav P | 25BLC1101 |
| Irfan Ali A | 25BLC1103 |

## Disclaimer

This is an educational project and a planning aid. It is not medical or nutritional advice.
