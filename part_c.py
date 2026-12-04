"""Profile subscribers and estimate expected revenue at risk."""
import numpy as np
import pandas as pd
from sklearn.cluster import KMeans
from sklearn.preprocessing import StandardScaler
from sklearn.metrics import silhouette_score, r2_score, mean_absolute_error, mean_squared_error
from sklearn.model_selection import train_test_split, GridSearchCV, cross_val_score
from sklearn.linear_model import LinearRegression,Ridge,Lasso
from sklearn.pipeline import make_pipeline
from common import report,table


def main():
    s=pd.read_csv('data/clean/subscribers.csv')
    cols=['tenure_months','hours_watched_per_week','monthly_recharge_inr']
    scaler=StandardScaler(); z=scaler.fit_transform(s[cols]); models={}; rows=[]
    for k in range(2,9):
        m=KMeans(n_clusters=k,n_init=10,random_state=42).fit(z); models[k]=m
        rows.append((k,m.inertia_,silhouette_score(z,m.labels_)))
    blocks=['### K-means',table(pd.DataFrame(rows,columns=['K','inertia','silhouette']).round(3)), 'Inertia falls as more centroids divide the same points. K=2 has the highest silhouette because it separates broad groups, but it misses differences in tenure and spending. K=4 balances the elbow, comparable silhouette among K=3–5 and actionable business groups.']
    m=models[4]; s['segment_id']=m.labels_
    profile=s.groupby('segment_id').agg(size=('subscriber_id','size'),tenure=('tenure_months','mean'),hours=('hours_watched_per_week','mean'),monthly=('monthly_recharge_inr','mean'),churn_rate=('churned','mean'))
    premium=profile.monthly.idxmax(); risk=profile.churn_rate.idxmax(); names={premium:'Premium',risk:'At-Risk'}
    other=profile.drop(index=list(names)).sort_values('monthly').index.tolist(); names.update(dict(zip(other,['Budget','Established Families'])))
    actions={'Premium':'Protect viewing quality and offer relevant premium content','At-Risk':'Proactive onboarding and retention review','Budget':'Explain affordable plan options','Established Families':'Promote relevant family packs'}
    profile['name']=profile.index.map(names); profile['action']=profile.name.map(actions)
    s['segment_name']=s.segment_id.map(names); s[['subscriber_id','segment_id','segment_name']].to_csv('outputs/segments.csv',index=False)
    new=pd.DataFrame([[4,15,520]],columns=cols); scaled=(new.to_numpy()[0]-scaler.mean_)/scaler.scale_; distances=np.sqrt(((m.cluster_centers_-scaled)**2).sum(axis=1)); nearest=int(distances.argmin()); assert nearest==m.predict(scaler.transform(new))[0]
    blocks += [table(profile.reset_index().round(3)), 'Cluster numbers are arbitrary labels. Churn is used only to describe clusters, not to fit them.',f'Hand calculation: mean={scaler.mean_.round(4).tolist()}, scale={scaler.scale_.round(4).tolist()}, z=(x−mean)/scale={scaled.round(4).tolist()}. Distance is sqrt(sum((z−centroid)^2)).',table(pd.DataFrame({'segment_id':range(4),'name':[names[i] for i in range(4)],'centroid':[str(c.round(4).tolist()) for c in m.cluster_centers_],'distance':distances}).round(4)),f'Nearest: {names[nearest]} ({nearest}); predict agrees.']
    viewing=['hours_watched_per_week','hd_hours_per_week','sports_hours_per_week','channels_watched']; corr=s[viewing].corr()
    pairs=[(a,b,corr.loc[a,b]) for i,a in enumerate(viewing) for b in viewing[i+1:] if abs(corr.loc[a,b])>.9]
    blocks += ['### Collinearity',table(corr.round(3).reset_index()),table(pd.DataFrame(pairs,columns=['feature A','feature B','correlation']).round(3))]
    features=['monthly_recharge_inr','tenure_months',*viewing,'support_calls_90d']; stay=s[s.churned==0]; X=stay[features]; y=stay.next_cycle_recharge_inr
    Xtr,Xte,ytr,yte=train_test_split(X,y,test_size=.2,random_state=42)
    alphas=[.001,.01,.1,.5,1,2,3,10,30,100]; results=[]; fitted={}
    for name,model in [('Linear',LinearRegression()),('Ridge',Ridge()),('Lasso',Lasso(max_iter=10000))]:
        pipe=make_pipeline(StandardScaler(),model)
        if name=='Linear':
            cv=cross_val_score(pipe,Xtr,ytr,cv=5,scoring='r2').mean(); alpha='none'; pipe.fit(Xtr,ytr)
        else:
            key=name.lower()+'__alpha'; search=GridSearchCV(pipe,{key:alphas},cv=5,scoring='r2').fit(Xtr,ytr); pipe=search.best_estimator_; alpha=search.best_params_[key]; cv=search.best_score_
        fitted[name]=pipe; pred=pipe.predict(Xte)
        results.append(dict(model=name,alpha=alpha,cv_r2=cv,test_r2=r2_score(yte,pred),mae=mean_absolute_error(yte,pred),rmse=np.sqrt(mean_squared_error(yte,pred))))
    coef=pd.Series(fitted['Lasso'].named_steps['lasso'].coef_,index=features)
    blocks += ['### Spend model',f'{len(Xtr)} train rows; {len(Xte)} test rows, all non-churners.',table(pd.DataFrame(results).round(5)),table(coef.rename('coefficient').reset_index().round(5)),f'Exactly zero coefficients: {", ".join(coef[coef==0].index)}. Lasso penalises absolute coefficient size and may set redundant predictors to zero. With highly correlated viewing measures, a retained predictor can carry most of the same information.']
    stability={}
    for name in ['Linear','Ridge']:
        values=[]
        for k in range(5):
            sample=Xtr.sample(frac=.8,random_state=k); model=LinearRegression() if name=='Linear' else Ridge(alpha=30)
            model=make_pipeline(StandardScaler(),model).fit(sample,ytr.loc[sample.index]); values.append(model.steps[-1][1].coef_[features.index('hours_watched_per_week')])
        stability[name]=np.std(values,ddof=0)
    blocks += [f'Population coefficient standard deviation: Linear {stability["Linear"]:.3f}; Ridge(alpha=30) {stability["Ridge"]:.3f}. Correlated features make individual coefficients sensitive to sampling; Ridge shrinkage stabilises them.']
    scores=pd.read_csv('outputs/test_scores.csv'); priority=scores.merge(s[['subscriber_id','segment_name',*features]],on='subscriber_id',validate='one_to_one')
    priority['predicted_next_recharge_inr']=fitted['Ridge'].predict(priority[features]); priority['revenue_at_risk_inr']=priority.churn_probability*priority.predicted_next_recharge_inr
    priority=priority.sort_values('revenue_at_risk_inr',ascending=False).head(15)[['subscriber_id','churn_probability','predicted_next_recharge_inr','revenue_at_risk_inr','segment_name','churned']]
    priority.to_csv('outputs/retention_priority.csv',index=False)
    blocks += ['### Revenue at risk',table(priority.round(4)),f'Total: INR {priority.revenue_at_risk_inr.sum():,.2f}; actual churners: {priority.churned.sum()} of 15. This test-set list has known outcomes and illustrates the method; it is not a forward-looking evaluation.']
    report('c',blocks); print('Part C complete',priority.churned.sum())

if __name__=='__main__': main()
