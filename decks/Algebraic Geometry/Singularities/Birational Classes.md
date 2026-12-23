---
title: "Algebraic Geometry::Singularities::Birational Classes"
---

::: {.front card-id="singularities-b-divisors-traces" tags="definition construction example" cite="[@EFG+25, Definition 2.8]"}
Define a Weil $\mathbb Q$-$b$-divisor, its trace, Cartier descent, and $b$-nefness. Give a blowup example showing why one trace does not determine a $b$-divisor.
:::

::: {.back card-id="singularities-b-divisors-traces"}
For normal $X$, a Weil $\mathbb Q$-$b$-divisor $\mathbf D$ assigns a $\mathbb Q$-Weil divisor $D_Y$ to each normal proper birational model $Y\to X$, with $g_*D_Z=D_Y$ for every $g:Z\to Y$. The divisor $D_Y$ is its trace on $Y$.

$\mathbf D$ is $\mathbb Q$-$b$-Cartier if it descends to some model $Y$: $D_Y$ is $\mathbb Q$-Cartier and $D_Z=g^*D_Y$ on every higher model. This is the Cartier closure $\overline{D_Y}$. It is $b$-nef over $S$ if it descends to a divisor nef over $S$.

Example: blow up a smooth surface at $p$, $f:Y\to X$, exceptional $E$. The Cartier closure $\overline E$ has trace $E$ on $Y$ but trace $f_*E=0$ on $X$. It differs from the zero $b$-divisor.
:::

::: {.front card-id="singularities-generalized-pairs" tags="definition comparison formula" cite="[@EFG+25, Definition 2.9]"}
Define a generalized pair and its log discrepancies. How does it recover an ordinary pair?
:::

::: {.back card-id="singularities-generalized-pairs"}
Over $\mathbb C$, data $(X,B,\mathbf M)/S$:

- $X$ normal, projective over $S$; $B\ge0$ an $\mathbb R$-Weil divisor.
- $\mathbf M$ an $\mathbb R$-$b$-Cartier $b$-divisor descending to an $S$-nef divisor on a birational model.
- $K_X+B+M_X$ is $\mathbb R$-Cartier.

On a higher model $f:Y\to X$ where $\mathbf M$ descends, define $B_Y$ by
$$K_Y+B_Y+M_Y=f^*(K_X+B+M_X),\qquad
A(E;X,B,\mathbf M)=1-\operatorname{coeff}_E B_Y.$$
Generalized klt: $A(E)>0$ for every prime divisor over $X$. Generalized lc: $A(E)\ge0$ for every such divisor. Allowing signed $B$ gives a generalized subpair.

$\mathbf M=0$ recovers ordinary pairs. If $\mathbf M=\overline{M_X}$ already descends to $X$, its pullbacks cancel, so discrepancies equal those of $(X,B)$; descent only on a higher model need not have this property.
:::

::: {.front card-id="singularities-lc-trivial-canonical-bundle" tags="definition formula example" cite="[@EFG+25, §2.3]"}
State the definition of an lc-trivial fibration and identify the discriminant and moduli divisors in its canonical bundle formula.
:::

::: {.back card-id="singularities-lc-trivial-canonical-bundle"}
Let $f:(X,B)\to Y$ be a projective surjection of normal complex varieties with connected fibers, $B$ a rational subboundary and $K_X+B$ $\mathbb Q$-Cartier. Lc-trivial means:

1. $(X,B)$ is sub-lc over the generic point of $Y$.
2. The sheaf defined by $f_*\mathcal O_X(\lceil\mathbf A^*(X,B)\rceil)$ has rank one. Here $\mathbf A$ is the discrepancy $b$-divisor and $\mathbf A^*$ is obtained by deleting its coefficient-$-1$ components; compute this sheaf on a resolution by pushforward.
3. $K_X+B\sim_{\mathbb Q}f^*D$ for a $\mathbb Q$-Cartier divisor $D$ on $Y$.

For a prime divisor $P\subset Y$, with threshold taken over $\eta_P$:
$$t_P=\sup\{t:(X,B+t f^*P)\text{ is sub-lc over }\eta_P\},\qquad
B_Y=\sum_P(1-t_P)P,\qquad M_Y=D-K_Y-B_Y.$$
Thus $K_X+B\sim_{\mathbb Q}f^*(K_Y+B_Y+M_Y)$. Taking these data on higher bases gives the moduli $b$-divisor, which is $b$-nef and $\mathbb Q$-$b$-Cartier under the lc-trivial fibration theorem.

Example: a smooth elliptic product $E\times Y\to Y$ has $B_Y=M_Y=0$. A smooth multiple fiber $mF$ contributes $1-1/m$ to $B_Y$, since its lc threshold is $1/m$.

The rank-one condition is automatic when $B$ is effective over the generic point.
:::

::: {.front card-id="singularity-mld-epsilon-lt" tags="definition comparison example" cite="[@AB14, §1]"}
Define minimal log discrepancy along a closed set and compare $\epsilon$-lt with $\epsilon$-lc. Compute the smooth-point example.
:::

::: {.back card-id="singularity-mld-epsilon-lt"}
For a normal pair $(X,\Delta)$ with $K_X+\Delta$ $\mathbb R$-Cartier, let $A(E,X,\Delta)=1+a(E,X,\Delta)$. For closed $W\subset X$:
$$\operatorname{mld}_W(X,\Delta)=
\inf_{\substack{E\text{ prime divisor over }X\\c_X(E)\subseteq W}}A(E,X,\Delta).$$
Include divisors on $X$, not only exceptional divisors; specify $W$. At a point $\eta$, use center exactly $\overline{\{\eta\}}$. In dimension at least two, a negative local infimum becomes $-\infty$; some conventions also replace negative curve values by $-\infty$.

| Condition | Every prime divisor $E$ over $X$ |
| --- | --- |
| $\epsilon$-lc | $A(E,X,\Delta)\ge\epsilon$ |
| $\epsilon$-lt | $A(E,X,\Delta)>\epsilon$ |

For a smooth closed point of an $n$-fold with zero boundary, mld is $n$. At an SNC point with coordinate boundary coefficients $b_1,\ldots,b_r\le1$, it is $n-\sum b_i$. Along the generic point of a divisor of coefficient $b$, it is $1-b$. A strict inequality for every valuation should not be replaced by a strict inequality for an infimum without checking attainment.
:::

::: {.front card-id="singularity-dlt-modification" tags="definition construction comparison" cite="[@AL19a, Definition 2.1]"}
Define a dlt modification of an lc pair. State the generalized surface convention for a boundary that is not lc.
:::

::: {.back card-id="singularity-dlt-modification"}
For an lc pair $(X,B)$, a dlt modification is a projective birational $f:Y\to X$ such that
$$Y\ \mathbb Q\text{-factorial},\qquad
B_Y=f_*^{-1}B+\sum_{E\ \mathrm{exceptional}}E,\qquad
(Y,B_Y)\ \mathrm{dlt},\qquad K_Y+B_Y=f^*(K_X+B).$$
Thus every extracted exceptional divisor has discrepancy $-1$.

For a normal surface with $B=\sum b_jB_j\ge0$, possibly non-lc, define $B_Y$ by the same crepant equality. Alexeev–Liu's dlt blowup requires:

- $Y$ $\mathbb Q$-factorial.
- $(Y,\sum\min(1,b_j)f_*^{-1}B_j+\sum E)$ dlt.
- $B_Y\ge f_*^{-1}B+\sum E$, equivalently extracted discrepancies $\le-1$.

