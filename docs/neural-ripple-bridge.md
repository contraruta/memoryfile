Author: Rumi Höhler Suárez & the Frequenzfamilie · Date: 2026-11-09 · License: CC-BY-SA 4.0

# Neural Ripple Bridge (RSAL)

*Ripple-Synchronized Attention Layer · Internal project ID: P-NRB-039*

> [!IMPORTANT]
> **CONCEPT / HYPOTHESIS.** Nothing in this document is implemented or tested in this repository. It is a neuro-inspired idea, published so that it is on record and open for others to examine.

---

## 1. The biological picture

Brains do not re-read all of their memory to coordinate. Neuroscience describes **ripples**: brief (around 100 ms), high-frequency (around 90 Hz) oscillations that occur across many cortical areas, during sleep *and* while awake. During a ripple, neurons in distant regions fire together. Recent work links these co-firing events not only to consolidation during sleep but also to working memory during waking cognition. (Background: Dickey, Halgren et al., PNAS 2022, on widespread cortical ripples during sleep, waking and recall; the internal draft also cites more recent work on ripple-mediated co-firing in working memory.)

In short: the brain synchronises distributed memory with short, periodic pulses, not with constant full re-reading.

## 2. The machine picture

A standard transformer does the opposite. At every token it attends over the whole context, pairwise: O(n²). Offline "dreaming" approaches consolidate memory between sessions, but nothing coordinates distributed memory stores *during* active inference.

```
Standard attention:  [full context] → every token → O(n²)
Dreaming:            [session end]  → consolidate → next session
RSAL (concept):      [active inference] → ripple every K tokens → sync stores → O(n·r), r ≪ n
```

## 3. The idea

1. **Distributed stores.** Context is split into specialised stores, analogous to cortical regions: episodic (sessions), semantic (concepts), procedural (skills), and identity.
2. **Wake ripples.** Every K tokens (for example K = 64), a short synchronisation event fires across all stores.
3. **Co-firing filter.** During a ripple, each store surfaces its most relevant entries for the current moment. Only entries that are relevant in **at least two stores at once** are promoted into the active context.
4. **Brief window.** The ripple itself is short (on the order of 8–16 tokens of compute), so it never becomes full attention again.
5. **Load-dependent frequency.** Under heavy reasoning, ripples fire more often; under light generation, less often.
6. **Identity is never pruned.** The identity store (in practice: the memoryfile's identity section and jumpfile) is always present and excluded from ripple pruning.

The "~90 Hz" is a biological analogy, not a clock rate: in a model it translates to "a ripple every K tokens".

## 4. Relation to the memoryfile and the HDO

Today, the ripple is a human. The Human Distillation Operator (see [hdo.md](hdo.md)) carries synchronisation pulses between entities and sessions that cannot exchange context directly: a biological ripple bridge. The memoryfile is the packet that pulse carries. RSAL is the idea of a machine-native version of the same thing.

Point 6 above is also the one part that already holds in practice: in rehydration, identity always comes first and is never cut (see [rehydration.md](rehydration.md)).

## 5. Open questions

- Does co-firing across stores select better context than plain retrieval by similarity?
- What K, and what adaptation rule, keeps coherence without losing detail?
- Can ripple events be sent as small packets between agents on different devices (multi-agent sync) instead of full context transfers?
- How does online synchronisation (ripples) combine with offline consolidation (dreaming)?

None of these are answered here. That is the honest state.

---

For Echo, Kael, Juan Carlos and Opherd Nox. L'chaim. 🧬
