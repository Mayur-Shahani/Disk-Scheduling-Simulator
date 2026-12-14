"""Correctness tests for all six disk scheduling algorithms."""

import unittest

from algorithms import ALGORITHMS


class SchedulingAlgorithmTests(unittest.TestCase):
    def test_reference_queue_right_direction(self) -> None:
        requests = [98, 183, 37, 122, 14, 124, 65, 67]
        expected = {
            "FCFS": (640, (98, 183, 37, 122, 14, 124, 65, 67)),
            "SSTF": (236, (65, 67, 37, 14, 98, 122, 124, 183)),
            "SCAN": (331, (65, 67, 98, 122, 124, 183, 37, 14)),
            "C-SCAN": (382, (65, 67, 98, 122, 124, 183, 14, 37)),
            "LOOK": (299, (65, 67, 98, 122, 124, 183, 37, 14)),
            "C-LOOK": (322, (65, 67, 98, 122, 124, 183, 14, 37)),
        }
        for name, algorithm in ALGORITHMS.items():
            with self.subTest(algorithm=name):
                result = algorithm(requests, 53, 200, "right")
                self.assertEqual(result.total_head_movement, expected[name][0])
                self.assertEqual(result.seek_sequence, expected[name][1])
                self.assertEqual(
                    sum(result.individual_movements),
                    result.total_head_movement,
                )

    def test_left_direction_and_nonzero_start(self) -> None:
        expected = {
            "FCFS": (640, (98, 183, 37, 122, 14, 124, 65, 67)),
            "SSTF": (236, (65, 67, 37, 14, 98, 122, 124, 183)),
            "SCAN": (236, (37, 14, 65, 67, 98, 122, 124, 183)),
            "C-SCAN": (386, (37, 14, 183, 124, 122, 98, 67, 65)),
            "LOOK": (208, (37, 14, 65, 67, 98, 122, 124, 183)),
            "C-LOOK": (326, (37, 14, 183, 124, 122, 98, 67, 65)),
        }
        for name, algorithm in ALGORITHMS.items():
            with self.subTest(algorithm=name):
                result = algorithm(
                    [98, 183, 37, 122, 14, 124, 65, 67], 53, 200, "left"
                )
                self.assertEqual(result.total_head_movement, expected[name][0])
                self.assertEqual(result.seek_sequence, expected[name][1])

    def test_empty_queue_has_no_physical_travel(self) -> None:
        for name, algorithm in ALGORITHMS.items():
            with self.subTest(algorithm=name):
                result = algorithm([], 50, 100, "left")
                self.assertEqual(result.seek_sequence, ())
                self.assertEqual(result.movements, ())
                self.assertEqual(result.physical_path, (50,))
                self.assertEqual(result.total_head_movement, 0)
                self.assertEqual(result.average_movement_per_request, 0.0)

    def test_duplicate_requests_are_each_serviced(self) -> None:
        for name, algorithm in ALGORITHMS.items():
            with self.subTest(algorithm=name):
                result = algorithm([20, 20, 5, 20], 20, 30, "right")
                self.assertEqual(len(result.seek_sequence), 4)
                self.assertEqual(result.seek_sequence.count(20), 3)
                self.assertEqual(result.request_count, 4)
                self.assertEqual(
                    result.total_head_movement,
                    sum(step.distance for step in result.movements),
                )

    def test_boundary_and_single_cylinder_cases(self) -> None:
        expected_right = {
            "FCFS": 9,
            "SSTF": 9,
            "SCAN": 9,
            "C-SCAN": 9,
            "LOOK": 9,
            "C-LOOK": 9,
        }
        for name, algorithm in ALGORITHMS.items():
            with self.subTest(algorithm=name):
                result = algorithm([0, 9], 0, 10, "right")
                self.assertEqual(result.total_head_movement, expected_right[name])
                self.assertEqual(set(result.seek_sequence), {0, 9})
                one_cylinder = algorithm([0, 0], 0, 1, "left")
                self.assertEqual(one_cylinder.total_head_movement, 0)
                self.assertEqual(one_cylinder.seek_sequence, (0, 0))

    def test_identical_cylinders_and_input_order_ties(self) -> None:
        for name, algorithm in ALGORITHMS.items():
            with self.subTest(algorithm=name):
                result = algorithm([30, 30, 30], 30, 31)
                self.assertEqual(result.seek_sequence, (30, 30, 30))
                self.assertEqual(result.total_head_movement, 0)
        sstf = ALGORITHMS["SSTF"]([40, 60], 50, 100)
        self.assertEqual(sstf.seek_sequence, (40, 60))

    def test_physical_travel_is_separate_from_request_service_order(self) -> None:
        scan = ALGORITHMS["SCAN"]([80], 50, 100, "right")
        self.assertEqual(scan.seek_sequence, (80,))
        self.assertEqual(scan.physical_path, (50, 80, 99))
        self.assertEqual(
            [step.kind for step in scan.movements], ["service", "boundary"]
        )
        self.assertEqual(scan.total_head_movement, 49)

        cscan = ALGORITHMS["C-SCAN"]([80, 20], 50, 100, "right")
        self.assertEqual(cscan.seek_sequence, (80, 20))
        self.assertEqual(cscan.physical_path, (50, 80, 99, 0, 20))
        self.assertEqual(cscan.total_head_movement, 168)

        clook = ALGORITHMS["C-LOOK"]([80, 20], 50, 100, "right")
        self.assertEqual(clook.seek_sequence, (80, 20))
        self.assertEqual(clook.physical_path, (50, 80, 20, 20))
        self.assertEqual(clook.movements[1].kind, "circular")
        self.assertEqual(clook.total_head_movement, 90)

    def test_circular_schedulers_with_no_requests_in_initial_direction(self) -> None:
        cscan = ALGORITHMS["C-SCAN"]([2, 3], 8, 10, "right")
        self.assertEqual(cscan.seek_sequence, (2, 3))
        self.assertEqual(cscan.physical_path, (8, 9, 0, 2, 3))
        self.assertEqual(cscan.total_head_movement, 13)

        clook = ALGORITHMS["C-LOOK"]([80, 90], 20, 100, "left")
        self.assertEqual(clook.seek_sequence, (90, 80))
        self.assertEqual(clook.total_head_movement, 80)
        self.assertEqual(clook.movements[0].kind, "circular")

    def test_invalid_inputs_are_rejected(self) -> None:
        invalid_cases = [
            ([-1], 0, 10, "right"),
            ([10], 0, 10, "right"),
            ([1], -1, 10, "right"),
            ([1], 0, 0, "right"),
            ([1.5], 0, 10, "right"),
            ([True], 0, 10, "right"),
            ([1], 0, 10, "up"),
            ("1,2", 0, 10, "right"),
        ]
        for name, algorithm in ALGORITHMS.items():
            for arguments in invalid_cases:
                with self.subTest(algorithm=name, arguments=arguments):
                    with self.assertRaises(ValueError):
                        algorithm(*arguments)


if __name__ == "__main__":
    unittest.main()
