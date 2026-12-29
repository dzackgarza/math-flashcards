# Tasks: Remediate Mathematical Coverage Gaps
<!-- GENERATED FROM plan.json — DO NOT EDIT -->

- **Feature:** `002-remediate-math-gaps`
- **Workflow:** `owner-sdd`

<!-- itree-task-document:v1:start -->
## Milestone v1.1: Read syzygies and regularity from a graded resolution
Deliverable: A researcher can find relations among generators, interpret graded Betti numbers and compare the resolution with a Koszul calculation.
Inspect: Use the explicit graded example in research.md. Recompute the relations, shifts and regularity, and check the hypothesis for exactness of the Koszul complex.
Acceptance: just test

### Unit U01: T001
Paths: specs/002-remediate-math-gaps/research.md
Budget: 1h
Agent: standard
- [x] T001 id = "T001"
    order = 0
    prerequisites = []
    requirements = []
    evidence = {"pending": "verification output"}
    goals = []
    description = "Inventory usable Zotero citation keys and supporting sources for every reference family in `specs/002-remediate-math-gaps/research.md`; record unresolved source needs in that file"
    acceptance = "see spec.md and plan.md"

### Unit U02: T002
Paths: specs/002-remediate-math-gaps/research.md
Budget: 1h
Agent: standard
- [x] T002 id = "T002"
    order = 1
    prerequisites = []
    requirements = []
    evidence = {"pending": "verification output"}
    goals = []
    description = "Verify the available Sage-container Macaulay2 and direct-computation workflows for the graded-algebra, toric, finite-field, and descent examples in `specs/002-remediate-math-gaps/research.md`"
    acceptance = "see spec.md and plan.md"

### Unit U06: T006
Paths: decks/Algebra/Homological Algebra.md, decks/Algebra/Commutative Algebra.md
Budget: 1h
Agent: standard
- [x] T006 id = "T006"
    order = 2
    prerequisites = []
    requirements = []
    evidence = {"pending": "verification output"}
    goals = []
    description = "[US1] Add syzygy modules, higher syzygies, minimal graded resolutions, Betti numbers, Hilbert syzygy, Auslander–Buchsbaum, Hilbert–Burch, and explicit ideal computations to `decks/Algebra/Homological Algebra.md` and `decks/Algebra/Commutative Algebra.md`"
    acceptance = "see spec.md and plan.md"

### Unit U09: T009
Paths: decks/Algebraic Geometry/Cohomology.md
Budget: 1h
Agent: standard
- [x] T009 id = "T009"
    order = 3
    prerequisites = []
    requirements = []
    evidence = {"pending": "verification output"}
    goals = []
    description = "[US1] Add numerical Castelnuovo–Mumford regularity, the graded Betti formula, and named ideal/sheaf computations to `decks/Algebraic Geometry/Cohomology.md`"
    acceptance = "see spec.md and plan.md"

### Unit U10: T010
Paths: decks/Algebra/Homological Algebra.md, decks/Algebraic Geometry/Sheaves and Vector Bundles.md
Budget: 1h
Agent: standard
- [x] T010 id = "T010"
    order = 4
    prerequisites = []
    requirements = []
    evidence = {"pending": "verification output"}
    goals = []
    description = "[US1] Add the algebraic Koszul complex, differential, homology, regular-sequence exactness, and the correctly hypothesized Tor connection to `decks/Algebra/Homological Algebra.md` and `decks/Algebraic Geometry/Sheaves and Vector Bundles.md`"
    acceptance = "see spec.md and plan.md"

## Milestone v1.2: Relate module length to local dimension
Deliverable: A reader can compute length along a short exact sequence and identify the dimension and height statements that apply to a Noetherian local ring.
Inspect: Work the length example and then state the local dimension theorem with its hypotheses. Check each equality and height bound against the cited source.
Acceptance: just test

### Unit U07: T007
Paths: decks/Algebra/Modules and Linear Algebra.md, decks/Algebra/Commutative Algebra.md
Budget: 1h
Agent: standard
- [x] T007 id = "T007"
    order = 5
    prerequisites = []
    requirements = []
    evidence = {"pending": "verification output"}
    goals = []
    description = "[US1] Add module length, composition series, additivity, Artinian modules, and dimension-zero Noetherian rings to `decks/Algebra/Modules and Linear Algebra.md` and `decks/Algebra/Commutative Algebra.md`"
    acceptance = "see spec.md and plan.md"

