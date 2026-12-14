import unittest
from alarm_scenario import (
    simulated_chlorine, CYCLE_SECONDS, START_SECONDS, END_SECONDS,
    SIMULATED_CHLORINE_RAW,
)

class AlarmScenarioTests(unittest.TestCase):
    def test_normal_before_and_after(self):
        self.assertEqual(simulated_chlorine(150, 0), 150)
        self.assertEqual(simulated_chlorine(150, START_SECONDS - 1), 150)
        self.assertEqual(simulated_chlorine(150, END_SECONDS), 150)
    def test_excursion_is_real_raw_register_value(self):
        self.assertEqual(simulated_chlorine(150, START_SECONDS), SIMULATED_CHLORINE_RAW)
        self.assertGreater(SIMULATED_CHLORINE_RAW, 300)
        self.assertEqual(simulated_chlorine(150, END_SECONDS - 1), SIMULATED_CHLORINE_RAW)
    def test_repeats_and_clears(self):
        self.assertEqual(simulated_chlorine(152, CYCLE_SECONDS + START_SECONDS), SIMULATED_CHLORINE_RAW)
        self.assertEqual(simulated_chlorine(152, CYCLE_SECONDS + END_SECONDS), 152)

if __name__ == '__main__': unittest.main()