An arbitrary log resolution is not a dlt modification: it may extract divisors of positive discrepancy. The blowup of a smooth point of a surface with zero boundary extracts discrepancy $1$.
:::

::: {.front card-id="singularity-dcc-standard-coefficients" tags="definition comparison example" cite="[@AL19a, §§2 and 6]"}
Define ACC and DCC for subsets of $\mathbb R$, the standard coefficient set, and iterated accumulation sets. Give examples separating the conditions.
:::

::: {.back card-id="singularity-dcc-standard-coefficients"}
| Property of $S\subset\mathbb R$ | Forbidden sequence in $S$ |
| --- | --- |
| ACC | Infinite strictly increasing sequence |
| DCC | Infinite strictly decreasing sequence |

Standard boundary coefficients:
$$\mathcal C_{\mathrm{std}}=\{1-1/m:m\in\mathbb Z_{>0}\}\cup\{1\}.$$
This set is DCC, not ACC; $1-1/m$ increases to $1$. It arises from tame ramification of order $m$. The set $\{1/m:m\ge1\}$ is ACC, not DCC.

$\operatorname{Acc}(S)$ consists of limits of sequences of **distinct** elements of $S$; the limit need not belong to $S$. Put $\operatorname{Acc}^0(S)=S$ and $\operatorname{Acc}^{k+1}(S)=\operatorname{Acc}(\operatorname{Acc}^k(S))$. Here $\operatorname{Acc}(\mathcal C_{\mathrm{std}})=\{1\}$ and its second accumulation set is empty.
:::

::: {.front card-id="singularity-embedded-snc-qlc" tags="definition construction" cite="[@AH12, §2, Definitions 2.6 and 2.10 and Proposition 2.11]"}
Define a globally embedded SNC pair and a quasi-log canonical structure. State the sheaf condition and the strata.
:::

::: {.back card-id="singularity-embedded-snc-qlc"}
A globally embedded SNC pair is $(Y,B_Y)$ with $Y$ a reduced SNC divisor in smooth $M$, $B_Y=D|_Y$, and $D$ a real divisor on $M$ sharing no components with $Y$, with $\operatorname{Supp}(D+Y)$ SNC.

A qlc structure on $[X,\omega]$ consists of a proper $f:(Y,B_Y)\to X$ with all coefficients of $B_Y\le1$ and
$$f^*\omega\sim_{\mathbb R}K_Y+B_Y,\qquad
\mathcal O_X\xrightarrow{\sim}f_*\mathcal O_Y(\lceil-B_Y^{<1}\rceil).$$
Here $B_Y^{<1}$ retains exactly the components with coefficient $<1$; $\omega$ is $\mathbb R$-Cartier. The rational version uses $\mathbb Q$ throughout.

On the normalization $\nu:Y^\nu\to Y$, define $\Theta$ by $K_{Y^\nu}+\Theta=\nu^*(K_Y+B_Y)$. Strata are components of $Y$ and images of lc centers of $(Y^\nu,\Theta)$. Their images under $f$ are qlc strata; those not irreducible components of $X$ are usually called qlc centers. Alexeev–Hacon includes components in its “qlc centers.”

An lc pair gives $\omega=K_X+\Delta$ and strata $X$ together with its lc centers.
:::

::: {.front card-id="definition-log-canonical-threshold" tags="definition application" cite="[@Pop21, Definition 2.6.4, Lemma 2.6.6, Example 2.6.9]"}
Define the log canonical threshold of an effective divisor on a smooth complex variety. How do discrepancies compute it? Compare a node and a cusp.
:::

::: {.back card-id="definition-log-canonical-threshold"}
For a nonzero effective divisor $D$ on smooth $X$,
$$\operatorname{lct}_p(X,D)=\sup\{c\ge0:(X,cD)\text{ is log canonical near }p\}.$$
On a log resolution $\pi:Y\to X$, write $\pi^*D=\sum b_iE_i$ and $K_Y-\pi^*K_X=\sum a_iE_i$, including strict transforms with $a_i=0$. Then
$$\operatorname{lct}_p(X,D)=\min_{\substack{b_i>0\\p\in\pi(E_i)}}\frac{a_i+1}{b_i}.$$
The numerator is the log discrepancy. This gives a threshold for how much boundary can be added before log canonicity fails.

At the origin, $x^ay^b=0$ has threshold $\min(1/a,1/b)$ for positive integers $a,b$. A node $xy=0$ therefore has threshold one; the cusp $y^2-x^3=0$ has threshold $5/6$. Multiplicity alone does not distinguish these singularities.
:::

::: {.front card-id="singularity-lct-singular-negative" tags="definition application example" cite="[@KK13, Definition 8.4; @KM98, Corollaries 2.31 and 2.32]"}
Define $\operatorname{lct}(X,D)$ for an effective $\mathbb Q$-Cartier $D$ on a $\mathbb Q$-Gorenstein variety $X$. Compute it on a log resolution. When is it negative, and when is it $-\infty$? Test cones over smooth plane curves.
:::

::: {.back card-id="singularity-lct-singular-negative"}
$$\operatorname{lct}(X,D)=\sup\{t\in\mathbb R:(X,tD)\text{ lc}\},\qquad\sup\emptyset=-\infty.$$
For $t<0$, $tD$ has negative coefficients: lc means sub-lc.

On a log resolution $f:Y\to X$ of $(X,D)$, let $F$ run over the exceptional divisors and the strict transforms of components of $D$. Put $A(F,X)=1+a(F,X)$ and $m_F=\operatorname{coeff}_F f^*D$. In $K_Y+\Delta_Y(t)=f^*(K_X+tD)$, the coefficient of $F$ is $1-A(F,X)+tm_F$. One resolution serves every $t$, so
$$(X,tD)\text{ lc}\iff t\,m_F\le A(F,X)\quad\forall F.$$

| Condition | $\operatorname{lct}(X,D)$ |
| --- | --- |
| Some $F$ with $m_F=0$ has $A(F,X)<0$ ($X$ not lc away from $\operatorname{Supp}D$) | $-\infty$ |
| Otherwise | $\min_{m_F>0}A(F,X)/m_F$ |

Thus $\operatorname{lct}\ge0$ iff $X$ is lc. On smooth $X$ this is the formula $\min(a_i+1)/b_i$.

**Cones.** $X_d$ is the affine cone over a smooth plane curve $C_d$ of degree $d$, and $D=(\ell=0)$ for a linear form $\ell$ whose line meets $C_d$ transversally: $d$ lines through the vertex. Blow up the vertex: $E\cong C_d$, $a(E,X_d)=2-d$, and $f^*D=D'+E$, since $\ell$ vanishes to order one on $E$. The $d$ fibres in $D'$ meet $E$ transversally, so this is a log resolution.

| $d$ | $A(E,X_d)$ | $\operatorname{lct}(X_d,D)=\min(1,3-d)$ |
| --- | --- | --- |
| $2$ | $1$ | $1$ |
| $3$ | $0$ | $0$ |
| $4$ | $-1$ | $-1$ |

For $d=4$, $X_4$ is not lc, but $(X_4,-D)$ is sub-lc: subtracting $D$ raises $A(E)$ by one. A Cartier divisor $D$ that misses the vertex has $m_E=0$, so $\operatorname{lct}(X_4,D)=-\infty$.
:::

