import pandas as pd, numpy as np
d=pd.read_csv(__file__.rsplit('/',1)[0]+'/runs.csv')
print(d.shape); print(d.bench.value_counts())
for b,g in d.groupby('bench'):
    print('=====',b,len(g))
    for c in d.columns:
        s=g[c]
        if not pd.api.types.is_numeric_dtype(s):
            print(f"{c:22s} obj na={s.isna().sum()} uniq={s.nunique()} {list(s.dropna().unique()[:4]) if s.nunique()<8 else ''}")
        else:
            print(f"{c:22s} na={s.isna().sum():3d} min={s.min()} med={s.median()} max={s.max()} uniq={s.nunique()} zeros={(s==0).sum()}")
print(d.run.duplicated().sum(), 'dup runs')