### Unit U08: T008
Paths: decks/Algebra/Commutative Algebra.md, decks/Algebraic Geometry/Schemes.md
Budget: 1h
Agent: standard
- [x] T008 id = "T008"
    order = 6
    prerequisites = []
    requirements = []
    evidence = {"pending": "verification output"}
    goals = []
    description = "[US1] Add the Noetherian local dimension theorem, Krull's general height theorem, catenarity in the geometric setting, and connecting examples to `decks/Algebra/Commutative Algebra.md` and `decks/Algebraic Geometry/Schemes.md`"
    acceptance = "see spec.md and plan.md"

## Milestone v1.3: Pass from arithmetic functions to prime counting
Deliverable: A learner can invert a Dirichlet convolution and use partial summation to relate the prime-counting functions.
Inspect: Work the Möbius inversion example in Analytic Number Theory. Derive the displayed prime-counting relations and check the endpoint terms.
Acceptance: just test

### Unit U03: T003
Paths: decks/Number Theory/Analytic Number Theory.md, docs/deck-subjects.md
Budget: 1h
Agent: standard
- [x] T003 id = "T003"
    order = 7
    prerequisites = []
    requirements = []
    evidence = {"pending": "verification output"}
    goals = []
    description = "Create `decks/Number Theory/Analytic Number Theory.md` with the repository's required title frontmatter and register the new subject in `docs/deck-subjects.md`"
    acceptance = "see spec.md and plan.md"

### Unit U11: T011
Paths: decks/Number Theory/Analytic Number Theory.md
Budget: 1h
Agent: standard
- [x] T011 id = "T011"
    order = 8
    prerequisites = []
    requirements = []
    evidence = {"pending": "verification output"}
    goals = []
    description = "[US2] Add arithmetic functions, Dirichlet convolution, Möbius inversion, von Mangoldt and Chebyshev functions, and Dirichlet-series identities to `decks/Number Theory/Analytic Number Theory.md`"
    acceptance = "see spec.md and plan.md"

### Unit U12: T012
Paths: decks/Number Theory/Analytic Number Theory.md
Budget: 1h
Agent: standard
- [x] T012 id = "T012"
    order = 9
    prerequisites = []
    requirements = []
    evidence = {"pending": "verification output"}
    goals = []
    description = "[US2] Add partial summation, the elementary relations among prime-counting and Chebyshev functions, equivalent asymptotic forms of the prime number theorem, and the zeta nonvanishing input to `decks/Number Theory/Analytic Number Theory.md`"
    acceptance = "see spec.md and plan.md"

## Milestone v1.4: Compute the graded rings of a blowup
Deliverable: The reader can construct the Rees algebra, associated graded ring and special fibre and explain the divisor grading of the Cox ring for the plane example.
Inspect: Use the blowup at a point. Check the presentation, degrees and special fibre against the fan and divisor-class conventions in research.md.
Acceptance: just test

### Unit U04: T004
Paths: specs/002-remediate-math-gaps/research.md
Budget: 1h
Agent: standard
- [x] T004 id = "T004"
    order = 10
    prerequisites = []
    requirements = []
    evidence = {"pending": "verification output"}
    goals = []
    description = "Resolve the fan, divisor-class, and grading conventions for the plane blown up at a point and the conventions for the explicit elliptic-curve descent; record the verified inputs in `specs/002-remediate-math-gaps/research.md`"
    acceptance = "see spec.md and plan.md"

### Unit U13: T013
Paths: decks/Algebra/Commutative Algebra.md, decks/Algebraic Geometry/Birational Geometry.md
Budget: 1h
Agent: standard
- [x] T013 id = "T013"
    order = 11
    prerequisites = []
    requirements = []
    evidence = {"pending": "verification output"}
    goals = []
    description = "[US3] Add general Rees algebras, associated graded algebras, special fibers, finite generation, and the Hilbert–Samuel connection with an explicit example to `decks/Algebra/Commutative Algebra.md` and `decks/Algebraic Geometry/Birational Geometry.md`"
    acceptance = "see spec.md and plan.md"

### Unit U14: T014
Paths: decks/Algebraic Geometry/Toric Varieties.md, decks/Algebraic Geometry/Birational Geometry.md
Budget: 1h
Agent: standard
- [x] T014 id = "T014"
    order = 12
    prerequisites = []
    requirements = []
    evidence = {"pending": "verification output"}
    goals = []
    description = "[US3] Add class-group-graded Cox rings with torsion and choices, plus the graded Cox ring and irrelevant ideal of the plane blown up at a point, to `decks/Algebraic Geometry/Toric Varieties.md` and `decks/Algebraic Geometry/Birational Geometry.md`"
    acceptance = "see spec.md and plan.md"

