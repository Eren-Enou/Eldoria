import unittest
from qualification_review import losing_investigations


class QualificationClassification(unittest.TestCase):
    def test_boosted_winner_is_not_a_losing_trip(self):
        travel={'Travel':{'to':1}}
        c={'selected':travel,'candidates':[{'action':travel,'terms':{'investigation':120},'score':140},{'action':'Wait','terms':{'rest':0},'score':0}]}
        self.assertEqual(losing_investigations(c),[])

    def test_losing_credit_and_zero_credit_are_distinct(self):
        c={'selected':'Eat','candidates':[{'action':{'Travel':{'to':1}},'terms':{'investigation':72},'score':8},{'action':'Eat','terms':{'hunger':100},'score':100}]}
        self.assertEqual(len(losing_investigations(c)),1)
        c['candidates'][0]['terms']['investigation']=0
        self.assertEqual(losing_investigations(c),[])


if __name__=='__main__':unittest.main()
