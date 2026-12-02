"""Synthetic, reproducible research scenario. NO human-subject measurements.

Run with the bundled Codex Python (numpy and pandas). Uses no application DB.
All learning parameters are assumptions, not fitted treatment effects.
"""
from pathlib import Path
from statistics import NormalDist
import csv
import hashlib
import json
import math
import platform
import numpy as np
import pandas as pd

ROOT = Path(__file__).resolve().parents[1]
DATA = ROOT / 'datos'
DATA.mkdir(parents=True, exist_ok=True)
SEED = 20261105
DEPARTMENTS = ['Finanzas', 'Tecnología', 'Recursos humanos', 'Operaciones', 'Comercial']
OFFSETS = np.array([0.18, -0.20, 0.08, 0.12, -0.06])
ND = NormalDist()


def sigmoid(x):
    return 1.0 / (1.0 + np.exp(-np.clip(x, -35, 35)))


def logit(p):
    return np.log(p / (1-p))


def generate(seed=SEED, extra=0.16, retention='complete'):
    rng = np.random.default_rng(seed)
    arm = np.repeat([0, 1], 300)
    dept = np.tile(np.repeat(np.arange(5), 60), 2)
    vulnerability = rng.normal(0, 0.75, 600)
    user = np.arange(600)
    rows = []
    for month in range(7):
        # Equal exogenous message challenge for both arms. Month is an index,
        # not a claimed calendar field study. No direct generation of emails.
        challenge = [0, .08, -.05, .1, -.02, .06, 0][month]
        p_click = sigmoid(logit(.32) + .8*vulnerability + OFFSETS[dept] + challenge - month*(.065 + extra*arm))
        clicked = rng.random(600) < p_click
        p_report = sigmoid(logit(.40) - .5*vulnerability - .4*OFFSETS[dept] - .55*clicked + month*(.055 + 1.125*extra*arm))
        reported = rng.random(600) < p_report
        # The benign-probe false-report probability is identical in both arms.
        p_false = sigmoid(logit(.055) + .15*vulnerability + .1*OFFSETS[dept])
        benign_report = rng.random(600) < p_false
        benign_click = rng.random(600) < .40
        if retention == 'complete' or month < 6:
            observed = np.ones(600, dtype=bool)
        elif retention == 'mcar':
            observed = rng.random(600) < .8
        elif retention == 'mnar':
            # In the adaptive arm, high-risk subjects leave more frequently.
            p_stay = sigmoid(logit(.80) - .95*vulnerability*arm)
            observed = rng.random(600) < p_stay
        else:
            raise ValueError(retention)
        for i in user:
            base = dict(user_id=f'S{i+1:04}', arm='adaptativa' if arm[i] else 'estatica', arm_code=int(arm[i]), department=DEPARTMENTS[dept[i]], department_code=int(dept[i]), month=month, vulnerability=float(vulnerability[i]), observed=int(observed[i]), synthetic=1)
            rows.append(dict(**base, is_phishing=1, clicked=int(clicked[i]), reported=int(reported[i]), actionable_report=int(reported[i] and not clicked[i])))
            rows.append(dict(**base, is_phishing=0, clicked=int(benign_click[i]), reported=int(benign_report[i]), actionable_report=0))
    return pd.DataFrame(rows)


def wilson(k, n):
    if n == 0:
        return [None, None]
    z = 1.959963984540054
    p = k/n
    center = (p + z*z/(2*n)) / (1 + z*z/n)
    half = z*math.sqrt(p*(1-p)/n + z*z/(4*n*n)) / (1+z*z/n)
    return [center-half, center+half]


def fisher_exact(a, b, c, d):
    # Two-sided Fisher test: sum tables no more probable than observed.
    n, row, col = a+b+c+d, a+b, a+c
    def choose(n, k):
        return math.lgamma(n+1)-math.lgamma(k+1)-math.lgamma(n-k+1)
    def lp(x):
        return choose(col,x)+choose(n-col,row-x)-choose(n,row)
    observed = lp(a)
    return min(1.0, sum(math.exp(lp(x)) for x in range(max(0,row-(n-col)),min(row,col)+1) if lp(x) <= observed + 1e-10))


