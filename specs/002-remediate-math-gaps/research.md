# Research and Source Decisions

## Mathematical source verification

**Decision**: Verify each new theorem, formula, and computation against a mathematical source before adding it. Reuse the collection's existing Zotero works where they contain the statement. Add a missing work to Zotero before citing it. Use precise section, theorem, or chapter locators in the front-div `cite` attribute.

**Rationale**: The prior coverage audit establishes absence, not the correctness of proposed new material. The cards must support research use, so hypotheses and exceptional cases matter.

**Alternatives considered**: Writing from notation familiarity alone was rejected. Copying source passages without a retrieval task was also rejected.

## Owner and source map

| Content | Owning subject | Primary references to verify |
| --- | --- | --- |
| Syzygies, Betti numbers, Koszul complexes, regularity, Rees algebras | Commutative Algebra; Homological Algebra; Cohomology for sheaf regularity | Atiyah–Macdonald; Eisenbud; Bruns–Herzog; Stacks Project |
| Length, dimension theorem, height, Artinian rings, catenarity | Commutative Algebra; Modules and Linear Algebra; Schemes for geometric formulations | Atiyah–Macdonald; Matsumura; Stacks Project |
| Arithmetic functions and the prime number theorem | Analytic Number Theory | Apostol or Davenport for the elementary identities and equivalent asymptotic forms |
| Integral models and generic fibers | Schemes; Arithmetic Geometry | Stacks Project; Liu for models and base change |
| Weil conjectures and finite-field zeta computations | Etale Cohomology; Arithmetic Geometry | Deligne; Milne; existing finite-field elliptic-curve conventions |
| Selmer groups and descent | Arithmetic Geometry | Silverman for elliptic descent; Bloch–Kato or Neukirch–Schmidt–Wingberg for general local conditions |
| Galois duality | Class Field Theory | Neukirch–Schmidt–Wingberg or Milne for Tate and Poitou–Tate statements |
| General valuations and extensions | Algebraic Number Theory | Neukirch; Engler–Prestel; Stacks Project valuation rings |
| Abelian-variety and mixed-characteristic reduction | Arithmetic Geometry; Curves and Surfaces | Grothendieck semistable reduction; Néron-model references; de Jong and Abramovich–Karu for alteration-level statements |
| MMP examples and Atiyah flop | Birational Geometry | Kollár–Mori; Reid for the conifold and surface/threefold contractions |
| Normal complete toric surfaces and Cox rings | Toric Varieties; Birational Geometry | Cox–Little–Schenck; Hu–Keel for Cox rings and Mori dream spaces |

## Computation checks

**Decision**: Check algebraic examples through an independent operation in the shared mathematical container where practical. Use Macaulay2 for resolutions, Betti numbers, Koszul homology, and Rees presentations. Use direct fan and point-count calculations for toric and finite-field examples. Keep the checked input and output in the commit rationale when it settles a mathematical choice.

**Rationale**: A rendered formula proves only rendering. Independent computation tests the mathematical assertion at the operation's owner.

**Alternatives considered**: Visual inspection alone was rejected for graded algebra and descent computations. Adding application tests for mathematical content was rejected because the content is the deliverable.

## Citation and presentation decisions

**Decision**: Use compact composite cards for connected theorem packages and separate focused cards for computations. Put the requested result first, retain hypotheses beside the statement, and use tables for classifications and comparisons.

**Rationale**: This follows `CONTRIBUTING.md` and avoids splitting a connected argument into isolated fragments.

**Alternatives considered**: One card per minor fact was rejected as the default. Long source summaries were rejected because they do not supply a clear retrieval task.

## Resolved scope decisions

- The scope is exactly FR-001 through FR-016; strong topics without a stated gap need no duplicate cards.
- An explicit elliptic-curve descent must identify which Selmer group it computes and distinguish a full \(2\)-descent from a \(2\)-isogeny descent.
- General semistable reduction in mixed characteristic must not be asserted. The new material must state the established abelian-variety theorem separately from alteration results.
- The spectrum of the rationals maps to the generic point of the spectrum of the integers. It is not an open immersion.
- The Cox-ring computation for the plane blown up at a point must give compatible fan, divisor-class, grading, and irrelevant-ideal conventions.

## Verified source inventory

The following works are present in Zotero with PDF attachments and readable text. These are the citation keys to use; no source is cited solely from the coverage audit.

