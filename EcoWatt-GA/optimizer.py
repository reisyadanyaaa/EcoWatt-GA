"""GA for 24-hour appliance scheduling, no hardware control."""
import random
import time
import numpy as np


def build_profile(base, devices, starts):
    load = np.asarray(base, dtype=float).copy()
    for d, start in zip(devices, starts):
        for h in range(int(start), int(start)+int(d['duration'])):
            if h < 24:
                load[h] += float(d['power'])
    return load


def metrics(base, devices, starts, capacity=2200, comfort_weight=0.1):
    load=build_profile(base,devices,starts)
    peak=float(load.max())
    overflow=float(np.maximum(0,load-capacity).sum())
    shift=sum(abs(int(s)-int(d['preferred'])) for s,d in zip(starts,devices))
    # Peak and overload are in W, shift in hours. Comfortable schedule is a soft constraint.
    fitness=peak + 4.0*overflow + float(comfort_weight)*100.0*shift
    return {'fitness':round(fitness,2),'peak_w':round(peak,2),
            'overload_wh_equivalent':round(overflow,2),'total_kwh':round(float(load.sum())/1000,3),
            'shift_hours':int(shift), 'profile':load}


def run_ga(base,devices,pop_size=50,generations=80,mutation=0.15,crossover=0.85,capacity=2200,seed=42,comfort_weight=0.1):
    if not devices: raise ValueError('Pilih sedikitnya satu peralatan.')
    if pop_size < 4 or generations < 1: raise ValueError('Populasi min. 4 dan generasi min. 1.')
    rng=random.Random(int(seed))
    bounds=[list(range(int(d['earliest']),int(d['latest'])+1)) for d in devices]
    if any(not vals for vals in bounds): raise ValueError('Jendela waktu perangkat tidak valid.')
    def score(ch): return metrics(base,devices,ch,capacity,comfort_weight)['fitness']
    def select(pool,values):
        sample=rng.sample(range(len(pool)), min(3,len(pool)))
        return pool[min(sample,key=lambda k:values[k])][:]
    pop=[[rng.choice(b) for b in bounds] for _ in range(pop_size)]
    # Ensure baseline candidate (clipped to allowed range).
    preferred=[min(max(int(d['preferred']),min(b)),max(b)) for d,b in zip(devices,bounds)]
    pop[0]=preferred[:]
    best=None; best_score=float('inf'); history=[]
    start_time=time.perf_counter()
    for generation in range(generations+1):
        values=[score(c) for c in pop]
        ranked=sorted(range(len(pop)),key=lambda i:values[i])
        if values[ranked[0]]<best_score:
            best_score=values[ranked[0]]; best=pop[ranked[0]][:]
        history.append({'generasi':generation,'fitness_terbaik':best_score})
        if generation==generations: break
        next_pop=[pop[i][:] for i in ranked[:2]]
        while len(next_pop)<pop_size:
            p1,p2=select(pop,values),select(pop,values)
            if rng.random()<crossover:
                c1,c2=[],[]
                for a,b in zip(p1,p2):
                    if rng.random()<0.5: c1.append(a); c2.append(b)
                    else: c1.append(b); c2.append(a)
            else: c1,c2=p1[:],p2[:]
            for ch in (c1,c2):
                for j in range(len(ch)):
                    if rng.random()<mutation: ch[j]=rng.choice(bounds[j])
                if len(next_pop)<pop_size: next_pop.append(ch)
        pop=next_pop
    return best,metrics(base,devices,best,capacity,comfort_weight),history,time.perf_counter()-start_time


def brute_force(base,devices,capacity=2200,max_cases=300000,comfort_weight=0.1):
    import itertools, math
    spaces=[range(int(d['earliest']),int(d['latest'])+1) for d in devices]
    combinations=math.prod(len(s) for s in spaces)
    if combinations>max_cases: return None,combinations
    best=None; val=float('inf')
    for ch in itertools.product(*spaces):
        v=metrics(base,devices,ch,capacity,comfort_weight)['fitness']
        if v<val: val=v; best=list(ch)
    return (best,val),combinations