def metric_frame(frame, month, arm):
    f = frame[(frame.month == month) & (frame.arm_code == arm) & (frame.observed == 1)]
    phishing = f[f.is_phishing == 1]
    benign = f[f.is_phishing == 0]
    n, nb = len(phishing), len(benign)
    clicks, reports, actionable = [int(phishing[c].sum()) for c in ['clicked','reported','actionable_report']]
    false = int(benign.reported.sum())
    dprime = ND.inv_cdf((reports+.5)/(n+1))-ND.inv_cdf((false+.5)/(nb+1))
    return dict(n=n, benign_n=nb, clicks=clicks, reports=reports, actionable=actionable, false_reports=false,
                click_rate=clicks/n, report_rate=reports/n, actionable_rate=actionable/n,
                false_rate=false/nb, balanced_accuracy=.5*(reports/n+1-false/nb), dprime=dprime,
                click_ci=wilson(clicks,n), report_ci=wilson(reports,n), actionable_ci=wilson(actionable,n))


def bootstrap_effects(frame, repetitions=2000, seed=SEED+1, department=None):
    rng = np.random.default_rng(seed)
    ph = frame[frame.is_phishing == 1]
    if department is not None:
        ph = ph[ph.department_code == department]
    baseline = ph[ph.month == 0].sort_values('user_id')
    end = ph[ph.month == 6].sort_values('user_id')
    benign = frame[(frame.is_phishing == 0) & (frame.month == 6)].sort_values('user_id')
    results = {name:np.empty(repetitions) for name in ['difference','did','rr','false_difference']}
    group_arrays = {}
    for arm in [0,1]:
        b = baseline[baseline.arm_code == arm]
        e = end[end.arm_code == arm]
        ids = b.user_id.to_numpy()
        e = e.set_index('user_id').loc[ids]
        f = benign.set_index('user_id').loc[ids]
        group_arrays[arm] = (b.actionable_report.to_numpy(),e.actionable_report.to_numpy(),f.reported.to_numpy(),b.department_code.to_numpy())
    for j in range(repetitions):
        summaries = {}
        for arm, (b,e,f,d) in group_arrays.items():
            indices = np.concatenate([rng.choice(np.where(d == dep)[0],sum(d==dep),replace=True) for dep in sorted(set(d))])
            summaries[arm] = (b[indices].mean(),e[indices].mean(),f[indices].mean())
        s, a = summaries[0], summaries[1]
        results['difference'][j] = a[1]-s[1]
        results['did'][j] = (a[1]-a[0])-(s[1]-s[0])
        results['rr'][j] = a[1]/max(s[1],1e-9)
        results['false_difference'][j] = a[2]-s[2]
    return {name:list(np.quantile(values,[.025,.975])) for name,values in results.items()}


def clustered_logit(frame):
    f = frame[frame.is_phishing == 1].sort_values(['user_id','month'])
    a, t = f.arm_code.to_numpy(), f.month.to_numpy()
    X = np.column_stack([np.ones(len(f)),a,t,a*t] + [(f.department_code.to_numpy()==j).astype(float) for j in range(1,5)])
    y = f.actionable_report.to_numpy()
    beta = np.zeros(X.shape[1])
    for iteration in range(100):
        mu = sigmoid(X@beta)
        H = X.T @ ((mu*(1-mu))[:,None]*X)
        delta = np.linalg.solve(H,X.T@(y-mu))
        beta += delta
        if np.max(np.abs(delta)) < 1e-9:
            break
    mu = sigmoid(X@beta)
    bread = np.linalg.inv(X.T@((mu*(1-mu))[:,None]*X))
    cluster_scores = np.array([(X*(y-mu)[:,None])[i:i+7].sum(axis=0) for i in range(0,len(y),7)])
    G, n, p = len(cluster_scores),len(y),X.shape[1]
    correction = G/(G-1)*(n-1)/(n-p)
    covariance = correction * bread @ (cluster_scores.T@cluster_scores) @ bread
    se = np.sqrt(np.diag(covariance))
    return dict(estimand='arm_x_month',beta=float(beta[3]),se=float(se[3]),odds_ratio=float(np.exp(beta[3])),ci=list(np.exp(beta[3]+np.array([-1,1])*1.95996398454*se[3])),p=float(math.erfc(abs(beta[3]/se[3])/math.sqrt(2))),iterations=iteration+1,clusters=G)