| Subject | Citation keys and verified locations |
| --- | --- |
| Dimension, length, Artinian rings | `@AM18`, Chapters 6, 8, 11 |
| Resolutions, Koszul complexes, depth, Castelnuovo–Mumford regularity, Rees algebras | `@Eis95`, Chapters 1, 17, 18, 20 and Appendix 3; `@BH98`, Chapters 1–2 and 4 |
| Analytic number theory | `@Apo98`, Chapters 2, 4, 11 and the prime-number-theorem chapter |
| Arithmetic models | `@Liu10`, Chapters 3–4; `@The25`, Limits of Schemes and More on Morphisms |
| Weil conjectures | `@Del74`, Théorème 1.6; `@Mil25`, zeta-function and Weil-conjecture sections |
| Elliptic descent | `@Sil09`, X.4 and X.6, especially Proposition 6.2 |
| General Selmer local conditions | `@BK07`, Definitions 3.7 and 5.1 |
| Tate and Poitou–Tate duality | `@Mil06`, I.2, Corollary 2.3 and I.4, Theorem 4.10 |
| General valuations and extensions | `@The25`, Algebra, §10.50; `@Neu99`, II.3–4 and II.8 |
| Abelian-variety reduction | `@Gro72`, I.6 and IX.3; `@BLR90`, Part 4 |
| Alterations in arithmetic and mixed characteristic | `@De96`, Theorems 6.5 and 8.2 |
| Toric surfaces and Cox quotients | `@CLS11`, Chapters 2, 5, 10–11 |
| MMP and the conifold | `@KM98`, `@Bir07`, and `@Rei80` for the surrounding conventions |

`@BK07`, `@Mil06`, and `@De96` were added to Zotero with their full PDFs for this remediation. The readable source text comes from Zotero's indexed full text or the existing extracted-Markdown attachments.

## Verified computational conventions

Sage and Singular are available for independent checks. Singular's `syz` computation was verified on \((x^2,y^2)\), and Sage finite-field and lattice computations are available. Macaulay2 is not required for the planned checks.

For \(X=\operatorname{Bl}_p\mathbf P^2\cong\mathbf F_1\), use the smooth complete fan with rays
\[
\rho_1=(1,0),\quad \rho_2=(0,1),\quad \rho_3=(-1,-1),\quad \rho_4=(0,-1).
\]
Let \(D_i=D_{\rho_i}\), \(A=[D_1]=[D_3]=H-E\), and \(B=[D_2]=H\). Then \([D_4]=B-A=E\). Thus
\[
\operatorname{Cox}(X)=\mathbf C[x_1,x_2,x_3,x_4],\qquad
\deg(x_1)=\deg(x_3)=H-E,\quad \deg(x_2)=H,\quad \deg(x_4)=E.
\]
The maximal cones are \(12,23,34,41\), so
\[
B=(x_3x_4,x_1x_4,x_1x_2,x_2x_3)=(x_1,x_3)(x_2,x_4).
\]
These relations follow directly from the two characters of the fan and will be checked again when the card is authored.

For the explicit descent, use \(E:\,y^2=x^3+7x\) and \(E':\,Y^2=X^3-28X\) with the degree-two isogeny from Silverman X.6. The homogeneous spaces are
\[
C_d:\ d w^2=d^2-28z^4,\qquad C'_d:\ d W^2=d^2+7Z^4,
\]
with \(d\in\{\pm1,\pm2,\pm7,\pm14\}\). Silverman's Proposition 6.2 gives \(S^{(\phi)}(E/\mathbf Q)\cong\mathbf Z/2\mathbf Z\) and \(S^{(\hat\phi)}(E'/\mathbf Q)\cong\mathbf Z/2\mathbf Z\). The card must show the local tests, not merely quote the result. This is a two-isogeny descent, not a claim to compute the full \(2\)-Selmer group.

## Theorem boundaries verified before authoring