## Milestone v1.5: Determine what reduction at a place preserves
Deliverable: A reader can compare valuations in an extension, form the generic and special fibres of an integral model and tell which reduction or alteration result applies.
Inspect: Use the worked equation and the extension formulas. Check the hypotheses of semistable reduction, Néron–Ogg–Shafarevich and the mixed-characteristic alteration statement separately.
Acceptance: just test

### Unit U05: T005
Paths: specs/002-remediate-math-gaps/research.md
Budget: 1h
Agent: standard
- [x] T005 id = "T005"
    order = 13
    prerequisites = []
    requirements = []
    evidence = {"pending": "verification output"}
    goals = []
    description = "Verify the exact theorem scope for general valuations, Poitou–Tate duality, abelian-variety semistable reduction, and mixed-characteristic alterations against the sources mapped in `specs/002-remediate-math-gaps/research.md`"
    acceptance = "see spec.md and plan.md"

### Unit U19: T019
Paths: decks/Number Theory/Algebraic Number Theory.md
Budget: 1h
Agent: standard
- [x] T019 id = "T019"
    order = 14
    prerequisites = []
    requirements = []
    evidence = {"pending": "verification output"}
    goals = []
    description = "[P] [US4] Add general valuations, valuation rings, equivalence and places, Ostrowski's theorem, and finite-extension valuation formulas to `decks/Number Theory/Algebraic Number Theory.md`"
    acceptance = "see spec.md and plan.md"

### Unit U15: T015
Paths: decks/Algebraic Geometry/Schemes.md, decks/Algebraic Geometry/Arithmetic Geometry.md
Budget: 1h
Agent: standard
- [x] T015 id = "T015"
    order = 15
    prerequisites = []
    requirements = []
    evidence = {"pending": "verification output"}
    goals = []
    description = "[US4] Add generic-point base change, flat projective integral models, spreading out, special fibers, projectivity under base change, and a worked equation to `decks/Algebraic Geometry/Schemes.md` and `decks/Algebraic Geometry/Arithmetic Geometry.md`"
    acceptance = "see spec.md and plan.md"

### Unit U20: T020
Paths: decks/Algebraic Geometry/Arithmetic Geometry.md, decks/Algebraic Geometry/Curves and Surfaces.md
Budget: 1h
Agent: standard
- [x] T020 id = "T020"
    order = 16
    prerequisites = []
    requirements = []
    evidence = {"pending": "verification output"}
    goals = []
    description = "[US4] Add abelian-variety semistable reduction and Néron–Ogg–Shafarevich, plus a precise comparison with mixed-characteristic alteration results, to `decks/Algebraic Geometry/Arithmetic Geometry.md` and `decks/Algebraic Geometry/Curves and Surfaces.md`"
    acceptance = "see spec.md and plan.md"

## Milestone v1.6: Interpret local conditions in a global cohomology computation
Deliverable: The reader can identify the local conditions in the worked descent and state the duality results with the correct finite set and dual module.
Inspect: Check each local condition in the cited example and identify the maps and hypotheses of Tate local duality and Poitou–Tate in the deck.
Acceptance: just test

### Unit U17: T017
Paths: decks/Algebraic Geometry/Arithmetic Geometry.md
Budget: 1h
Agent: standard
- [x] T017 id = "T017"
    order = 17
    prerequisites = []
    requirements = []
    evidence = {"pending": "verification output"}
    goals = []
    description = "[US4] Add abelian-variety and Galois-representation Selmer groups with local conditions and a verified explicit elliptic-curve descent to `decks/Algebraic Geometry/Arithmetic Geometry.md`"
    acceptance = "see spec.md and plan.md"

### Unit U18: T018
Paths: decks/Number Theory/Class Field Theory.md
Budget: 1h
Agent: standard
- [x] T018 id = "T018"
    order = 18
    prerequisites = []
    requirements = []
    evidence = {"pending": "verification output"}
    goals = []
    description = "[P] [US4] Add Tate local duality and the Poitou–Tate sequence with finite-set, dual-module, and cohomological hypotheses to `decks/Number Theory/Class Field Theory.md`"
    acceptance = "see spec.md and plan.md"

