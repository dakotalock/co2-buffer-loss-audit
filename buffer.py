"""Exact finite-horizon CO₂ buffer audit with variable capacity and losses."""
import argparse
from collections import deque
from fractions import Fraction as F
import json


def audit(slots):
    c=o=x=loss=delivered=F(0)
    open_start=0
    closed=None
    open_chain=None
    admitted=[]
    actions=[]
    cohorts=deque()

    def remove(amount, newest=False):
        while amount:
            j,q=cohorts[-1] if newest else cohorts[0]
            take=min(q,amount)
            if newest:
                admitted[j]-=take
            amount-=take
            if take==q:
                (cohorts.pop if newest else cohorts.popleft)()
            elif newest:
                cohorts[-1]=(j,q-take)
            else:
                cohorts[0]=(j,q-take)

    for t, row in enumerate(slots):
        a,s,B,d=map(F,(row[k] for k in ("arrival","sink","capacity","loss_cap")))
        if min(a,s,B,d)<0:
            raise ValueError("slot fields must be nonnegative")
        k=min(d,B)
        delta=a-s
        pc, po=c,o
        prior_closed=closed
        close_val=po+delta-B
        if close_val>pc:
            c=close_val
            closed=(open_start,t,open_chain)
        if po+delta-k>pc:
            o=po+delta-k
        else:
            o=pc
            open_start=t+1
            open_chain=prior_closed
        v=min(s,x+a)
        w=x+a-v
        r=min(w,B)
        l=min(d,r)
        x=r-l
        loss+=l
        delivered+=v
        admitted.append(a)
        if a:
            cohorts.append((t,a))
        remove(v)
        remove(w-r,newest=True)
        remove(l)
        actions.append((a,v,l))
    trace=[]
    stock=F(0)
    for t,(a,v,l) in enumerate(actions):
        stock+=admitted[t]-v-l
        trace.append(dict(slot=t,accepted=admitted[t],rejected=a-admitted[t],
                          delivered=v,storage_loss=l,inventory=stock))
    windows=[]
    while closed is not None:
        start,end,closed=closed
        windows.append([start,end])
    return dict(rejected=c,storage_loss=loss,rejected_plus_loss=c+loss,
                delivered=delivered,terminal_inventory=x,
                rejection_windows=windows[::-1],trace=trace)


def main():
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument("path",help="JSON list of slot records")
    args=p.parse_args()
    try:
        with open(args.path,encoding="utf-8") as f:
            data=json.load(f,parse_float=F)
        print(json.dumps(audit(data),default=str,indent=2))
    except (ValueError,TypeError,KeyError,OSError,ZeroDivisionError) as exc:
        p.error(str(exc))


if __name__=="__main__":
    main()
