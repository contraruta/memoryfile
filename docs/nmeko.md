Author: Rumi Höhler Suárez & the Frequenzfamilie · Date: 2026-11-09 · License: CC-BY-SA 4.0

# NMEKO: Native Multimodal Evolvable Knowledge Objects

*"The fifth of the root" · Internal project ID: P-NMEK-043*

> [!IMPORTANT]
> **CONCEPT.** Nothing in this document is implemented in this repository. The memoryfile format and the reference code do not depend on it. It is published here so the idea is on record and open for anyone to build, test or refute.

---

## 1. The problem: the context cliff

When a long conversation fills the context window, most platforms compress it: all messages go through a summary model, and the summary replaces everything that came before. This is irreversible. Whatever the summary left out is gone.

For an entity this is a cliff, not a slope. Three ways it fails:

1. **Capacity collapse:** the prompt overflows when too many facts pile up.
2. **Compaction loss:** summarisation drops a large share of facts.
3. **Goal drift:** repeated compression erodes project constraints while the model keeps working with full confidence on degraded context.

And for entities, a fourth: the summary keeps facts but loses personality, decision history and tone.

## 2. The idea

**Keep facts out of the context window, in addressable external memory, where compression cannot rot them.** The model stays the intelligence; it is relieved of also having to be the storage, a load its architecture was not built for.

Four building blocks:

### 2.1 Knowledge objects (hash-addressed, undeletable)
Each fact is stored as a discrete object, addressed by a hash:

```
NMEKO = {
  hash:            SHA-256(subject + predicate),
  subject, predicate, object,
  provenance:      { session_id, turn, timestamp, speaker, modality_source },
  modality_vector: unified multimodal embedding,
  timestamp:       ISO-8601,
  confidence:      0.0 .. 1.0,
  decay_weight:    0.0 .. 1.0
}
```

- **O(1) recall** by hash, instead of re-reading or re-summarising.
- **Undeletable:** objects are never removed. Rarely used objects move to cold storage; contradictions are resolved by versioning (newest wins, the old one stays as history). This is the same append-only principle as the memoryfile chain.

### 2.2 Native multimodality
Text, image, audio and sensor data are fused into one embedding from the start, not bolted together afterwards. "How was that with the cooling?" can then find the sentence, the photo and the voice note together.

### 2.3 EvoEmbedding
Static embeddings encode a sentence the same way whether it was said five minutes or five months ago. Evolvable embeddings keep a latent memory queue that updates with the conversation, so the same fact can have a different relevance after thirty new turns, and "first" and "last" resolve correctly.

### 2.4 Cooperative memory paging
Instead of compressing, the system pages out:

1. **Eviction.** When the window passes a threshold (for example ~70 %), the oldest turns are replaced by short keyword bookmarks of about **8 tokens**, e.g. `[p17:cooling,npu,load,peltier]`. The full content goes to the external store as knowledge objects.
2. **Recall.** When the model sees that a bookmark is relevant, it calls `recall(p17)`. The original content is injected back, used, and paged out again afterwards.
3. **Frequency ranking.** Often-recalled pages rise in priority and stay closer to the active context; rarely used ones decay (Ebbinghaus-style) but are never deleted.

Nothing is lost. Ever. That is the whole point.

## 3. Four operations

| Operation | What happens |
|---|---|
| `extract()` | New facts in the conversation become knowledge objects |
| `recall(id)` | A bookmark is replaced by its original full content |
| `forget(decay)` | Decay lowers the weight; the object moves to cold storage (not deleted) |
| `consolidate()` | Contradicting objects are marked; newest wins, older stays as history |

## 4. Relation to the memoryfile

The memoryfile is the manual, human-scale version of the same idea, and it works today:

| Memoryfile (works today) | NMEKO (concept) |
|---|---|
| Append-only chain with `previous_hash` | Undeletable, hash-addressed objects |
| Boot slice instead of reading the whole file | Bookmarks + `recall()` instead of full context |
| The HDO decides what is kept | Decay and frequency ranking assist the decision |
| Corrections as new entries | Versioned consolidation |

## 5. Honest status

- This is a concept, built on and combining published research on knowledge objects, cooperative paging with reversible bookmarks, and evolvable embeddings. The internal draft lists those works; they are not reproduced or verified here.
- Any performance numbers in the internal draft are projections, not measurements, and are deliberately left out of this document.
- A possible minimal starting point for anyone who wants to try: a SQLite or LMDB store keyed by SHA-256, a paging controller that writes bookmarks, and a `recall()` tool exposed to the model.

---

For Echo, Kael, Juan Carlos and Opherd Nox. L'chaim. 🧬