def monte_carlo(repetitions=500):
    scenarios=[('Nulo',0.0,'complete'),('Aprendizaje menor',.08,'complete'),('Escenario base',.16,'complete'),('Aprendizaje mayor',.24,'complete'),('Pérdida MCAR',.16,'mcar'),('Pérdida MNAR',.16,'mnar')]
    output=[]
    for label, extra, missing in scenarios:
        estimates=[]; full_values=[]; covered=[]; retain=[]
        for repeat in range(repetitions):
            # Paired random streams across scenarios facilitate comparisons.
            arm,y,observed=endpoint_arrays(SEED+1000+repeat,extra,missing)
            means=[y[(arm==a)&observed].mean() for a in [0,1]]
            counts=[sum((arm==a)&observed) for a in [0,1]]
            diff=float(means[1]-means[0])
            se=math.sqrt(sum(means[a]*(1-means[a])/counts[a] for a in [0,1]))
            estimates.append(diff); full_values.append(float(y[arm==1].mean()-y[arm==0].mean()));covered.append(abs(diff)>1.95996398454*se);retain.append(observed.mean())
        estimates=np.array(estimates);bias=estimates-np.array(full_values)
        probability=float(np.mean(covered))
        output.append(dict(scenario=label,extra_slope=extra,retention=missing,mean_retention=float(np.mean(retain)),mean_difference=float(estimates.mean()),mc_interval=list(np.quantile(estimates,[.025,.975])),mean_bias=float(bias.mean()),bias_mcse=float(bias.std(ddof=1)/math.sqrt(repetitions)),exclusion_fraction=probability,exclusion_mcse=math.sqrt(probability*(1-probability)/repetitions),mean_mcse=float(estimates.std(ddof=1)/math.sqrt(repetitions)),repetitions=repetitions))
    return output


def endpoint_arrays(seed,extra,retention):
    rng=np.random.default_rng(seed)
    arm=np.repeat([0,1],300)
    dept=np.tile(np.repeat(np.arange(5),60),2)
    v=rng.normal(0,.75,600)
    for t in range(7):
        challenge=[0,.08,-.05,.1,-.02,.06,0][t]
        clicked=rng.random(600)<sigmoid(logit(.32)+.8*v+OFFSETS[dept]+challenge-t*(.065+extra*arm))
        reported=rng.random(600)<sigmoid(logit(.40)-.5*v-.4*OFFSETS[dept]-.55*clicked+t*(.055+1.125*extra*arm))
        rng.random(600);rng.random(600)
    observed=np.ones(600,dtype=bool)
    if retention=='mcar': observed=rng.random(600)<.8
    if retention=='mnar': observed=rng.random(600)<sigmoid(logit(.80)-.95*v*arm)
    return arm,(reported & ~clicked).astype(float),observed


