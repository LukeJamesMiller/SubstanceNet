import unittest

from substancenet_census_policy import decide


class SchedulingCheck(unittest.TestCase):
    def test_capacity_wait_retains_work_and_order_is_deterministic(self):
        gib = 1024**3
        jobs = [{"work_id": "retry", "checked_retry": True,
                 "memory_estimate_bytes": 2 * gib},
                {"work_id": "b"}, {"work_id": "a"}]
        context = {"ready": jobs, "capacity": {"unreserved_bytes": gib},
                   "settings": {"workers": 2, "max_workers": 8,
                                "worker_stall_seconds": 120}}
        decision = decide(context)
        self.assertEqual(decision["preferred_order"], ["a", "b", "retry"])
        self.assertEqual(decision, decide(dict(context, ready=jobs[::-1])))
        self.assertEqual(decision["initial_memory_bytes"]["retry"], 2 * gib)
        self.assertEqual(decision["max_parallel_tasks"], 2)
        self.assertEqual(decision["diagnostic_seconds"], 120)
        context["capacity"]["unreserved_bytes"] = 3 * gib
        self.assertEqual(decide(context)["preferred_order"], ["retry", "a", "b"])


if __name__ == "__main__":
    unittest.main()
