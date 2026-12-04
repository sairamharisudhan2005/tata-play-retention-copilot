"""Train and evaluate churn models without leaking future information."""
import numpy as np
import pandas as pd
import joblib
from sklearn.compose import ColumnTransformer
from sklearn.pipeline import Pipeline
from sklearn.impute import SimpleImputer
from sklearn.preprocessing import StandardScaler, OneHotEncoder
from sklearn.model_selection import train_test_split, StratifiedKFold, GridSearchCV
from sklearn.linear_model import LogisticRegression
from sklearn.tree import DecisionTreeClassifier
from sklearn.ensemble import RandomForestClassifier
from sklearn.metrics import accuracy_score, precision_score, recall_score, f1_score, confusion_matrix
from features import NUM,CAT,build_features
from common import report,table


def pipeline(model, leak=False):
    """Build preprocessing and estimation as one fit-safe pipeline."""
    nums=NUM+(['next_cycle_recharge_inr'] if leak else [])
    cats=CAT+(['closure_request_logged'] if leak else [])
    pre=ColumnTransformer([('num',Pipeline([('imputer',SimpleImputer(strategy='median')),('scaler',StandardScaler())]),nums),('cat',Pipeline([('imputer',SimpleImputer(strategy='most_frequent')),('encoder',OneHotEncoder(handle_unknown='ignore'))]),cats)])
    return Pipeline([('pre',pre),('model',model)])


def metrics(y,p):
    """Compute binary classification statistics and retention cost."""
    tn,fp,fn,tp=confusion_matrix(y,p,labels=[0,1]).ravel()
    return dict(accuracy=accuracy_score(y,p),precision=precision_score(y,p,zero_division=0),recall=recall_score(y,p,zero_division=0),f1=f1_score(y,p,zero_division=0),TN=tn,FP=fp,FN=fn,TP=tp,cost=1200*fn+300*fp)


