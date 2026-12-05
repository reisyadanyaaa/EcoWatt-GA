from optimizer import run_ga,metrics
import numpy as np
base=np.full(24,150.)
devices=[{'name':'A','power':500,'duration':2,'preferred':8,'earliest':6,'latest':18}, {'name':'B','power':350,'duration':2,'preferred':8,'earliest':6,'latest':18}, {'name':'C','power':300,'duration':1,'preferred':8,'earliest':6,'latest':18}]
a=metrics(base,devices,[8,8,8],capacity=1000)
best,result,history,t=run_ga(base,devices,pop_size=20,generations=30,capacity=1000,seed=42)
assert result['fitness']<=a['fitness']
assert len(history)==31
print('Test OK; baseline:',a['fitness'],'GA:',result['fitness'],'peak:',result['peak_w'])
