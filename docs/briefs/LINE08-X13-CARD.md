# Decision request: reactors in 0.8 (ADR 0082, X13)

**What it is.** 0.8 gets reactor units: one that finds chemical and phase equilibrium (Gibbs), one restricted to named reactions, a stirred tank and a plug flow with rate laws. The solver core exists and passes its tests (1930 registered states and
13 459 unseen ones, no failure). To connect it, some shared interfaces need additions. ADR 0082 lists them. They only add: results of existing units do not change, only version stamps do, each re-taken in its own commit.

**Known limit.** At some phase boundaries, in a band of about one part in a billion in pressure, the core stops with a named error instead of an answer. It never returns a wrong state there. A repair is planned in the next work order.

**Question 1: accept ADR 0082?**
- **A (recommended). Accept ADR 0082.** The remaining reactor work may merge into `main` when its tests and its review pass.
- **B. Accept, with changes the user writes on the card.** The work continues on its branch; the text is changed first and comes back.
- **C. Do not accept.** No reactor work merges into `main`; 0.8 ships without reactors, or waits.

**Question 2 (X13-Q1): is `std.equilibrium_reactor` in 0.8?** The roadmap names only the Gibbs reactor. This second unit lets a user say which reactions reach equilibrium, for instance shift but not methanation.
- **A (default). In.** It uses the same core. Cost: one more unit to test and document.
- **B. Out.** Users can only ask for full equilibrium of all listed species. It can be added later without rework.

**Question 3 (X13-Q2): heat capacities above 1000 K?** The shipped formula holds from 200 to 1000 K. Industrial reforming runs at 1100 to 1200 K.
- **A (default). Not in 0.8.** Such a case is refused with a clear message; reforming examples stay below 1000 K.
- **B. Add the two-range NASA form in 0.8.** Reforming runs at real temperatures. Cost: a small to medium extra work order (a new formula and a reader), which delays 0.8 by it.

**Question 4 (X13-Q3): fractional reaction orders, such as 0.5?** They are common in fitted rate laws, but their slope is infinite where the species is absent, which stops the solver.
- **A (default). Refuse orders between 0 and 1, and negative ones, with a clear message.** Orders 0, 1 and anything above 1 work. Later, free-form rate expressions can cover such laws, with the condition that the species is present.
- **B. Admit them in 0.8.** Cost: a new rule for absent species must be designed and checked first; the kinetic units come later.

**Default if only question 1 is answered:** A on questions 2, 3 and 4.

**Action on signature of 1A:** "Set ADR 0082 to Accepted, append its amendments to ADRs 0061, 0062, 0064 and 0065, add its register entries, and let the X13 work orders merge into `main` after their gates and review."