def main():
    s=build_features(pd.read_csv('data/clean/subscribers.csv'),pd.read_csv('data/clean/recharges.csv'))
    X=s.drop(columns='churned'); y=s.churned
    Xdev,Xtest,ydev,ytest=train_test_split(X,y,test_size=.2,stratify=y,random_state=42)
    Xtr,Xv,ytr,yv=train_test_split(Xdev,ydev,test_size=.25,stratify=ydev,random_state=42)
    blocks=['### Framing',table(pd.DataFrame([('Decision','Flag subscribers for retention before April'),('Who acts','Retention desk prioritises outbound offers'),('Target','churned'),('Type','Binary category: 0 stays, 1 leaves'),('Costs','INR 1,200 per missed churner; INR 300 per needless offer')],columns=['Question','Answer'])),f'Churn: {y.sum()} of {len(y)} ({y.mean():.2%}); missing recency: {s.recency_days.isna().sum()}.',table(pd.DataFrame([(name,len(x),int(z.sum())) for name,x,z in [('train',Xtr,ytr),('validation',Xv,yv),('test',Xtest,ytest)]],columns=['Set','Rows','Churners'])), 'Training fits parameters and cross-validation selects hyperparameters; validation selects the alert threshold and model; test is used only after these choices are frozen.']
    forest=lambda:RandomForestClassifier(n_estimators=100,random_state=42)
    leaky=pipeline(forest(),True).fit(Xtr,ytr); rf=pipeline(forest()).fit(Xtr,ytr)
    blocks += ['### Leakage experiment',table(pd.DataFrame([dict(experiment=name,**{k:v for k,v in metrics(yv,m.predict(Xv)).items() if k in ('accuracy','f1')}) for name,m in [('with leakage',leaky),('without leakage',rf)]]).round(3)), 'The closure request is logged in April and next-cycle recharge is known only afterward. Neither is available on March 31, so the apparently excellent leaky model cannot be deployed. Subscriber ID and target are also not features.']
    pre=rf.named_steps['pre']; n=pre.named_transformers_['num']; transformed=pre.transform(Xtr)
    a=transformed.toarray() if hasattr(transformed,'toarray') else transformed
    assert not np.isnan(a).any()
    blocks += ['### Preprocessing',f'Output columns: {a.shape[1]}; train median age: {n.named_steps["imputer"].statistics_[NUM.index("age")]:.1f}; train scaler mean tenure: {n.named_steps["scaler"].mean_[0]:.2f}; full-data tenure mean: {s.tenure_months.mean():.2f}. The sample mean differs because training excludes validation and test. No missing transformed values remain.']
    lr=pipeline(LogisticRegression(max_iter=1000)).fit(Xtr,ytr); tree=pipeline(DecisionTreeClassifier(random_state=42)).fit(Xtr,ytr)
    rows=[]
    for name,model in [('majority',None),('logistic',lr),('tree',tree),('forest',rf)]:
        p=np.zeros(len(yv)) if model is None else model.predict(Xv)
        rows.append(dict(model=name,train_accuracy=float((ytr==0).mean()) if model is None else model.score(Xtr,ytr),**{k:v for k,v in metrics(yv,p).items() if k in ('accuracy','precision','recall','f1')}))
    depth=[]
    for d in range(1,11):
        model=pipeline(DecisionTreeClassifier(max_depth=d,random_state=42)).fit(Xtr,ytr)
        depth.append((d,model.score(Xtr,ytr),f1_score(yv,model.predict(Xv))))
    blocks += ['### Baseline and overfitting',table(pd.DataFrame(rows).round(3)),table(pd.DataFrame(depth,columns=['depth','train_accuracy','val_f1']).round(3)), 'Increasing depth lets the greedy tree memorise increasingly small training groups. The widening train-validation gap indicates overfitting rather than better generalisation.']
    cv=StratifiedKFold(n_splits=5,shuffle=True,random_state=42)
    grids=[('logistic',LogisticRegression(max_iter=1000),{'model__C':[.01,.1,1,10,100]}),('forest',forest(),{'model__n_estimators':[50,100,150],'model__max_depth':[3,4,5,6,8],'model__max_features':[3,4,5]})]
    models={}; rows=[]; curves=[]; choices={}
    for name,model,grid in grids:
        search=GridSearchCV(pipeline(model),grid,cv=cv,scoring='f1',n_jobs=2).fit(Xtr,ytr)
        models[name]=search.best_estimator_
        rows.append(dict(model=name,combinations=len(search.cv_results_['params']),fits=5*len(search.cv_results_['params']),best_params=search.best_params_,mean_f1=search.best_score_,std_f1=search.cv_results_['std_test_score'][search.best_index_]))
        probs=models[name].predict_proba(Xv)[:,1]
        curve=[dict(model=name,threshold=t,**metrics(yv,probs>=t)) for t in np.round(np.arange(.1,.901,.05),2)]
        curves.extend(curve); choices[name]=min(curve,key=lambda x:x['cost'])
    blocks += ['### Cross-validation',table(pd.DataFrame(rows).round(3)),f'{min(rows,key=lambda x:x["std_f1"])["model"]} has the smaller cross-fold standard deviation, indicating more consistent performance across training samples. The forest uses 45 combinations and 225 fold fits (plus final refit).','### Validation cost sweep',table(pd.DataFrame(curves)[['model','threshold','FP','FN','cost']]),table(pd.DataFrame(choices.values()).round(3))]
    selected=min(choices,key=lambda name:choices[name]['cost'])
    blocks += [f'Selected **{selected}** before testing because its validation cost is lowest. Accuracy alone does not reflect the fourfold cost of a missed churner. Logistic regression coefficients are easier to explain, whereas a forest captures nonlinear interactions. Feature importance helps explain the forest but does not establish causation.']
    test=[]
    for name,model in models.items():
        test.append(dict(model=name,threshold=choices[name]['threshold'],**metrics(ytest,model.predict_proba(Xtest)[:,1]>=choices[name]['threshold'])))
    no_action=1200*int(ytest.sum()); all_action=300*int((ytest==0).sum())
    m=next(r for r in test if r['model']==selected)
    passed=m['cost']<=.6*no_action and m['recall']>=.55 and m['f1']>=.5
    blocks += ['### Test evaluation',table(pd.DataFrame(test).round(3)),f'No action: INR {no_action:,}; offer everyone: INR {all_action:,}; selected cost ratio: {m["cost"]/no_action:.2%}. All three acceptance bars passed: {passed}.']
    best_rf=models['forest']; best_lr=models['logistic']
    imp=pd.DataFrame({'feature':best_rf.named_steps['pre'].get_feature_names_out(),'importance':best_rf.named_steps['model'].feature_importances_}).sort_values('importance',ascending=False).head(5)
    coef=pd.Series(best_lr.named_steps['model'].coef_[0],index=best_lr.named_steps['pre'].get_feature_names_out())
    blocks += ['### Model explanation',table(imp.round(4)),table(pd.DataFrame([(f,float(coef['num__'+f]),reading) for f,reading in [('support_calls_90d','More service calls indicate frustration'),('tenure_months','Longer relationships can reduce risk'),('n_failed_6m','Failed payments indicate friction')]],columns=['feature','coefficient','business reading']).round(4)), 'Importance measures predictive contribution, not causal effect. Recency reflects missed renewal, tenure reflects relationship maturity and viewing/spend may signal engagement or affordability.']
    model=models[selected]; joblib.dump(model,'outputs/churn_model.joblib'); p=model.predict_proba(Xtest)[:,1]
    reload=joblib.load('outputs/churn_model.joblib'); assert np.array_equal(p,reload.predict_proba(Xtest)[:,1])
    pd.DataFrame({'subscriber_id':Xtest.subscriber_id,'churn_probability':p,'churned':ytest}).to_csv('outputs/test_scores.csv',index=False)
    blocks += [f'Model reload probabilities identical: True. Saved {len(p)} test scores. No imputer, scaler, encoder or threshold search saw test rows. Order: split → fit and tune on training → choose cost on validation → final test once.']
    report('b',blocks); print('Part B complete',selected,m,flush=True)

if __name__=='__main__': main()