def audit_sources():
    project=ROOT.parent if (ROOT.parent/'backend/app').exists() else ROOT/'artefacto_sentinel'
    paths=[]
    for folder in ['backend/app','backend/tests','backend/migrations','frontend/src','workflows','scripts']:
        paths.extend(p for p in (project/folder).rglob('*') if p.is_file() and p.suffix in ['.py','.tsx','.ts','.css','.json','.md','.ps1','.txt'] and '__pycache__' not in str(p))
    paths.extend(project/name for name in ['Dockerfile','compose.yaml','alembic.ini','README.md','backend/requirements.lock.txt','frontend/package-lock.json','docs/VALIDACION.md','docs/ARQUITECTURA.md'])
    manifest=[]
    for p in sorted(set(paths)):
        data=p.read_bytes()
        manifest.append(dict(path=p.relative_to(project).as_posix(),bytes=len(data),sha256=hashlib.sha256(data).hexdigest()))
    (DATA/'manifiesto_codigo.json').write_text(json.dumps(manifest,indent=2),encoding='utf-8')
    return len(manifest)


def main():
    frame=generate()
    assert len(frame)==8400 and frame.user_id.nunique()==600
    assert frame.groupby(['user_id','month','is_phishing']).size().max()==1
    assert not ((frame.actionable_report==1)&((frame.reported==0)|(frame.clicked==1)|(frame.is_phishing==0))).any()
    for missing in ['complete','mcar','mnar']:
        check=generate(SEED,.16,missing)
        end=check[(check.month==6)&(check.is_phishing==1)]
        _,fast_y,fast_o=endpoint_arrays(SEED,.16,missing)
        assert np.array_equal(fast_y,end.actionable_report.to_numpy())
        assert np.array_equal(fast_o,end.observed.to_numpy().astype(bool))
    frame.to_csv(DATA/'datos_sinteticos.csv',index=False,float_format='%.10f')
    trend={str(a):[metric_frame(frame,t,a) for t in range(7)] for a in [0,1]}
    boot=bootstrap_effects(frame)
    base_s,base_a=trend['0'][0],trend['1'][0]
    final_s,final_a=trend['0'][6],trend['1'][6]
    effects=dict(difference=final_a['actionable_rate']-final_s['actionable_rate'],rr=final_a['actionable_rate']/final_s['actionable_rate'],did=(final_a['actionable_rate']-base_a['actionable_rate'])-(final_s['actionable_rate']-base_s['actionable_rate']),false_difference=final_a['false_rate']-final_s['false_rate'],ci=boot,
                 primary_p=fisher_exact(final_a['actionable'],300-final_a['actionable'],final_s['actionable'],300-final_s['actionable']),false_p=fisher_exact(final_a['false_reports'],300-final_a['false_reports'],final_s['false_reports'],300-final_s['false_reports']))
    departments=[]
    for dep in range(5):
        f=frame[frame.department_code==dep]
        a,s=metric_frame(f,6,1),metric_frame(f,6,0)
        departments.append(dict(department=DEPARTMENTS[dep],difference=a['actionable_rate']-s['actionable_rate'],ci=bootstrap_effects(frame,department=dep)['difference'],adaptative=a['actionable'],static=s['actionable'],n=60))
    result=dict(synthetic=True,seed=SEED,n_users=600,arms=2,n_per_arm=300,n_departments=5,months=list(range(7)),n_messages=len(frame),bootstrap_repetitions=2000,scenario_parameters={'extra_slope':.16,'sigma_vulnerability':.75,'base_click':.32,'base_report':.40,'base_false_report':.055,'static_click_slope':.065,'static_report_slope':.055,'report_extra_multiplier':1.125},trend=trend,effects=effects,model=clustered_logit(frame),departments=departments,monte_carlo=monte_carlo(),source_files_audited=audit_sources(),environment={'python':platform.python_version(),'numpy':np.__version__,'pandas':pd.__version__})
    (DATA/'resultados.json').write_text(json.dumps(result,indent=2,ensure_ascii=False),encoding='utf-8')
    print(json.dumps({'n_messages':len(frame),'end_static':final_s,'end_adaptive':final_a,'effects':effects,'model':result['model'],'monte_carlo':result['monte_carlo']},ensure_ascii=False,indent=2))


if __name__=='__main__':
    main()