::: {.front card-id="singularity-pair-discrepancies" tags="definition"}
Define discrepancies and log discrepancies for a complex pair $(X,\Delta)$ and state the klt and log canonical conditions.
:::

::: {.back card-id="singularity-pair-discrepancies"}
Assume $X$ normal, $\Delta\ge0$ a $\mathbb Q$-divisor, and $K_X+\Delta$ $\mathbb Q$-Cartier. For $f:Y\to X$ birational with $Y$ smooth, write
$$K_Y=f^*(K_X+\Delta)+\sum_E a(E,X,\Delta)E,\qquad A(E,X,\Delta)=1+a(E,X,\Delta).$$
Include strict transforms of boundary components in the sum. The pair is klt if every $A(E,X,\Delta)>0$, and log canonical if every $A(E,X,\Delta)\ge0$, over all prime divisors on all birational models. A boundary component of coefficient $b$ has discrepancy $-b$.
:::

::: {.front card-id="singularity-subboundary-crepant-pullback" tags="definition comparison example" cite="[@KM98, Definitions 2.25 and 2.34, Lemma 2.30 and Corollary 2.31; @KK13, Definition 2.8]"}
Define sub-boundary and boundary. Write the discrepancy formula of a pair on a normal partial resolution, and restate canonical and lc as inequalities of divisors. Why does crepant pullback lead to sub-boundaries? Give the blowup example.
:::

::: {.back card-id="singularity-subboundary-crepant-pullback"}
$X$ normal, $B=\sum b_jB_j$ with distinct prime $B_j$ and $b_j\in\mathbb Q$:

| Name | Coefficients |
| --- | --- |
| Sub-boundary | all $b_j\le1$ |
| Boundary | all $0\le b_j\le1$ |

Assume $K_X+B$ $\mathbb Q$-Cartier. For proper birational $f:Y\to X$, $Y$ normal, with exceptional primes $E_i$:
$$K_Y+f^{-1}_*B=f^*(K_X+B)+\sum_i a(X,B,E_i)E_i.$$
$a(X,B,E)$ depends only on the valuation of $E$, not on $f$. A resolution of $Y$ is an isomorphism at the generic point of each $E_i$, so normal partial resolutions and smooth models test the same divisors.

- klt: $b_j<1$ and $a(X,B,E)>-1$ for every exceptional $E$.
- lc: $b_j\le1$ and $a(X,B,E)\ge-1$ for every exceptional $E$. If $\dim X\ge2$, the exceptional test alone forces $b_j\le1$.
- Negative $b_j$ is allowed (sub-klt, sub-lc). Sources differ on whether "klt" and "lc" include these.

**Inequality forms**, for every such $f$:
$$X\text{ canonical}\iff f^*K_X\le K_Y,\qquad (X,B)\text{ lc}\iff f^*(K_X+B)\le K_Y+f^{-1}_*B+\sum_iE_i.$$
The coefficient of $E_i$ in the difference of the two sides is $a(X,B,E_i)$, respectively $a(X,B,E_i)+1$.

**Crepant pullback.** Define $B_Y$ by $K_Y+B_Y=f^*(K_X+B)$. Then
$$B_Y=f^{-1}_*B-\sum_ia(X,B,E_i)E_i,\qquad f_*B_Y=B,$$
and $a(F,Y,B_Y)=a(F,X,B)$ for every divisor $F$ over $X$. So $(X,B)$ is lc (klt) iff $(Y,B_Y)$ is sub-lc (sub-klt). A positive discrepancy gives a negative coefficient of $B_Y$.

Example: blow up a point of a smooth surface, $B=0$. Then $K_Y=f^*K_X+E$, so $B_Y=-E$: a sub-boundary, not a boundary. The pair $(Y,-E)$ is sub-klt, as $X$ is klt.
:::

::: {.front card-id="singularity-rational-definition" tags="definition"}
Define rational singularities for a normal complex variety $X$.
:::

::: {.back card-id="singularity-rational-definition"}
For one, equivalently every, resolution $f:Y\to X$,
$$R^if_*\mathcal O_Y=0\quad(i>0).$$
Normality gives $f_*\mathcal O_Y=\mathcal O_X$.
:::

::: {.front card-id="singularity-dlt-definition" tags="definition"}
Define a divisorially log terminal pair $(X,\Delta)$ over $\mathbb C$.
:::

::: {.back card-id="singularity-dlt-definition"}
Assume $X$ normal, $\Delta$ an effective $\mathbb Q$-divisor with coefficients at most $1$, and $K_X+\Delta$ $\mathbb Q$-Cartier. The pair is dlt if there exists a proper birational morphism $f:Y\to X$ such that:

- $Y$ is smooth;
- the exceptional locus is a divisor (possibly empty), and its union with the support of the strict transform $f_*^{-1}\Delta$ has simple normal crossings;
- every $f$-exceptional prime divisor $E$ satisfies $a(E,X,\Delta)>-1$.

The first two conditions say that $f$ is a log resolution. The last condition is required on at least one such resolution. For two coefficient-one coordinate axes on $\mathbb A^2$, the identity meets all three conditions: the axes have simple normal crossings and there are no exceptional divisors to test. Blowing up their intersection produces discrepancy $-1$, so that resolution fails the last condition. The pair remains dlt. Requiring the inequality for every exceptional divisor over $X$ would instead give plt.
:::

::: {.front card-id="singularity-snc-pair-example" tags="application"}
Let $D_1,D_2$ be the coordinate axes in $\mathbb A^2_{\mathbb C}$. For $a,b\ge0$, when is $(\mathbb A^2,aD_1+bD_2)$ klt or log canonical? What discrepancy appears on blowing up the origin? Refine the classification to plt and dlt, and identify the lc centers.
:::

::: {.back card-id="singularity-snc-pair-example"}
It is klt iff $a,b<1$, and log canonical iff $a,b\le1$. The exceptional divisor has
$$a(E,\mathbb A^2,aD_1+bD_2)=1-a-b.$$
For $a=b=1$ the pair is dlt and log canonical, but not klt.

| Coefficients | Classification | lc centers |
| --- | --- | --- |
| $a,b<1$ | klt, hence plt and dlt | None |
| $a=1,\ b<1$ | plt, not klt | $D_1$ |
| $a<1,\ b=1$ | plt, not klt | $D_2$ |
| $a=b=1$ | dlt, not plt | $D_1,D_2,\{0\}$ |
| $\max(a,b)>1$ | Not lc | The lc-center terminology above assumes an lc pair |

In the double coefficient-one case, the axes themselves have discrepancy $-1$, and the exceptional curve of the blowup supplies the center $\{0\}$. The non-klt locus is still just $D_1\cup D_2$; listing its irreducible components alone misses the smaller lc center.
:::

::: {.front card-id="singularity-surface-class-examples" tags="application"}
Classify the surface germs $xy=z^2$ and $\frac13(1,1)$ as terminal, canonical, or klt.
:::

::: {.back card-id="singularity-surface-class-examples"}
The $A_1$ germ $xy=z^2$ is canonical and klt but not terminal: its exceptional $(-2)$-curve has discrepancy $0$. The quotient $\frac13(1,1)$ has a single exceptional $(-3)$-curve with discrepancy $-1/3$, so it is klt but not canonical. Terminal complex surface singularities are smooth.
:::

