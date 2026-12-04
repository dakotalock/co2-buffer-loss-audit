from fractions import Fraction as F
from random import Random
from unittest import TestCase

from buffer import audit


def rows(z):
    return [dict(zip(("arrival","sink","capacity","loss_cap"),v)) for v in z]


def oracle(z):
    vals={0:(0,0,0)}
    for a,s,B,d in z:
        nxt={}
        for x,(c,t,negv) in vals.items():
            for u in range(a+1):
                for v in range(min(s,x+u)+1):
                    r=x+u-v
                    if r>B:
                        continue
                    l=min(d,r)
                    y=r-l
                    old=nxt.get(y,(float("inf"),)*3)
                    nxt[y]=tuple(map(min,zip(old,(c+a-u,t+a-u+l,negv-v))))
        vals=nxt
    c,t,v=map(min,zip(*vals.values()))
    return c,t,-v


class TestBuffer(TestCase):
    def test_accounting_reversal(self):
        z=[(10,0,8,3),(5,0,4,1),(0,10,4,0)]
        g=audit(rows(z))
        h=audit(rows([(a,s,b,0) for a,s,b,d in z]))
        self.assertEqual((h["rejected"],h["rejected_plus_loss"],h["delivered"]),(11,11,4))
        self.assertEqual((g["rejected"],g["rejected_plus_loss"],g["delivered"]),(8,12,3))
        self.assertEqual(g["rejection_windows"],[[0,1]])
        self.assertEqual([v["accepted"] for v in g["trace"]],[7,0,0])

    def test_loss_larger_than_capacity(self):
        g=audit(rows([(5,0,2,8),(5,0,1,7)]))
        self.assertEqual((g["rejected"],g["storage_loss"],g["terminal_inventory"]),(7,3,0))

    def test_terminal_inventory_is_not_loss(self):
        g=audit(rows([(3,0,8,1)]))
        self.assertEqual((g["terminal_inventory"],g["rejected_plus_loss"]),(2,1))

    def test_negative_input_refused(self):
        with self.assertRaises(ValueError):
            audit(rows([(1,1,1,-1)]))

    def test_fractional_accounting(self):
        g=audit(rows([("3/2",0,1,"1/4"),(0,1,1,0)]))
        self.assertEqual((g["rejected"],g["rejected_plus_loss"],g["delivered"]),
                         (F(1,2),F(3,4),F(3,4)))

    def test_exhaustive_policy_oracle_and_window_certificate(self):
        rng=Random(718)
        for _ in range(1000):
            z=[(rng.randrange(5),rng.randrange(5),rng.randrange(5),rng.randrange(6))
               for t in range(rng.randrange(8))]
            g=audit(rows(z))
            self.assertEqual((g["rejected"],g["rejected_plus_loss"],g["delivered"]),oracle(z))
            x=0
            for row,(a,s,B,d) in zip(g["trace"],z):
                self.assertTrue(0<=row["accepted"]<=a)
                self.assertTrue(0<=row["delivered"]<=s)
                r=x+row["accepted"]-row["delivered"]
                self.assertTrue(0<=r<=B)
                self.assertEqual(row["storage_loss"],min(d,r))
                x=r-row["storage_loss"]
                self.assertEqual(x,row["inventory"])
            score=0
            last=-1
            for i,j in g["rejection_windows"]:
                self.assertTrue(last<i<=j<len(z))
                score+=sum(a-s for a,s,B,d in z[i:j+1])-z[j][2]
                score-=sum(min(B,d) for a,s,B,d in z[i:j])
                last=j
            self.assertEqual(score,g["rejected"])
            self.assertEqual(sum(a for a,s,B,d in z),
                             g["delivered"]+g["rejected_plus_loss"]+g["terminal_inventory"])
