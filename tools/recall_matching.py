"""Capacity-one diagnostics. None of these counts decide a threshold."""

from collections import Counter, deque

from ledger import schema


def maximum(edges):
    """Cardinality via shortest augmenting paths, without a recursion limit.

    A left vertex is a reference occurrence and a right vertex a prediction.
    Trace back through matched edges until the new free root is reached.
    """
    left, right = {}, {}
    for root in range(len(edges)):
        queue = deque([root])
        parent = {}
        while queue:
            i = queue.popleft()
            for j in edges[i]:
                if j in parent:
                    continue
                parent[j] = i
                if j in right:
                    queue.append(right[j])
                    continue
                while True:
                    i = parent[j]
                    previous = left.get(i)
                    left[i], right[j] = j, i
                    if i == root:
                        break
                    j = previous
                queue.clear()
                break
    return len(left)


def diagnostic(reference, rows, cuts):
    hits = timely = matched = bound = timely_bound = 0
    ambiguous = repeated = 0
    for key, labels in reference.items():
        ambiguous += sum(len(x.sentences) > 1 for x in labels)
        if key not in rows:
            continue
        row, answer = rows[key]
        if row["outcome"] != "usable":
            continue
        on_time = row["wall"] <= row["route"]["timeout_s"]
        if "version" not in row:
            counts = Counter(cuts[key])
            repeated += sum(counts[cuts[key][n - 1]] > 1 for n, _ in row["answer"])
        for kind in schema.CLAIM_TYPES:
            gold = [x.sentences for x in labels if x.type == kind]
            predicted = [x.sentences for x in answer if x.type == kind]
            size = maximum([[j for j, at in enumerate(predicted) if ns & at] for ns in gold])
            matched += size
            if kind in schema.CHECKABLE_TYPES:
                hits += size
                timely += size * on_time
                capacity = min(len(gold), len(predicted))
                bound += capacity
                timely_bound += capacity * on_time
    return dict(M=hits, Mt=timely, B=bound, Bt=timely_bound, matched=matched,
                multi_sentence_references=ambiguous, legacy_repeated_text=repeated)