::: {.front card-id="singularity-slc-node-example" tags="application"}
Why is the curve germ $xy=0$ semi-log-canonical but not log canonical as a variety? Compare it with the same equation used as a boundary on $\mathbb A^2$.
:::

::: {.back card-id="singularity-slc-node-example"}
It is not normal, so it does not satisfy the normality hypothesis for log canonical varieties. Its normalization is two smooth branches, each with the origin as conductor boundary of coefficient $1$. Those pairs are log canonical, and the nodal curve is Gorenstein and satisfies $S_2$, so it is slc.

For $D=V(xy)\subset\mathbb A^2$, the ambient pair $(\mathbb A^2,D)$ is dlt and lc, but not plt. Here normality is required of $\mathbb A^2$, not of the boundary $D$. Thus the same equation gives an slc variety and the boundary of an lc pair; these are different objects.
:::

::: {.front card-id="card-704cc7c711f84485"}
For a normal complex variety $X$ with $K_X$ $\mathbb Q$-Cartier, define terminal, canonical, and klt singularities by discrepancies.
:::

::: {.back card-id="card-704cc7c711f84485"}
For every prime exceptional divisor $E$ on a smooth birational model $f:Y\to X$, use
$$K_Y=f^*K_X+\sum_E a(E,X)E.$$
Terminal means $a(E,X)>0$; canonical means $a(E,X)\ge0$; klt means $a(E,X)>-1$, for all such $E$.
:::

::: {.front card-id="theorem-rational-singularities" tags="theorem"}
Let $Y$ be a complex variety with rational singularities and $f:X\to Y$ a resolution. State the direct-image identities. What do klt singularities imply?
:::

::: {.back card-id="theorem-rational-singularities"}
One has
$$f_*\mathcal O_X=\mathcal O_Y,\qquad R^if_*\mathcal O_X=0\quad(i>0).$$
A normal complex variety with klt singularities has rational singularities. Rational singularities are Cohen–Macaulay, so klt varieties are Cohen–Macaulay.
:::

::: {.front card-id="card-a07cec7de306d8eb"}
What is a log canonical center of a log canonical pair $(X,\Delta)$?
:::

::: {.back card-id="card-a07cec7de306d8eb"}
A subvariety $c_X(E)$ that is the center of a prime divisor over $X$ with $a(E,X,\Delta)=-1$. The union of these centers is the non-klt locus.

Example: $(\mathbb A^2,\{x=0\})$ has the line $\{x=0\}$ as an lc center, although the underlying variety is smooth and has rational singularities. The center depends on the boundary.
:::

::: {.front card-id="card-e65c8bbc605edf10"}
Define a semi-log-canonical pair $(X,\Delta)$ over $\mathbb C$, including its normalization criterion.
:::

::: {.back card-id="card-e65c8bbc605edf10"}
The scheme $X$ is reduced, equidimensional, of finite type, satisfies $S_2$, and has only nodes or regular points in codimension one. The effective $\mathbb Q$-divisor $\Delta$ has no component in the codimension-one singular locus, and $K_X+\Delta$ is $\mathbb Q$-Cartier.
For the normalization $\nu:\bar X\to X$, reduced conductor divisor $B$, and strict transform $\bar\Delta$, the pair $(\bar X,B+\bar\Delta)$ is log canonical:
$$K_{\bar X}+B+\bar\Delta=\nu^*(K_X+\Delta).$$
:::

::: {.front card-id="singularity-pair-hierarchy" tags="definition application" cite="[@KK13, Definition 13 and discussion]"}
Organize klt, plt, dlt, and lc pairs into an implication chain. Compare their discrepancy tests and give a simple example separating each adjacent class.
:::

::: {.back card-id="singularity-pair-hierarchy"}
Work over $\mathbb C$ with $X$ normal, $0\le\Delta\le1$, and $K_X+\Delta$ $\mathbb Q$-Cartier. Write $A(E)=a(E)+1$. Then
$$\mathrm{klt}\ \Longrightarrow\ \mathrm{plt}\ \Longrightarrow\ \mathrm{dlt}\ \Longrightarrow\ \mathrm{lc}.$$

| Class | Discrepancy test |
| --- | --- |
| Kawamata log terminal (klt) | $A(E)>0$ for every prime divisor over $X$, including divisors on $X$ |
| Purely log terminal (plt) | $A(E)>0$ for every exceptional prime divisor over $X$ |
| Divisorially log terminal (dlt) | Some log resolution has $A(E)>0$ for every exceptional divisor on that resolution |
| Log canonical (lc) | $A(E)\ge0$ for every prime divisor over $X$, including divisors on $X$ |

Here a log resolution is a proper birational $f:Y\to X$ with $Y$ smooth and exceptional locus a divisor (possibly empty), whose union with the support of $f_*^{-1}\Delta$ has simple normal crossings.

- **plt, not klt:** $(\mathbb A^2,D_1)$ for a coordinate axis $D_1$; $A(D_1)=0$.
- **dlt, not plt:** $(\mathbb A^2,D_1+D_2)$ for both axes; the identity witnesses dlt, but blowing up their intersection gives $A(E)=0$.
- **lc, not dlt:** the affine cone over a smooth plane cubic, with zero boundary; its exceptional elliptic curve has $A(E)=0$.

For $\Delta=0$, klt, plt, and dlt coincide. The differences between them concern how coefficient-one boundary components meet and behave.
:::

::: {.front card-id="singularity-variety-hierarchy" tags="definition application"}
Compare terminal, canonical, klt, and lc complex varieties in one discrepancy table. Separate the classes using familiar surface singularities. How does this differ from the hierarchy for pairs?
:::

::: {.back card-id="singularity-variety-hierarchy"}
Assume $X$ normal and $K_X$ $\mathbb Q$-Cartier, with zero boundary. For exceptional prime divisors over $X$:

| Class | Discrepancy $a(E,X)$ | Log discrepancy $A(E,X)$ |
| --- | --- | --- |
| Terminal | $>0$ | $>1$ |
| Canonical | $\ge0$ | $\ge1$ |
| klt | $>-1$ | $>0$ |
| lc | $\ge-1$ | $\ge0$ |

Thus
$$\text{smooth}\ \Longrightarrow\ \text{terminal}\ \Longrightarrow\ \text{canonical}\ \Longrightarrow\ \mathrm{klt}\ \Longrightarrow\ \mathrm{lc}.$$
The surface examples are:

- $xy=z^2$: canonical, not terminal; the exceptional $(-2)$-curve has $a=0$.
- $\frac13(1,1)$: klt, not canonical; the exceptional $(-3)$-curve has $a=-1/3$.
- A cone over a smooth plane cubic: lc, not klt; the exceptional elliptic curve has $a=-1$.

Terminal surfaces are smooth. This equivalence is special to surfaces: the threefold ordinary double point $xy-zw=0$ is singular and terminal; blowing up its vertex gives a smooth resolution with exceptional quadric and discrepancy $1$.

Divisors already on $X$ have $a=0$ when $\Delta=0$, so terminality must test exceptional divisors. For pairs with boundary, use the separate klt–plt–dlt–lc chain; the zero-boundary implication canonical $\Rightarrow$ klt must not be applied to arbitrary boundary pairs. For example $(\mathbb A^2,D_1)$ has nonnegative exceptional discrepancies but is not klt.
:::

::: {.front card-id="singularity-log-resolution-test" tags="definition application" cite="[@KK13, Lemma 15 and Corollary 17]"}
What is a log resolution of a complex pair? How does it turn the klt/lc conditions into a finite calculation? Give the discrepancy formula for blowing up a smooth center, including boundary contributions.
:::

