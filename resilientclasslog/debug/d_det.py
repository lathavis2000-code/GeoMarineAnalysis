import sys,hashlib; sys.path.insert(0,'../src')
import pandas as pd
from rcl import generate as G
L,tc,tp=G.generate(seed=11)
h=lambda df:hashlib.md5(pd.util.hash_pandas_object(df,index=True).values.tobytes()).hexdigest()
print(h(L),h(tc),h(tp))
ref=pd.read_csv('../data/seed_11/ai_class_log.csv')
import numpy as np
print('disk equals regenerated (csv roundtrip):', ref.shape==L.shape and np.allclose(ref.time_saved_min.fillna(-1),L.time_saved_min.fillna(-1)) and (ref.task_type==L.task_type).all() and (ref.ai_user==L.ai_user).all())
