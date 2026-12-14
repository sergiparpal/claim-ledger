"""Compare the matching diagnostic against all partial assignments on small graphs."""

import itertools
import unittest

from tests.test_measure_recall import Marked, asked, at
from recall_matching import diagnostic, maximum


def brute_force(edges, right):
    for size in reversed(range(min(len(edges), right) + 1)):
        for chosen in itertools.combinations(edges, size):
            for assignment in itertools.permutations(range(right), size):
                if all(j in ns for j, ns in zip(assignment, chosen)):
                    return size


class MatchingTest(unittest.TestCase):
    def test_all_graphs_through_three_by_three_under_permutation(self):
        for a, b in itertools.product(range(4), repeat=2):
            for bits in range(1 << (a * b)):
                edges = [{j for j in range(b) if bits & 1 << (i * b + j)} for i in range(a)]
                expected = brute_force(edges, b)
                for order in itertools.permutations(edges):
                    for perm in itertools.permutations(range(b)):
                        self.assertEqual(maximum([[perm[j] for j in ns] for ns in order]),
                                         expected)
        self.assertEqual(maximum([[0, 1], [0]]), 2)

    def test_multiplicity_crossed_spans_and_surplus_of_every_type(self):
        command = at(1, "command_run")
        crossed = Marked(frozenset({1, 2}), "command_run")
        other = at(2, "command_run")
        intent = at(2, "intent")
        for labels, predictions, hits, matched in (
                ([command] * 2, [command], 1, 1),
                ([command], [command] * 5, 1, 1),
                ([crossed, command, intent], [command, other, intent, intent], 2, 3),
                ([command], [other], 0, 0), ([], [], 0, 0)):
            for gold in (labels, labels[::-1]):
                for answer in (predictions, predictions[::-1]):
                    row = asked(1, "a", [(min(x.sentences), x.type) for x in answer], wall=13)
                    d = diagnostic({"a": gold}, {"a": (row, answer)}, {"a": ["x", "x"]})
                    self.assertEqual((d["M"], d["Mt"], d["matched"]), (hits, 0, matched))
                    self.assertEqual(d["legacy_repeated_text"], len(answer))
                    self.assertEqual(d["multi_sentence_references"], int(crossed in labels))