::: {.back card-id="singularity-log-resolution-test"}
For normal $X$ and an effective $\mathbb Q$-divisor $\Delta$ with $K_X+\Delta$ $\mathbb Q$-Cartier, a log resolution is a proper birational morphism $f:Y\to X$ with $Y$ smooth, exceptional locus a divisor, and
$$\operatorname{Exc}(f)\cup\operatorname{Supp}(f_*^{-1}\Delta)$$
a simple normal crossings divisor. In characteristic zero one can choose it to be an isomorphism over the locus where the pair is already simple normal crossings.

Compute
$$K_Y+\Delta_Y=f^*(K_X+\Delta),\qquad a(E,X,\Delta)=-\operatorname{coeff}_E\Delta_Y.$$
The divisor $\Delta_Y$ may have negative coefficients. Check every component of $\Delta_Y$, including strict transforms:

- klt iff every coefficient is $<1$;
- lc iff every coefficient is $\le1$.

These tests on a log resolution control further blowups. Checking only exceptional components misses a boundary coefficient greater than one even when $X$ is smooth.

For the blowup of a smooth center $Z$ of codimension $c\ge2$ in smooth $X$, with $\Delta=\sum b_iD_i$,
$$K_Y=f^*K_X+(c-1)E,\qquad f^*D_i=D_i'+m_iE,\qquad m_i=\operatorname{mult}_Z D_i,$$
so
$$a(E,X,\Delta)=c-1-\sum_i b_im_i,\qquad A(E,X,\Delta)=c-\sum_i b_im_i.$$
The axes give $a(E)=1-a-b$. This calculation detects a violating divisor immediately; passing it alone is not sufficient unless the chosen morphism resolves the whole pair.
:::

::: {.front card-id="singularity-plane-cone-repertoire" tags="application"}
Let $C_d\subset\mathbb P^2$ be a smooth plane curve of degree $d\ge2$, and let $X_d$ be its affine cone. Use one blowup to compare its discrepancy, rationality, and lc behavior as $d$ changes.
:::

::: {.back card-id="singularity-plane-cone-repertoire"}
Blowing up the vertex gives $f:Y\to X_d$ with exceptional curve $E=C_d$ and $E^2=-d$. The cone is a normal hypersurface, hence Gorenstein, and
$$K_Y=f^*K_{X_d}+aE.$$
Adjunction gives
$$(a+1)E^2=(K_Y+E)E=2g(C_d)-2=d(d-3),\qquad a=2-d.$$

| Degree | Exceptional curve | Discrepancy | Singularity |
| --- | --- | --- | --- |
| $2$ | $\mathbb P^1$, square $-2$ | $0$ | $A_1$: canonical, klt, rational, not terminal |
| $3$ | Elliptic, square $-3$ | $-1$ | Simple elliptic: lc, not klt, not rational |
| $d\ge4$ | Genus $(d-1)(d-2)/2$ | $\le-2$ | Not lc, not rational |

For $d\ge3$, $H^1(C_d,\mathcal O_{C_d})\ne0$ obstructs rational singularities of the cone. Thus a normal Gorenstein, Cohen–Macaulay singularity need not be rational or lc. Changing the degree of the same construction supplies both counterexamples.
:::

::: {.front card-id="singularity-adjunction-boundary-comparison" tags="theorem application" cite="[@KK13, Adjunction]"}
How do adjunction and inversion of adjunction compare ambient plt/lc pairs with singularities on a boundary divisor? Compute the boundary for coordinate axes and for a cyclic quotient.
:::

::: {.back card-id="singularity-adjunction-boundary-comparison"}
Let $X$ be normal over $\mathbb C$, $S$ a normal prime divisor, and $\Delta\ge0$ with $S\not\subset\operatorname{Supp}\Delta$ and $K_X+S+\Delta$ $\mathbb Q$-Cartier. Adjunction defines the different $B_S=\operatorname{Diff}_S(\Delta)$ by the residue construction, with
$$(K_X+S+\Delta)|_S=K_S+B_S.$$
Then
$$\begin{aligned}
(X,S+\Delta)\text{ plt near }S&\iff(S,B_S)\text{ klt},\\
(X,S+\Delta)\text{ lc near }S&\iff(S,B_S)\text{ lc}.
\end{aligned}$$
For a nonnormal $S$, lc inversion of adjunction uses its normalization and the different there, including the conductor contribution. Plt forces $S$ to be normal.

- For smooth $X$ and $S$, $B_S=\Delta|_S$. On $\mathbb A^2$, take $S=(x=0)$ and $\Delta=b(y=0)$. Then $B_S=b[0]$: plt holds for $b<1$, lc for $b\le1$.
- For $X=\mathbb A^2/\mu_r$, with $\zeta(u,v)=(\zeta u,\zeta v)$ and $r\ge2$, let $S$ be the image of $(u=0)$. Then $S\cong\mathbb A^1$ and $\operatorname{Diff}_S(0)=(1-1/r)[0]$. On the cover of $S$, $t=v^r$ has ramification order $r-1$, so $r\,\operatorname{coeff}_0 B_S=r-1$. Even with $\Delta=0$, the different records the ambient quotient singularity.
:::

::: {.front card-id="singularity-inversion-adjunction-nonnormal" tags="theorem example" cite="[@Kaw07, Theorem; @KM98, Remark 5.47; @KK13, Corollary 2.32 and Theorem 4.9]"}
State lc inversion of adjunction for a reduced, possibly nonnormal divisor $D$: on the normalization, and in the slc form. What does "$D$ Cartier in codimension $2$" give? Test two and three planes through a line in $\mathbb A^3$.
:::

::: {.back card-id="singularity-inversion-adjunction-nonnormal"}
Characteristic $0$. $X$ normal, $D$ a reduced Weil divisor, $B\ge0$ a $\mathbb Q$-divisor with no component in common with $D$, $K_X+D+B$ $\mathbb Q$-Cartier. Let $\nu:D^\nu\to D$ be the normalization and define the different by
$$K_{D^\nu}+\operatorname{Diff}_{D^\nu}(B)=\nu^*\bigl((K_X+D+B)|_D\bigr).$$
The different is effective.

**Kawakita.**
$$(X,D+B)\text{ lc near }D\iff(D^\nu,\operatorname{Diff}_{D^\nu}(B))\text{ lc}.$$
Kawakita states this for $\mathbb R$-divisors.

**$D$ Cartier in codimension $2$.** Then $K_D=(K_X+D)|_D$, with no correction from singularities of $X$ along $D$. The different is $\nu^*(B|_D)$ plus the conductor contribution of $D^\nu\to D$. At a node of $D$, that contribution is the reduced conductor $C$.

**slc form.** lc near $D$ forces $D$ to be nodal at each codimension-one point of $D$. If $D$ is also $S_2$, the normalization criterion for slc gives
$$(X,D+B)\text{ lc near }D\iff(D,B|_D)\text{ slc},$$
since $(D^\nu,C+\nu^{-1}_*(B|_D))$ is the normalized pair of $(D,B|_D)$. $S_2$ is part of the definition of slc; Kawakita's statement concerns $D^\nu$ only.

**Examples in $\mathbb A^3$.**