- **Tate local duality**: use a nonarchimedean local field with finite residue field and a finite Galois module whose order is prime to the characteristic of the field; use the dual \(M^\vee(1)\). Archimedean places require Tate cohomology and are not silently included in that statement.
- **Poitou–Tate**: use a finite set \(S\) containing the archimedean places, the places of bad reduction or ramification, and places dividing the module order; \(G_S\) is the group of the maximal extension unramified outside \(S\). The sequence uses restricted products \(P_S^r\) and the dual module.
- **Valuations**: a general value group is totally ordered abelian, not necessarily cyclic. Existence of extensions follows by embedding into a completed algebraic closure; the fundamental identity is stated only under its standard finite-extension hypotheses.
- **Abelian varieties**: after a finite separable extension, the identity component of the special fiber of the Néron model is an extension of an abelian variety by a torus. The \(\ell\)-adic criterion requires \(\ell\) different from the residue characteristic.
- **Mixed characteristic**: de Jong's Theorem 6.5 permits an alteration of the total space and a finite extension of the trait. It does not assert that every variety has a strict semistable model with unchanged generic fiber. The arithmetic statement in Theorem 8.2 likewise uses an alteration over a ring of integers.

## Decisive verification after authoring

- **Syzygies, resolutions, and regularity**: Singular returned `syz(x^2,y^2)=(-y^2,x^2)` and `syz(xy,xz)=(z,-y)`. For the twisted-cubic generators it returned the two columns \((z,-y,x)\) and \((-w,z,-y)\), up to ordering and signs. Multiplication of the displayed generator matrix by the stated Hilbert–Burch matrix returned zero, and `mres` produced homological degrees \(0,1,2,3\) with the final degree zero. The Koszul differential matrix product also returned zero. The stated regularities follow directly from these shifts: \((x^2,y^2)\) has ideal regularity \(3\) and quotient regularity \(2\); the twisted-cubic ideal has regularity \(2\) and quotient regularity \(1\).
- **Rees computations**: The map \(R[U,V]/(xV-yU)\to R[xt,yt]\) is an isomorphism for \(R=k[x,y]\) or \(k[[x,y]]\): the given linear relation lies in the kernel, and the two blowup charts show that no further relation remains. For \(\mathfrak m=(x,y)\), the graded components have dimensions \(n+1\), giving \(\ell(R/\mathfrak m^n)=\binom{n+1}{2}\), degree two, and multiplicity one.
- **Integral model and finite-field zeta functions**: Sage verified \(\Delta(y^2=x^3+17x)=-16(4\cdot17^3)=-314432\), \(\#\mathbf P^2(\mathbf F_5)=31\), and \(\#\mathbf P^2(\mathbf F_{25})=651\). It also checked the product point count for \(\mathbf P^1\times\mathbf P^1\). The displayed zeta functions follow by inserting these point-count formulas into \(\exp(\sum N_rT^r/r)\).
- **Cox and toric computations**: Sage verified that the irrelevant ideal generated from cones \(12,23,34,41\) equals \((x_1,x_3)(x_2,x_4)\). For \(a=3,b=7\), rays \((1,0),(0,1),(-3,-7)\) have determinant orders \(1,3,7\), matching the general formulas \(1,a,b\). The relation \(b\rho_1+a\rho_2+\rho_3=0\) was checked directly.
- **MMP on \(\operatorname{Bl}_p\mathbf P^3\)**: With \(H\) the hyperplane pullback and \(E\) exceptional, \(H^3=E^3=1\) and \(H^2E=HE^2=0\). Since \(E|_E=\mathcal O(-1)\), a line \(\ell\subset E\) has \(H\ell=0,E\ell=-1\), while the strict transform \(c\) of a line through the point has \(Hc=Ec=1\). Thus \((-4H+2E)\ell=(-4H+2E)c=-2\), verifying both extremal contraction signs. The projectivized bundle has rank two, hence \(\mathbf P^1\)-fibers; together with the two-dimensional base this has dimension three.
- **The \(p=7\) two-isogeny descent**: Sage exhaustively checked that \(2W^2=1-7Z^4\) has no solution modulo \(16\), and \(2W^2=4+7Z^4\) has no solution modulo \(8\). It also checked that \(-1\) and \(-2\) are nonsquares modulo \(7\). Together with the real-place exclusions and torsion classes, these are the local inputs for \(S^{(\phi)}=\{1,-7\}\) and \(S^{(\widehat\phi)}=\{1,7\}\) in the conventions of Silverman X.6.

## Citation verification for older cards (issue #6)

Each row gives a card, the source read, the exact edition or copy, the locator, and the result. "Supported" means that the source states the claim of the card at the locator. A deduction of the card from the source is named as such.

### Read in full text at the locator

| Card | Source | Copy read | Locator | Result |
| --- | --- | --- | --- | --- |
| `card-c6daf2e47c2b6cf7` | BDST01 | author version, Harvard DASH 3637096 | Theorem A | The card was wrong: the conjecture concerns irreducible representations of a Galois group, and it is known for every odd irreducible two-dimensional representation over \(\mathbf Q\). Corrected. The last fact follows from Serre's modularity conjecture (Kisin, *Current Developments in Mathematics* 2005, Corollary 0.4, read as an excerpt; no Zotero item). |
| `cones-nonpolyhedral-abelian-example` | Tot12 | arXiv:1008.3825v1 | Examples 3.1 and 3.2, §4.1 | The last paragraph was wrong: it did not say that the infinitely many rational rays lie in the \(K\)-negative region. Corrected. |
| `cones-nonpolyhedral-abelian-example` | KM98 | attached PDF | Example 1.23(2) and (4), p. 22 | Supports the round cone of \(E\times E\), and infinitely many \((-1)\)-curves for nine special points. |
| `kodaira-monodromy-table` | BHPV04 | attached PDF | §V.10, Table 6, p. 210 | Supported: each matrix agrees, on \(H_1\). Replaces BT03, which does not contain the table. |
| `kodaira-monodromy-table` | Mir89 | attached PDF | Table (VI.2.1), p. 60 | Supported: each matrix agrees. The table identifies \(H^1\) with the period lattice. |
| `deformation-kuranishi-equations` | MK06 | attached PDF | Chapter 4, §3, p. 165 | Supports the equations \(H[\varphi(t),\varphi(t)]=0\) in the harmonic space of \(H^2(T_X)\). They have order at least two in \(t\), so \(d\kappa_0=0\) is a deduction. |
| `deformation-kuranishi-equations` | Kod06 | attached PDF | Theorem 6.5 and (6.61), p. 318 | Supports existence, the number of equations and the lower bound of the dimension. |
| `deformation-kuranishi-equations` | Huy05 | attached PDF | Theorem 6.2.13 and the remarks after it, p. 273; Proposition 6.1.11, p. 265 | Supports the tangent space, universality for \(H^0(T_X)=0\), and smoothness for a compact Kähler manifold with trivial canonical bundle. Replaces Tia87 (not read) and Tod89, whose Theorem 1.2 covers only holonomy \(SU(n)\), \(n\ge3\). The remark on finite automorphisms and the coarse space has no located source. |
| `kodaira-scope-models` | SS10 | arXiv:0907.0298v3 | §§3.5, 4.1–4.5, 6.4–6.5 | Supported. |
| `construction-k3-weierstrass` | SS10 | arXiv:0907.0298v3 | §§4.8, 4.10, 8.3, 12.7 | Supported. |
| `construction-k3-quadratic-base-change` | SS10 | arXiv:0907.0298v3 | §§5.1–5.2, Example 12.5 | Supported. |
| `intersection-3264-complete-conics` | EH16 | attached PDF | §8.2, pp. 293–309 | Supported. |
| `intersection-3264-complete-conics` | Koc02 | author page, *enum-intersec-expo* | Lemmas 2.3, 2.5 and 2.11, §§4.4–4.5 and 5.1 | Supported. |
| `numerical-theta-characteristics-bitangents` | Kai19 | author page, *quart28-fin* | Proposition 2.7, Corollaries 4.12 and 4.13 | Supported. |
| `numerical-del-pezzo-general-position` | Lui08 | author's lecture notes, *delpezzo* | Theorem 1.6 | Supported. |
| `definition-log-canonical-threshold` | Pop21 | author page, *DMBG-posted* | Definition 2.6.4, Lemma 2.6.6, Example 2.6.9 | Supported. |
| `singularity-local-algebra-comparison` | Pop24 | author page, *Math265-notes* | Proposition 1.2.6, Remark 1.2.20, Theorem 1.2.21 | Supports the implications. The class groups of the two nodes and the cone over an Enriques surface are not in it. |
| `singularity-local-algebra-comparison` | KM98 | attached PDF | (2.17), p. 47; Proposition 5.15, p. 158 | Supports \(\mathbf Q\)-factoriality of quotient singularities, and its dependence on the local ring used. |
| `singularity-du-bois-definition-use` | KS11 | arXiv:0909.0993v1 | Definition 4.3, Theorem 4.2, Corollaries 5.5 and 8.4, §10 | Supported. |
| `singularity-seminormal-node-cusp` | Pop24 | as above | Theorem 3.2.4, Examples 3.1.4, 3.2.5 and 3.2.6 | Supported. |
| `singularity-seminormal-node-cusp` | KS11 | arXiv:0909.0993v1 | Corollary 8.4 | Supported. |
| `singularities-quotient-age-criterion` | Rei87 | author page, *YPG* | (4.9)(2), (4.11), (5.2) | Supported for canonical singularities; the terminal case is stated for cyclic groups. |
| `gauge-asd-energy-and-charge` | Lot22 | author's lecture notes, *cggt2022* | §6.3, Lemma 6.12 | Supported. The sign in the card is consistent with its own convention. |
| `card-04eb0883ac6aed5c` | Ser65 | publisher's open archive, extracted text | Théorème, no. 1 | Supported. |
| `card-370ac2c151e43eba` | Wan96 | publisher's open archive, extracted text | Corollary 2.5 | The ring \(A=\mathbf F_r[t]\) and the field \(K\) were not named, and "infinite degree" was wrong: for fixed \(y\) the function is an entire power series over a complete field, so Weierstrass preparation makes each zero algebraic. Corrected. |
| `card-ddf5b9166ecf9426` | CS10 | attached PDF | Chapter 16, §1 and Table 16.1; Chapter 26, §1 | Supports the 24 lattices, the attribution to Niemeier, and \(w^\perp/\langle w\rangle\). Replaces Nie73 (not read). |

### Replacement sources read in the attached PDF

Each row replaces a work that has no open copy by a work whose PDF is attached in Zotero.

| Card | Source | Locator | Result |
| --- | --- | --- | --- |
| `card-5ab68700993ee9f6` | BB96 | Theorem 4.15 | Supported. Replaces BB96a. |
| `card-034794991fef7f7d` | Abb16 | Theorem 4.6.6, p. 127; Theorem 7.6.5, p. 206; Thomae's function, p. 102 | Supports the \(F_\sigma\) statement, the example and the Lebesgue criterion. Replaces Leb09. |
| `card-034794991fef7f7d` | AB98 | Theorems 9.9, 39.7 and 39.9 | Supports the meager set of a pointwise limit, and both statements on monotone functions. |
| `card-678431dcdb3f4394` | Gos98 | Preface, pp. VI–VII | Supported. Replaces Dri74. |
| `card-998ffc9f1e45a806` | Gos98 | Theorem 8.18.8 | Supported, both parts. Replaces Yu86. |
| `card-4972336cd57309b4` | Gos98 | Example 6.2.13 and Remarks 6.2.14 | Supported. Replaces Dri87. The remark on Galois representations had no source and was removed. |
| `card-6aa5244a68396c66` | Gos98 | Definition 5.4.5; Preface, p. VII | Supported. Replaces And86. |
| `card-df0de9369c2a65c8` | Ser73 | Chapter V, §2.3, pp. 54–55 | The count of extremal lattices in dimension 40 had no located source. Corrected: the masses \(M_{32}\) and \(M_{40}\) and \(\sharp\operatorname{Aut}(L)\ge2\) give the lower bounds. Replaces Pet83 and SS99. |
| `card-c6daf2e47c2b6cf7` | ME05 | §11.3, pp. 152–153 | Supports Brauer's induction theorem and the meromorphic continuation. Replaces Bra47. |
| `card-ff488447828ff571` | EV92, Huy16 | EV92 Theorem 8.3, p. 83, and Corollary 5.2; Huy16 Chapter 2, Remark 1.9, and Chapter 9, Proposition 5.2 and Remark 5.3 | The card was wrong: the bound is \(\dim X\le p\), not \(\dim X<p\). K3 surfaces lift to \(W_2(k)\), so the criterion holds for them in every positive characteristic, also \(p=2\). Corrected. Replaces DI87. |
| `spectral-hodge-degeneration-hypotheses` | EV92 | Theorems 8.2, 8.3 and 10.16 | The same bound was wrong. The splitting of the whole complex is stated for \(\dim X<p\); degeneration also holds for \(\dim X=p\). Corrected. Replaces DI87. |
| `spectral-hodge-degeneration-hypotheses` | Voi07a | Theorem 8.3 | Supports the compact Kähler case. |
| `card-4110e677dd492db8` | Joy07 | Conjecture 9.4.1, p. 191, and the text after it | The card stated the first approximation of the conjecture without its hypotheses. Corrected to the statement and its known defect at singular fibers. Replaces Gro09. |
| `card-02b0355c3650e92b` | Sil01 | Theorem 27.1 | Supported. Replaces Ati82. |
| `card-1f242f1dd4b0c491` | Sza09, Gor18 | Sza09 §4.9, pp. 143–144, and Theorem 4.9.6; Gor18 p. 47 | The card claimed finitely many rational points for every hyperbolic curve. That is false for \(\mathbf P^1\setminus\{0,1,\infty\}\). Corrected; "anabelian" is now the theorem of Tamagawa and Mochizuki. Replaces Fal83. |
| `application-hilbert-two-points-diagonal` | FGI14 | Example 7.3.1 and Theorem 7.3.4 | Supported. Replaces Fog68. |
| `formula-surface-hilbert-points-dimension` | FGI14 | Theorems 7.2.3 and 7.3.4 | Supported. Replaces Fog68. |
| `card-5bd745bf9fb39e79` | Mil05 | Theorem 3.11 | Supported. Replaces Cho49. |
| `mmp-termination-adjunction` | BDPP12, Bea96, Sho86 | BDPP12 Corollary 0.3 and Theorem 2.6; Bea96 Corollary VI.18; Sho86 Corollary 1.8 | Supports the second equivalence, the surface case, and "terminates implies \(K_X\) not nef". No attached text states the first equivalence in every dimension; the card now proves it. Replaces Cor95. |
| `git-kirwan-partial-desingularization` | MS18 | §§4.1–4.2 | Supported, with the 35 centres of type \(4+4\). Replaces Kir85. |
| `k3-constant-cycle-beauville-voisin` | Huy16 | Chapter 12, Theorem 3.2 and Corollary 3.3 | Supported. Replaces BV04. |
| `card-d03dc5ca2d69bd48` | Huy16 | Chapter 15, Remark 3.3 | Supports the bound 3840 and the Kummer surface that attains it. The remark on the method of proof had no source and was removed. Replaces Kon99. |
| `card-34ee9fdbfea0ed5c` | Huy16 | Chapter 6, §5 and Theorem 5.1, p. 125 | Supports the semistable reduction and the model with trivial canonical bundle. Kul81 removed. |
| `card-e5204c524e5af7fb` | Huy16 | Chapter 6, Theorem 3.1 and Remark 3.2, p. 114 | Supports the surjectivity and its attribution. Loo81a and Siu81 removed. |
| `hodge-clemens-schmid-surface-specialization` | GPSZ22, Kul77 | GPSZ22 Corollary 6.3 and Theorem 6.4, p. 30; Kul77 §2.3, p. 960 | Supports the exact sequence of mixed Hodge structures with its twists. Replaces Mor84a. |
| `hodge-v-manifold-purity` | Dim92 | Appendix C, (C24)(iii) and (C25)(ii)–(iii), p. 243 | Supported: rational homology manifolds, thus V-manifolds, have the weights of a smooth variety, and pure cohomology when projective. Replaces PS08. |
| `hodge-harmonic-bundles-hitchin-equations` | Sim92 | Theorem 1, Lemma 1.2 and Corollary 1.3, pp. 19–20 | Supports the correspondence. Uniqueness of the metric up to scalars is a deduction from Lemma 1.2, given on the card. Replaces Hit87. |
| `hodge-unitary-and-rank-one` | Fri98, Sim92 | Fri98 Chapter 4, Theorem 26, and the text after it, pp. 105–106; Sim92 pp. 20–21 | Supports the unitary correspondence on a curve and the rank-one example. Replaces NS65. |
| `singularities-threefold-terminal-canonical` | KM98 | Theorem 5.22, p. 161 | Supports the implication from klt to rational. Elk81 removed. |

### Read only through another text

- `card-bbc73d2319c2d35e`, Gro55, Chapter I, §5: read in Grothendieck's own summary (*Annales de l'Institut Fourier* 4, 1952, 73–112), not in the memoir. The quantifiers of the equivalence were missing in the card. Corrected.

### No open copy

No open copy was found for And86, Ati82, BB96a, BV04, Bra47, Cho49, Cor95, DI87, Dri74, Dri87, Elk81, Fal83, Fog68, Gro09, Hit87, Kir85, Kon99, Kul81, Leb09, Loo81a, Mor84a, NS65, Pet83, PS08, SS99, Siu81 and Yu86. OpenAlex lists them as closed; PS08 has no DOI. No card cites them now.