## Milestone v1.7: Recover a finite-field zeta function from point counts
Deliverable: The reader can compute the zeta functions of projective space and a product and relate the factors to the trace formula and Betti degrees.
Inspect: Compare the first extension-field counts with the stated zeta function. Check the product computation and each claimed Weil property against the cited result.
Acceptance: just test

### Unit U16: T016
Paths: decks/Algebraic Geometry/Etale Cohomology.md
Budget: 1h
Agent: standard
- [x] T016 id = "T016"
    order = 19
    prerequisites = []
    requirements = []
    evidence = {"pending": "verification output"}
    goals = []
    description = "[P] [US4] Add the point-count definition of finite-field zeta functions, the complete Weil statement including Betti degrees, the trace-formula connection, and projective-space and product computations to `decks/Algebraic Geometry/Etale Cohomology.md`"
    acceptance = "see spec.md and plan.md"

## Milestone v1.8: Work through birational modifications and toric resolutions
Deliverable: A researcher can follow a point blowup, a flop and the resolution of a toric surface and distinguish the contractions in each example. The deck examples carry the checked hypotheses and sources.
Inspect: Trace the projective three-space example and Atiyah flop, then reconstruct the cyclic-quotient resolution from the fan. Check the weighted-projective-plane examples. Apply the full FR-001–018 and repository checks of T023–T025 to the complete collection.
Acceptance: just test

### Unit U21: T021
Paths: decks/Algebraic Geometry/Birational Geometry.md
Budget: 1h
Agent: standard
- [x] T021 id = "T021"
    order = 20
    prerequisites = []
    requirements = []
    evidence = {"pending": "verification output"}
    goals = []
    description = "[US5] Add the higher-dimensional MMP run for the point blowup of projective three-space and a worked Atiyah flop to `decks/Algebraic Geometry/Birational Geometry.md`"
    acceptance = "see spec.md and plan.md"

### Unit U22: T022
Paths: decks/Algebraic Geometry/Toric Varieties.md
Budget: 1h
Agent: standard
- [x] T022 id = "T022"
    order = 21
    prerequisites = []
    requirements = []
    evidence = {"pending": "verification output"}
    goals = []
    description = "[P] [US5] Add the global complete-fan description of normal toric surfaces, cyclic-quotient singularities, minimal resolutions, projectivity, and weighted-projective-plane examples to `decks/Algebraic Geometry/Toric Varieties.md`"
    acceptance = "see spec.md and plan.md"

### Unit U23: T023
Paths: decks/**/*.md, specs/002-remediate-math-gaps/research.md
Budget: 1h
Agent: standard
- [x] T023 id = "T023"
    order = 22
    prerequisites = []
    requirements = []
    evidence = {"pending": "verification output"}
    goals = []
    description = "Review every new card against FR-001 through FR-018 and the edge cases in `specs/002-remediate-math-gaps/spec.md`; repair missing hypotheses, ambiguous retrieval tasks, and unsupported claims in the owning `decks/**/*.md` file"
    acceptance = "see spec.md and plan.md"

### Unit U24: T024
Paths: specs/002-remediate-math-gaps/research.md
Budget: 1h
Agent: standard
- [x] T024 id = "T024"
    order = 23
    prerequisites = []
    requirements = []
    evidence = {"pending": "verification output"}
    goals = []
    description = "Recheck every explicit syzygy, regularity, descent, zeta, Rees, Cox, MMP, and toric computation against its source or independent computation and record the decisive verification in `specs/002-remediate-math-gaps/research.md`"
    acceptance = "see spec.md and plan.md"

### Unit U25: T025
Paths: decks/**/*.md, docs/deck-subjects.md, specs/002-remediate-math-gaps/research.md
Budget: 3h
Agent: standard
- [ ] T025 id = "T025"
    order = 24
    prerequisites = ["T001", "T002", "T003", "T004", "T005", "T006", "T007", "T008", "T009", "T010", "T011", "T012", "T013", "T014", "T015", "T016", "T017", "T018", "T019", "T020", "T021", "T022", "T023", "T024"]
    requirements = []
    evidence = {"pending": "verification output"}
    goals = []
    description = "Run `just check-math`, `just check-citations`, `just lint-prose-citations`, and the milestone `just test`; repair all content failures in the owning files"
    acceptance = "Apply spec.md and plan.md to FR-001–018. Verify all four repository commands pass on the same revision after the final correction. Recheck the original card IDs, the affected examples and their citations."

<!-- itree-task-document:v1:end -->
