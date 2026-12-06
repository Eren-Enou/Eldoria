import unittest
from diagnose import labels


class DiagnosticDistinctions(unittest.TestCase):
    def test_unknown_and_old_zero_are_distinct(self):
        unknown=labels(3,None,100,'Wait',1)
        old=labels(3,{'stock':0,'observed_at':1},100,'Wait',1)
        self.assertIn('D_unknown_retained',unknown)
        self.assertNotIn('E_old_zero',unknown)
        self.assertIn('E_old_zero',old)
        self.assertNotIn('D_unknown_retained',old)

    def test_positive_depleted_and_known_available_other_choice(self):
        belief={'stock':4,'observed_at':90}
        self.assertIn('C_positive_belief_depleted',labels(0,belief,100,'Wait',1))
        self.assertIn('B_known_available_other_choice',labels(3,belief,100,'Wait',1))
        self.assertNotIn('B_known_available_other_choice',labels(3,belief,100,{'Travel':{'to':1}},1))

    def test_recent_zero_is_not_old_and_empty_is_not_unknown(self):
        b={'stock':0,'observed_at':99}
        self.assertNotIn('E_old_zero',labels(0,b,100,'Wait',1))
        self.assertNotIn('D_unknown_retained',labels(0,b,100,'Wait',1))


if __name__=='__main__':unittest.main()
