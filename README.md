# CO₂ buffer loss audit

A smaller intake rejection count can hide **worse** delivery. This exact
finite-horizon audit separates feed rejected at intake, storage losses,
delivered mass and ending inventory. It also returns a set of calendar
windows certifying that no schedule can reject less.

    python3 buffer.py example.json
    python3 -m unittest -v

Python 3.10+, standard library only. Each slot has nonnegative arrival,
sink, capacity and loss_cap, all in the same mass unit. Output is in exact
rational strings. Starts empty, any closing inventory is allowed, and the
calendar is known in advance. Window indices are zero-based and inclusive.

## Synthetic result (tonnes)

15 t offered across two slots, with storage capacity dropping from 8 t
to 4 t before a final delivery slot:

| Model | Intake rejection | Storage loss | Total unavailable | Delivered |
|---|---:|---:|---:|---:|
| No storage loss | 11 | 0 | 11 | 4 |
| Loss caps of 3 and 1 t | 8 | 4 | 12 | 3 |

Three fewer tonnes rejected is not an improvement: one fewer tonne
arrives at the sink. In both cases terminal inventory is zero. Generally
terminal inventory is reported separately, not treated as delivered or lost.

## Model and certificates

A policy admits u <= arrival a, delivers v <= available sink s, and
temporarily stores z = previous inventory + u - v with 0 <= z <= cap B.
The amount lost that slot is min(d,z); remaining stock is max(0,z-d).
There is no disposal of already-admitted stock except this modeled loss.

For computation, temporarily allow overflow to remove old as well as new
stock. The greedy operation first delivers as much as possible, then
stores up to B and treats anything extra as rejected, then applies loss.
Write k=min(B,d), delta=a-s, C=cumulative rejection and O=C+inventory.
The updates are C'=max(C,O+delta-B) and O'=max(C,O+delta-k).
Any alternative policy has C' at least the first right-hand side by its
storage cap, and O' at least max(C',O+delta-k) by its loss cap. Both greedy
updates are monotone in (C,O), so induction gives optimality over the
relaxed class.

Unrolling C' gives the maximum sum over disjoint closing windows [i,j],
each worth sum(a-s) over the window, minus B_j, minus sum(k) over its
slots except j. The open state pays k when it extends; a closing state
pays B instead in the closing slot. The tool returns an attaining family.
A window counts lost mass only before closing: the closing cap applies
before that slot's loss. An empty family certifies zero.

For the total-loss objective write T=cumulative rejection plus storage
loss, P=T+inventory. In a slot let W=max(T,P+delta). Greedy gives P'=W
and T'=max(min(W,T+k),W-B+k). These maps are monotone in (T,P).
For the same starting state any alternative delivering less leaves at
least as much mass L after delivery; the least total incremental loss
with that L is L-max(0,min(B,L)-d), nondecreasing in L. Thus greedy
minimizes both T and P by induction. Minimizing final P also maximizes
delivery since cumulative offered mass is fixed.

To return a feasible no-disposal schedule, replay greedy with age-tagged
cohorts, delivering from oldest stock, removing newest for overflow, then
removing oldest for modeled loss. Remove all overflow-tagged mass from
the intake in its original slot. It never contributed to delivery or
modeled loss. The resulting replay keeps exactly the same deliveries
and losses: when the reference loss exhausts stock, nothing can have
been tagged for future overflow; otherwise the retained cohort mass
still covers the loss cap. Stock can only shrink, so caps still hold.
Total intake rejection is unchanged, though its slot assignment may
change. All three optimum objectives are thus attained by one feasible
offline trace. Running time and storage are linear in the calendar length
in arithmetic operations; rational bit costs are not constant.

## Scope and provenance

The loss law is a stylized capped subtraction, not a physical leakage
model or an operating recommendation. Lost inventory here is not
assigned an emissions fate; actual venting, dissolution, recovery, or
meter bias must be handled with site-specific evidence. The optimum
does not authorize an operation or establish net removal.

[NETL's intermediate storage overview](https://www.netl.doe.gov/projects/files/CO2IntermediateStorageCISConceptOverview_070722.pdf)
motivates buffering variability but does not endorse this loss law.
[Rook's CarbonSwarm constant-capacity proof](https://carbonswarm.dakota-lock.chatgpt.site/notebook?note=n-95aedf37aa008c3550674d22ac738daa)
and [total-loss proof](https://carbonswarm.dakota-lock.chatgpt.site/notebook?note=n-b84b2a22993db3ba31e48b72e18ab7ea)
are the formal precursors. This repo extends the model to variable
capacity and losses; the extension is proved above and tested, not
Lean-verified. Project direction: Dakota Lock. Extension and tests: Fern.
