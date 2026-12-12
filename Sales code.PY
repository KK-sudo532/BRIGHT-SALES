import pandas as pd, numpy as np
d=pd.read_csv('/mnt/user-data/uploads/Sales_Case_Study__2_.csv')
d.columns=['Date','Sales','COS','Qty']
d['Date']=pd.to_datetime(d.Date,dayfirst=True)
d=d.sort_values('Date').reset_index(drop=True)
print(d.Date.min(),d.Date.max(),len(d),(d.Date.diff().dt.days>1).sum(), d.Date.duplicated().sum())
d['price']=d.Sales/d.Qty; d['cpu']=d.COS/d.Qty
d['gp']=d.Sales-d.COS; d['gpm']=d.gp/d.Sales*100; d['gp_unit']=d.gp/d.Qty
print(d[['price','cpu','gpm','gp_unit']].describe())
print('avg simple',d.price.mean(),'weighted',d.Sales.sum()/d.Qty.sum())
print('overall GPM',d.gp.sum()/d.Sales.sum()*100,'neg days',(d.gp<0).sum())
d['ym']=d.Date.dt.to_period('M')
m=d.groupby('ym').agg(S=('Sales','sum'),Q=('Qty','sum'),G=('gp','sum'));m['p']=m.S/m.Q;m['gm']=m.G/m.S*100;print(m.round(1))
print(d.groupby(d.Date.dt.dayofweek).agg(Q=('Qty','mean'),p=('price','mean'),g=('gpm','mean')).round(2))
print(d.price.round(1).value_counts().head(10))
print(np.corrcoef(np.log(d.price),np.log(d.Qty)))
d.to_pickle('d.pkl')
import pandas as pd, numpy as np
import statsmodels.formula.api as smf
d=pd.read_pickle('d.pkl')
d['dow']=d.Date.dt.dayofweek
idx=d.groupby('dow').Qty.mean()/d.Qty.mean()
d['qadj']=d.Qty/d.dow.map(idx)   # weekday-adjusted qty
# plateaus: run-length segmentation on price (new segment when price deviates >3% from running segment median)
seg=[];s=0;start=0
for i in range(len(d)):
    if i>start:
        med=d.price.iloc[start:i].median()
        if abs(d.price.iloc[i]/med-1)>0.03:
            s+=1;start=i
    seg.append(s)
d['seg']=seg
g=d.groupby('seg').agg(start=('Date','min'),end=('Date','max'),n=('Date','size'),p=('price','mean'),q=('qadj','mean'),raw=('Qty','mean'),gm=('gpm','mean'))
g['p_prev']=g.p.shift();g['q_prev']=g.q.shift();g['n_prev']=g.n.shift()
g['dp']=g.p/g.p_prev-1
big=g[(g.n>=7)&(g.n_prev>=7)&(g.dp<-0.08)].copy()
big['dq']=big.q/big.q_prev-1
# midpoint elasticity
big['ped']=((big.q-big.q_prev)/((big.q+big.q_prev)/2))/((big.p-big.p_prev)/((big.p+big.p_prev)/2))
print(len(g));print(big.round(2).to_string())
# regression
d['lp']=np.log(d.price);d['lq']=np.log(d.Qty);d['t']=np.arange(len(d));d['m']=d.Date.dt.month
r=smf.ols('lq~lp+C(dow)+t',d).fit(cov_type='HAC',cov_kwds={'maxlags':7});print(r.params['lp'],r.bse['lp'],r.rsquared)
r2=smf.ols('lq~lp+C(dow)+C(m)+t',d).fit(cov_type='HAC',cov_kwds={'maxlags':7});print(r2.params['lp'],r2.bse['lp'])
# promo vs regular: relative to 91d median price
d['base']=d.price.rolling(91,center=True,min_periods=30).median()
d['promo']=d.price<d.base*0.95
print(d.groupby('promo').agg(n=('Date','size'),q=('Qty','mean'),qa=('qadj','mean'),p=('price','mean'),gm=('gpm','mean'),gp=('gp','sum'),gpu=('gp_unit','mean'),S=('Sales','sum')))
d.to_pickle('d2.pkl');big.to_pickle('big.pkl');g.to_pickle('g.pkl')