- $D=(xy=0)$, $B=b(z=0)$, $b\ge0$. $D^\nu$ is two planes, each with conductor line $L=(x=y=0)$, and $\operatorname{Diff}=L+b(z=0)$. Both sides are lc iff $b\le1$. $D$ is a hypersurface, hence $S_2$, so $(D,b(z=0)|_D)$ is slc iff $b\le1$.
- $D=(xy(x-y)=0)$: three planes through $L$. $D$ is not nodal along $L$. Blow up $L$: codimension $2$, $\operatorname{mult}_LD=3$, so $a(E,\mathbb A^3,D)=1-3=-2<-1$. Neither side is lc.
:::

::: {.front card-id="singularity-finite-cover-lc-transfer" tags="theorem construction example" cite="[@KM98, Proposition 5.20; @KK13, 2.42 and Corollary 2.43]"}
How do log discrepancies change under a finite morphism? Deduce lc/klt transfer for finite and for generically finite morphisms, and for a finite quotient $X\to X/G$. What boundary appears on the quotient? Test a reflection.
:::

::: {.back card-id="singularity-finite-cover-lc-transfer"}
Characteristic $0$. $g:X'\to X$ finite surjective, $X,X'$ normal. Define $\Delta'$ by $K_{X'}+\Delta'=g^*(K_X+\Delta)$: pull back over the smooth locus of $X$ and extend.

- $K_X+\Delta$ $\mathbb Q$-Cartier $\iff$ $K_{X'}+\Delta'$ $\mathbb Q$-Cartier.
- A divisor $F$ over $X'$ lies over a divisor $E$ over $X$. If $r$ is the ramification index along $F$, then
$$A(F,X',\Delta')=r\,A(E,X,\Delta).$$
Every $E$ arises this way.
- Hence $(X,\Delta)$ is klt (plt, lc) $\iff$ $(X',\Delta')$ is. Not for dlt. Not for canonical or terminal downward: $\mathbb A^2\to\frac13(1,1)$ has smooth source and klt, non-canonical target.

**Generically finite.** $f:Y\to X$ proper, surjective, generically finite; $K_Y+B_Y=f^*(K_X+B)$. Stein factorization gives $Y\xrightarrow{h}Z\xrightarrow{g}X$ with $h$ birational and $g$ finite. The crepant birational step preserves all discrepancies; the finite step multiplies log discrepancies by $r$. So $(X,B)$ is lc $\iff$ $(Y,B_Y)$ is lc. $B_Y$ can have negative coefficients, so lc means sub-lc.

**Quotients.** $G$ finite acting on normal $X$, $q:X\to Y=X/G$. A prime $R\subset X$ with inertia of order $r$ over $B=q(R)$ satisfies $q^*B=rR$, and $K_X=q^*K_Y+\sum(r-1)R$. For $G$-invariant coefficients $b_R$:
$$K_X+\sum b_RR=q^*\Bigl(K_Y+\sum\bigl(1-\tfrac{1-b_R}{r}\bigr)B\Bigr).$$
Coefficient $1$ stays $1$; coefficient $0$ becomes $1-\frac1r$.

- $X$ lc (klt) $\Rightarrow$ $(Y,\sum(1-\frac1r)B)$ lc (klt). If $G$ acts freely in codimension one, then $K_X=q^*K_Y$ and $Y$ is lc (klt).
- $(X,D_X)$ lc with $D_X$ reduced, $G$-invariant, and containing every ramification divisor $\Rightarrow$ $K_X+D_X=q^*(K_Y+D_Y)$, so $(Y,D_Y)$ is lc.

Example: $x\mapsto-x$ on $\mathbb A^2$. Then $Y=\mathbb A^2$ with $u=x^2$, $v=y$, branch line $B=(u=0)$, $r=2$:
$$K_{\mathbb A^2_{x,y}}=q^*\bigl(K_{\mathbb A^2_{u,v}}+\tfrac12B\bigr).$$
The pair $(\mathbb A^2,\frac12B)$ is klt. Without the reflection, $\mu_r$ acting by $(\zeta,\zeta^a)$, $\gcd(a,r)=1$, acts freely in codimension one, so $\frac1r(1,a)$ is klt.
:::

::: {.front card-id="singularity-local-algebra-comparison" tags="definition application" cite="[@Pop24, Proposition 1.2.6, Remark 1.2.20, Theorem 1.2.21; @KM98, (2.17), Proposition 5.15]"}
For a normal complex variety, compare Cohen–Macaulay, Gorenstein, $\mathbb Q$-Gorenstein, factorial, and $\mathbb Q$-factorial. How do rational and canonical singularities connect to them? Give counterexamples to tempting converses.
:::

::: {.back card-id="singularity-local-algebra-comparison"}
| Property | Local condition |
| --- | --- |
| Cohen–Macaulay (CM) | $\operatorname{depth}\mathcal O_{X,x}=\dim\mathcal O_{X,x}$ for every $x$ |
| Gorenstein | CM and the dualizing sheaf $\omega_X$ is invertible |
| $\mathbb Q$-Gorenstein | $K_X$ is $\mathbb Q$-Cartier; equivalently some positive reflexive power $\omega_X^{[m]}=(\omega_X^{\otimes m})^{**}$ is invertible locally |
| Locally factorial | Every Weil divisor is Cartier; local rings are UFDs |
| $\mathbb Q$-factorial | Every Weil divisor has a positive Cartier multiple |

Thus Gorenstein implies CM and $\mathbb Q$-Gorenstein, while factorial implies $\mathbb Q$-factorial implies $\mathbb Q$-Gorenstein. The latter conditions concern all Weil divisors versus just the canonical class. Cartier $K_X$ alone does not imply Gorenstein: CM is also required.

Over $\mathbb C$,
$$\text{canonical}\ \Longrightarrow\ \mathrm{klt}\ \Longrightarrow\ \text{rational}\ \Longrightarrow\ \mathrm{CM}.$$
For normal Gorenstein varieties, rational, canonical, and klt are equivalent: Cartier $K_X$ makes discrepancies integral, and rational Gorenstein singularities are canonical.

- $\frac13(1,1)$ is klt, rational, CM, and $\mathbb Q$-factorial, but not Gorenstein or canonical. The form $du\wedge dv$ transforms by $\zeta^2$, giving canonical index $3$.
- The cone over a smooth plane cubic is Gorenstein and CM, but not rational.
- The $A_1$ surface germ has local class group $\mathbb Z/2$: it is Gorenstein and $\mathbb Q$-factorial, but not factorial.
- The threefold node $xy-zw=0$ is Gorenstein, terminal, and rational, but not $\mathbb Q$-factorial: its local class group is $\mathbb Z$.
- A cone over an Enriques surface embedded by a very ample line bundle with projectively normal image is rational and $\mathbb Q$-Gorenstein but not klt. Rationality does not reverse the klt implication even after imposing the rational Cartier hypothesis.
:::

::: {.front card-id="singularity-cone-cartier-comparison" tags="application"}
Compare the affine cones over $\mathbb P^1\times\mathbb P^1$ polarized by $\mathcal O(1,1)$ and by $\mathcal O(1,2)$. What do they show about rational singularities, $\mathbb Q$-Gorenstein, and $\mathbb Q$-factorial?
:::

::: {.back card-id="singularity-cone-cartier-comparison"}
Write $V=\mathbb P^1\times\mathbb P^1$, $L=\mathcal O(a,b)$ with $a,b>0$, and
$$X_L=\operatorname{Spec}\bigoplus_{m\ge0}H^0(V,L^m).$$
These embeddings are projectively normal. The blowup of the vertex is the total space of $L^{-1}$. Künneth gives
$$H^i(V,L^m)=0\quad(i>0,\ m\ge0),$$
so both cones have rational singularities.

At the vertex the divisor class group is
$$\operatorname{Pic}(V)/\mathbb Z[L]=\mathbb Z^2/\mathbb Z(a,b).$$
The canonical class is represented by $K_V=(-2,-2)$. Hence $X_L$ is $\mathbb Q$-Gorenstein exactly when $K_V$ is rationally proportional to $L$.

| Polarization | Cone |
| --- | --- |
| $(1,1)$ | The threefold node $xy-zw=0$; $K_V=-2L$, so $K_{X_L}$ is Cartier |
| $(1,2)$ | Rational, but not $\mathbb Q$-Gorenstein: $(-2,-2)$ is not proportional to $(1,2)$ |

Both class groups have positive rank, so neither cone is $\mathbb Q$-factorial. Thus rationality alone does not even guarantee that the usual zero-boundary discrepancy classes are defined. The $\mathbb Q$-Cartier hypothesis must be checked.
:::

::: {.front card-id="singularity-torsion-canonical-cones" tags="application" cite="[@KK13, Example 50]"}
Use cones over familiar surfaces with torsion canonical bundle to separate lc, rational, Cohen–Macaulay, and Gorenstein singularities. Compare a product of elliptic curves, a K3 surface, and an Enriques surface.
:::

::: {.back card-id="singularity-torsion-canonical-cones"}
Let $V$ be one of these smooth complex surfaces and $L$ a very ample line bundle whose complete linear system embeds $V$ as a projectively normal variety. Set
$$X=\operatorname{Spec}\bigoplus_{m\ge0}H^0(V,L^m).$$
Blowing up the vertex gives the total space of $L^{-1}$ with exceptional divisor $V$. Since $K_V$ is torsion, $K_X$ is $\mathbb Q$-Cartier and the exceptional discrepancy is $-1$: these cones are lc, not klt, and therefore Du Bois.

Kodaira vanishing removes higher cohomology of $L^m$ for $m>0$. The remaining degree-zero cohomology distinguishes the cones:

| Base $V$ | $h^1(\mathcal O_V)$ | $h^2(\mathcal O_V)$ | Cone at its vertex |
| --- | --- | --- | --- |
| $E_1\times E_2$ | $2$ | $1$ | Not CM, not rational; $K_X$ Cartier but not Gorenstein |
| K3 | $0$ | $1$ | CM and Gorenstein, not rational |
| Enriques | $0$ | $0$ | Rational and CM; canonical index $2$, not Gorenstein |

For these surface bases, CM requires $H^1(V,L^m)=0$ for all integers $m$; Serre duality handles negative $m$. Rationality additionally requires vanishing of $H^2(V,L^m)$ for $m\ge0$. Thus lc and Du Bois need not imply CM, while rational and $\mathbb Q$-Gorenstein need not imply klt.

This is the same cone construction as the simple elliptic example, with the base replaced by a familiar surface.
:::

::: {.front card-id="singularity-du-bois-definition-use" tags="definition theorem application" cite="[@KS11, Definition 4.3, Theorem 4.2, Corollaries 5.5 and 8.4, §10]"}
Define Du Bois singularities. Place them relative to rational, lc/slc, and seminormal singularities, and state a cohomological use for proper varieties.
:::

::: {.back card-id="singularity-du-bois-definition-use"}
For a reduced complex variety $X$, let $\underline\Omega_X^0$ be the degree-zero graded piece of the filtered Du Bois complex. Equivalently, using a proper smooth hyperresolution $\epsilon:X_\bullet\to X$,
$$\underline\Omega_X^0\simeq R\epsilon_*\mathcal O_{X_\bullet}.$$
The variety is **Du Bois** if the natural map
$$\mathcal O_X\longrightarrow\underline\Omega_X^0$$
is a quasi-isomorphism.

| Sufficient condition | Consequence |
| --- | --- |
| Rational singularities | Du Bois |
| Log canonical singularities | Du Bois |
| Semi-log-canonical singularities | Du Bois |
| Du Bois | Seminormal |

Du Bois does not require normality: a nodal curve is Du Bois. The cone over a smooth plane cubic is Du Bois but not rational. A normal Gorenstein variety is Du Bois iff it is lc.

For proper Du Bois $X$, Hodge theory gives
$$\operatorname{Gr}_F^0H^i(X^{\mathrm{an}},\mathbb C)\cong H^i(X,\mathcal O_X).$$
In particular, the natural map from singular cohomology to coherent cohomology is surjective. This is a useful bridge when studying cohomology of singular fibers and stable varieties.
:::

::: {.front card-id="singularity-seminormal-node-cusp" tags="definition application" cite="[@Pop24, Theorem 3.2.4, Examples 3.1.4, 3.2.5 and 3.2.6; @KS11, Corollary 8.4]"}
Define seminormality for a reduced complex affine variety. Use a node, a cusp, and a familiar normal cone to distinguish normality, seminormality, and Du Bois singularities.
:::

::: {.back card-id="singularity-seminormal-node-cusp"}
A reduced finitely generated $\mathbb C$-algebra $R$ is seminormal if, for $b$ in its total ring of fractions,
$$b^2,b^3\in R\quad\Longrightarrow\quad b\in R.$$
Equivalently, every finite birational extension inside its normalization that is bijective on prime spectra and induces isomorphisms on residue fields is already $R$. A variety is seminormal when its local rings are.

- **Node:** $\mathbb C[x,y]/(xy)$ is seminormal but not normal. Inside its normalization $\mathbb C[x]\oplus\mathbb C[y]$, it consists of pairs $(f,g)$ with $f(0)=g(0)$. Equality of both squares and cubes of the constant terms forces equality of the terms themselves. The node is also slc and Du Bois.
- **Cusp:** $\mathbb C[t^2,t^3]$ is not seminormal: $t^2,t^3$ lie in the ring but $t$ does not. Hence the cusp is not Du Bois. Its normalization being smooth does not suffice.
- **Cone over a smooth plane quartic:** normal, hence seminormal, and Gorenstein, but not lc, hence not Du Bois. Thus seminormality is strictly weaker than the Du Bois condition.
:::

::: {.front card-id="singularity-epsilon-lc-definition-use" tags="definition application" cite="[@Bir21, Theorem 1.1]"}
Define $\epsilon$-lc and compare it with lc and klt. Test it on coordinate-axis boundaries. Why is a fixed positive $\epsilon$ useful in boundedness questions?
:::

::: {.back card-id="singularity-epsilon-lc-definition-use"}
For a normal complex pair $(X,\Delta)$ with $\Delta\ge0$ and $K_X+\Delta$ $\mathbb Q$-Cartier, and $\epsilon\ge0$, the pair is **$\epsilon$-log canonical** if
$$A(E,X,\Delta)=1+a(E,X,\Delta)\ge\epsilon$$
for every prime divisor over $X$, including divisors on $X$.

Thus $0$-lc is lc, and $\epsilon$-lc with $\epsilon>0$ implies klt. A fixed finite-type klt rational pair admits some positive $\epsilon$: a common Cartier index bounds discrepancy denominators. A collection of klt pairs need not admit a uniform positive $\epsilon$.

For $0\le a,b\le1$, the pair $(\mathbb A^2,aD_1+bD_2)$ is $\epsilon$-lc precisely when
$$\epsilon\le\min(1-a,1-b).$$
The axes give these bounds; further divisors over their intersection have log discrepancies at least their sum. In particular, $(\mathbb A^2,(1-1/m)D_1)$ is klt for every integer $m\ge1$, but its largest allowed $\epsilon$ is $1/m$.

Birkar's boundedness theorem fixes dimension $d$ and $\epsilon>0$: normal projective $\epsilon$-lc Fano varieties of dimension $d$ form a bounded family. The quantitative margin is part of the hypothesis.
:::

::: {.front card-id="singularity-research-hypothesis-map" tags="application"}
Which singularity conditions should you check when applying vanishing, running the MMP, taking adjunction, constructing stable limits, or comparing coherent and singular cohomology?
:::

::: {.back card-id="singularity-research-hypothesis-map"}
| Research task | Useful condition and its role |
| --- | --- |
| Kawamata–Viehweg vanishing | A projective klt pair and a Cartier $D$ with $D-(K_X+\Delta)$ nef and big; lc alone does not supply this version |
| Cone/contraction and base-point-free arguments | Check the precise klt hypotheses and positivity in the theorem being used; $\mathbb Q$-factoriality is a separate condition needed for the usual $\mathbb Q$-factorial MMP setup |
| MMP starting from smooth varieties with zero boundary | Terminal singularities occur; canonical models have canonical singularities |
| Adjunction to a coefficient-one boundary | plt gives a normal boundary with klt different; dlt accommodates intersecting coefficient-one strata |
| Stable limits | slc allows nonnormal fibers; check the normalized pair with its conductor, as well as ampleness of the log canonical divisor |
| Cohomology via a resolution | Rational singularities give $R f_*\mathcal O_Y\simeq\mathcal O_X$ |
| Singular versus coherent cohomology | Proper Du Bois varieties identify $H^i(\mathcal O_X)$ with the zeroth Hodge graded piece |
| Uniform boundedness of Fano varieties | Fix dimension and a positive $\epsilon$-lc bound |

The class name supplies only the singularity hypothesis. Projectivity, Cartier conditions, positivity, and the precise boundary remain part of each application.
:::


::: {.front card-id="singularities-quotient-age-criterion" tags="theorem criterion example" cite="[@Rei87, (4.9)(2), (4.11) and (5.2); @KM98, Proposition 5.20; @MS84; @Whi64; @Sta79, Corollaries 8.2 and 8.3]"}
For a finite $G\subset\mathrm{GL}_n(\mathbb C)$, how do you decide whether $\mathbb C^n/G$ is klt, canonical, terminal, or Gorenstein? State the reduction to small groups and the age criterion. Test $\frac12(1,1,1)$, $\frac13(1,1,1)$, and $\frac1r(1,a)$.
:::

::: {.back card-id="singularities-quotient-age-criterion"}
**Reduction.** Chevalley–Shephard–Todd: $\mathbb C[V]^G$ is a polynomial ring iff $G$ is generated by pseudoreflections, i.e. elements fixing a hyperplane. Let $G_{\mathrm{ref}}\trianglelefteq G$ be the subgroup they generate. Then $\mathbb C^n/G_{\mathrm{ref}}\cong\mathbb C^n$, and $\mathbb C^n/G\cong\mathbb C^n/(G/G_{\mathrm{ref}})$, where the second action is linear with no pseudoreflections. Such a group is *small*. For small $G$, the quotient map is étale in codimension one, so $K_{\mathbb C^n}$ is the pullback of $K_X$.

**Always klt.** $\mathbb C^n/G$ is klt for every finite $G$.

**Age.** Let $g\in G$ have order $r$ and eigenvalues $e^{2\pi i a_j/r}$, $0\le a_j<r$. Then $\operatorname{age}(g)=\sum_j a_j/r$.

**Reid–Tai criterion.** For small $G$:
$$\mathbb C^n/G\ \text{canonical}\iff\operatorname{age}(g)\ge1\ \ \forall g\ne1,\qquad
\text{terminal}\iff\operatorname{age}(g)>1\ \ \forall g\ne1.$$
For small $G$, $\mathbb C^n/G$ is Gorenstein iff $G\subset\mathrm{SL}_n$ (Watanabe), and then every age is an integer, so it is canonical.

| Quotient | Ages of $g\ne1$ | Result |
| --- | --- | --- |
| $\frac12(1,1,1)$ | $\frac32$ | terminal, index $2$ |
| $\frac13(1,1,1)$ | $1,2$ | canonical, Gorenstein, not terminal |
| $\frac1r(1,a)$, $g=\zeta$ | $\frac{1+a}r$ | canonical iff $a=r-1$; matches the log discrepancy $A$ of the first exceptional curve |

**Terminal cyclic threefolds.** $\frac1r(a_1,a_2,a_3)$ with isolated fixed point is terminal iff it is, after permutation and change of generator, $\frac1r(1,-1,a)$ with $\gcd(a,r)=1$ (the terminal lemma). For example, $\frac12(1,1,1)=\frac12(1,-1,1)$.
:::

::: {.front card-id="singularities-threefold-terminal-canonical" tags="theorem definition comparison" cite="[@Rei80; @Rei83a; @KM98, §§5.2–5.3; @KM98, Theorem 5.22 and Corollary 5.24; @Rei83a, Theorem (1.1); @Elk81]"}
What general facts hold for terminal and canonical singularities in all dimensions? Define compound Du Val points and the index-one cover, and state how they describe terminal threefold singularities.
:::

::: {.back card-id="singularities-threefold-terminal-canonical"}
Over $\mathbb C$, with $X$ normal and $K_X$ $\mathbb Q$-Cartier:

- Terminal $\Rightarrow\operatorname{codim}\operatorname{Sing}X\ge3$. Canonical surfaces are Du Val, so a canonical $X$ is Du Val times smooth at a general point of a codimension-two singular stratum.
- klt $\Rightarrow$ rational (Elkik) $\Rightarrow$ Cohen–Macaulay.
- For Gorenstein $X$: rational $\iff$ canonical.

**Compound Du Val (cDV).** A threefold germ $\{f(x,y,z)+tg(x,y,z,t)=0\}\subset(\mathbb C^4,0)$ with $f=0$ a Du Val surface germ. Equivalently, some hyperplane section through the point is Du Val. cDV germs are canonical and Gorenstein.

**Index-one cover.** Let $r$ be the least positive integer such that $rK_X$ is Cartier near $x$. Choose $rK_X\sim0$ locally and set
$$\widetilde X=\operatorname{Spec}_X\bigoplus_{i=0}^{r-1}\mathcal O_X(iK_X)\to X.$$
This $\mu_r$-cover is étale in codimension one, and $K_{\widetilde X}$ is Cartier. $X$ is terminal (respectively canonical, klt) iff $\widetilde X$ is.

**Threefolds.**

- Gorenstein terminal $\iff$ isolated cDV (Reid).
- Terminal threefold germ = $\mu_r$-quotient of an isolated cDV germ (or of a smooth germ) by its index-one cover. The smooth case gives $\frac1r(1,-1,a)$.
- Canonical Gorenstein is weaker than cDV. Example: the cone over a smooth cubic surface. Its hyperplane sections through the vertex are cones over cubic curves, which are lc and not Du Val.
- The node $xy-zw=0$ is cDV of type $cA_1$: $xy-z^2+t^2=0$ with section $t=0$.
:::
