"""Derive six manuscript tables and six publication figures from frozen evidence."""
import json
from pathlib import Path
import numpy as np
import pandas as pd
import matplotlib
matplotlib.use('Agg')
import matplotlib.pyplot as plt
from matplotlib.patches import FancyBboxPatch, FancyArrowPatch

HERE=Path(__file__).resolve().parent
EV=HERE/'evidencia'
OUT=HERE/'material'
OUT.mkdir(exist_ok=True)
R=json.loads((EV/'entrenamiento/results.json').read_text(encoding='utf-8'))
E=json.loads((EV/'evaluacion_politicas/results.json').read_text(encoding='utf-8'))
D=pd.read_csv(EV/'datos/dataset_original.csv')
TRACE=pd.read_csv(EV/'evaluacion_politicas/interactions.csv')
NAMES={'logistic':'RL','forest':'RF','svm':'SVM','voting':'Voting','stacking':'Stacking'}
POL={'adaptive':'Adaptativa','coverage':'Cobertura sin ML','random':'Aleatoria','rules':'Reglas','adaptive_legacy':'Riesgo objetivo'}
ORDER=['adaptive','coverage','random','rules','adaptive_legacy']
SCEN={'document':'Documento','approval':'Aprobación','account':'Cuenta','survey':'Encuesta','notice':'Notificación'}
COLORS=['#176759','#5689aa','#9b6940','#765c9e','#777777']
plt.rcParams.update({'font.family':'DejaVu Sans','font.size':9,'axes.titlesize':10,'axes.labelsize':9,'legend.fontsize':8,'xtick.labelsize':8,'ytick.labelsize':8,'axes.spines.top':False,'axes.spines.right':False,'savefig.bbox':'tight'})
def num(value,digits=4): return f'{value:.{digits}f}'.replace('.',',')
def pct(value,digits=2): return num(value*100,digits)
def pm(values): return num(np.mean(values))+' ± '+num(np.std(values,ddof=1))
def save(fig,n):
    fig.savefig(OUT/f'figura_{n}.png',dpi=400,facecolor='white')
    fig.savefig(OUT/f'figura_{n}.pdf',facecolor='white')
    plt.close(fig)
tables={}
tables['1']={'title':'Configuración del estudio sintético y unidades de análisis','headers':['Componente','Entrenamiento y predicción','Evaluación de políticas'],'widths':[1.2,2.55,2.55],'rows':[
 ['Perfiles y réplicas','160 perfiles × 3 réplicas independientes','100 perfiles × 3 réplicas; mismos perfiles en 3 mecanismos'],
 ['Registros','1600 decisiones por réplica; 4800 en total','900 evaluaciones por estrategia; 54 000 prácticas en total'],
 ['Secuencia','10 prácticas por perfil','12 prácticas; pretest y postest de 20 ítems'],
 ['Semillas','2026, 3035 y 4044','19001, 20010 y 21019'],
 ['Partición externa','112 / 24 / 24 perfiles por réplica','Cohortes independientes del entrenamiento'],
 ['Mecanismos','Heterogéneo','Heterogéneo, no lineal y cambio de distribución'],
 ['Contaminación / aprendizaje','η = 0,08; λ = 0,12','η = 0,08; λ = 0,12'],
 ['Espacio de ejercicios','5 escenarios × 3 variantes × 3 niveles × 2 tipos','90 candidatos; postest con variante C, niveles 1 y 3'],
 ['Incertidumbre','Bootstrap e intercambio por 72 grupos de prueba','Bootstrap y signos por 300 perfiles; mecanismos promediados']],
 'note':'Los perfiles son entidades generadas, no personas. Los 900 casos por estrategia son combinaciones relacionadas de perfil y mecanismo. La partición externa es 70/15/15 % y los folds internos utilizan solo entrenamiento.'}
studies=pd.DataFrame(R['studies']).groupby('model')[['completed','pruned','failed']].sum()
ranges={'logistic':'C: 0,001–100 (log)','forest':'Árboles: 50–200; profundidad: 3, 6, 10 o libre; hoja: 2–12; fracción: 0,5, 0,8 o 1','svm':'C: 0,05–30 (log); γ: scale, 0,01, 0,05 o 0,1','voting':'Configuración de RL, RF y SVM; pesos enteros 1–4','stacking':'Configuración de RF y SVM; C del combinador RL: 0,001–100 (log)'}
tables['2']={'title':'Candidatos y ejecución de la búsqueda de hiperparámetros','headers':['Modelo','Familia y combinación','Espacio de búsqueda','Completos / podados'],'widths':[.65,1.3,3.35,1.0], 'rows':[
 [NAMES[m],family,ranges[m],f'{int(studies.loc[m,"completed"])} / {int(studies.loc[m,"pruned"])}'] for m,family in [('logistic','Clásico lineal'),('forest','Clásico arbóreo'),('svm','Clásico; calibración sigmoide'),('voting','Híbrido; promedio ponderado'),('stacking','Híbrido; RF + SVM → RL')]],
 'note':'Se ejecutaron 36 ensayos por candidato, 12 por réplica: 180 en total, 142 completos y 38 podados; ninguno falló. Optuna maximiza −Brier mediante TPE y poda por mediana entre folds. Log indica muestreo logarítmico. Las tres bases de Voting se ajustan dentro de cada ensayo.'}
rows=[]
for m in NAMES:
    reps=[x for x in R['repetitions'] if x['model']==m]
    rows.append([NAMES[m],pm([x['validation']['brier'] for x in reps]),pm([x['test']['brier'] for x in reps]),pm([x['test']['f1_macro'] for x in reps]),pm([x['test']['roc_auc'] for x in reps]),pct(np.mean([x['test']['accuracy'] for x in reps]))])
refs=R['reference']['repetitions']
rows.append(['Constante',pm([x['validation']['brier'] for x in refs]),pm([x['test']['brier'] for x in refs]),pm([x['test']['f1_macro'] for x in refs]),pm([x['test']['roc_auc'] for x in refs]),pct(R['reference']['test']['accuracy'])])
tables['3']={'title':'Desempeño de validación y prueba en las tres réplicas sintéticas','headers':['Modelo','Brier validación','Brier prueba','F1 macro prueba','AUC ROC prueba','Exactitud prueba (%)'],'widths':[.7,1.12,1.12,1.12,1.12,1.12],'rows':rows,'note':'Media ± desviación estándar muestral entre tres réplicas, salvo exactitud, presentada como media porcentual. Brier menor es mejor; F1, AUC y exactitud mayores son mejores. El umbral de clasificación es 0,5. RL se seleccionó por validación antes de consultar prueba; la referencia constante no fue candidata.'}
rows=[]
for field,label in [('statistics','Validación'),('test_statistics','Prueba')]:
    for c in R[field]['comparisons']:
        if c['left']=='logistic': rows.append([label,'RL − '+NAMES[c['right']],num(c['difference'],6),f'[{num(c["ci_low"],6)}; {num(c["ci_high"],6)}]',num(c['p_holm'],3)])
tables['4']={'title':'Diferencias pareadas de puntuación de RL frente a los demás candidatos','headers':['Conjunto','Comparación','Δ de −Brier','IC del 95 %','p Holm'],'widths':[.9,1.2,1.05,2.0,1.15],'rows':rows,'note':'Una diferencia positiva favorece a RL. Bootstrap percentil e intercambio de predicciones por participante y réplica, 1000 remuestreos y 72 grupos por conjunto. Holm se aplica a las diez comparaciones entre modelos de cada conjunto, aunque aquí se muestran cuatro. Los IC son individuales, no simultáneos. Las comparaciones de validación son exploratorias.'}
rows=[]
for p in ORDER:
    row=next(x for x in E['policies'] if x['policy']==p)
    c=next(x for x in E['coverage'] if x['policy']==p)
    rows.append([POL[p],pct(row['pre_accuracy']),pct(row['post_accuracy']),pct(row['gain']),num(c['mean_scenarios'],2),pct(c['full_coverage_rate'],1)])
tables['5']={'title':'Aciertos sintéticos y cobertura después de doce prácticas','headers':['Estrategia','Pretest (%)','Postest (%)','Ganancia (pp)','Escenarios medios','Cobertura total (%)'],'widths':[1.35,.9,.9,1.0,1.0,1.15],'rows':rows,'note':'Cada estrategia reúne 900 evaluaciones de 300 perfiles bajo tres mecanismos. Los aciertos se miden sobre una composición fija de veinte ítems. Ganancia = postest − pretest; pp indica puntos porcentuales. La cobertura total exige visitar los cinco escenarios y es una propiedad del recorrido, no una medida de aprendizaje humano.'}
rows=[[POL[c['baseline']],num(c['difference']*100,3),f'[{num(c["ci_low"]*100,3)}; {num(c["ci_high"]*100,3)}]',num(c['p_value'],3),num(c['p_holm'],3)] for c in E['comparisons']]
tables['6']={'title':'Diferencias del postest entre la estrategia adaptativa y cada referencia','headers':['Referencia','Diferencia (pp)','IC del 95 % (pp)','p sin ajuste','p Holm'],'widths':[1.5,1.1,1.65,1.05,1.0],'rows':rows,'note':'Diferencia = adaptativa − referencia. Los tres mecanismos se promedian dentro de perfil y réplica antes del bootstrap pareado y la permutación de signos, con 1000 remuestreos y 300 perfiles. Holm corrige cuatro comparaciones. Los IC individuales incluyen cero en todos los casos; esto no establece equivalencia.'}
(OUT/'tablas.json').write_text(json.dumps(tables,ensure_ascii=False,indent=2),encoding='utf-8')
for number,table in tables.items(): pd.DataFrame(table['rows'],columns=table['headers']).to_csv(OUT/f'tabla_{number}.csv',index=False,encoding='utf-8-sig')

# Figure 1: original schematic of implemented responsibilities and frozen evaluation.
fig,ax=plt.subplots(figsize=(6.4,4.2));ax.set_xlim(0,10);ax.set_ylim(0,6);ax.axis('off')
def box(x,y,w,h,title,body,color='#eef3ef'):
    ax.add_patch(FancyBboxPatch((x,y),w,h,boxstyle='round,pad=0.08',facecolor=color,edgecolor='#687d72',linewidth=.8))
    ax.text(x+w/2,y+h-.22,title,ha='center',va='top',fontweight='bold',fontsize=10)
    ax.text(x+w/2,y+.13,body,ha='center',va='bottom',fontsize=9,linespacing=1.5)
def arrow(a,b): ax.add_patch(FancyArrowPatch(a,b,arrowstyle='-|>',mutation_scale=12,color='#355f50'))
box(.2,4.55,2.8,1.1,'React · gestión','Plantillas y campañas\nDecisiones y reportes')
box(3.6,4.55,2.8,1.1,'FastAPI · servicio','Autenticación y API\nInferencia y trazabilidad')
box(7,4.55,2.8,1.1,'Streamlit · análisis','EDA y entrenamiento\nEvaluación y exportación')
arrow((3,5.1),(3.55,5.1));arrow((7,5.1),(6.45,5.1))
box(.2,2.65,4.4,1.2,'CRISP-DM · fases 1 a 3','Objetivo → datos sintéticos → preparación\nHistorial previo y separación por perfil')
box(5.3,2.65,4.5,1.2,'CRISP-DM · fases 4 a 6','Modelado → evaluación → despliegue\nValidación elige; prueba caracteriza')
arrow((5,4.5),(5,4.1));arrow((4.65,3.25),(5.25,3.25))
box(.2,.5,4.4,1.35,'Experimento predictivo','3 réplicas · 5 candidatos · Optuna\n70/15/15 % por perfil · CV de 3 folds\nSelección previa a prueba')
box(5.3,.5,4.5,1.35,'Experimento de políticas','Modelo fijo · 5 estrategias\n3 semillas × 3 mecanismos\nTest común · contraste pareado')
arrow((2.4,2.55),(2.4,1.9));arrow((7.5,2.55),(7.5,1.9));arrow((4.65,1.15),(5.25,1.15))
fig.tight_layout(pad=.3);save(fig,1)

fig,axes=plt.subplots(2,2,figsize=(6.4,5.5),layout='constrained')
group=D.groupby(['scenario','difficulty']).error.mean().unstack().reindex(SCEN)
group.index=[SCEN[x] for x in group.index]
group.plot.bar(ax=axes[0,0],color=['#bed1c2','#6c9c8a','#216f5b'],width=.8)
axes[0,0].set(title='A  Error por escenario y nivel',xlabel='',ylabel='Decisiones incorrectas (%)')
axes[0,0].tick_params(axis='x',rotation=40);axes[0,0].legend(title='Nivel',ncol=3,loc='upper left',fontsize=7)
for label in axes[0,0].get_xticklabels(): label.set_ha('right')
axes[0,0].yaxis.set_major_formatter(matplotlib.ticker.PercentFormatter(1));axes[0,0].set_ylim(0,.85)
level=D.groupby('difficulty').agg(error=('error','mean'),n=('error','size'))
axes[0,1].bar(level.index,level.error,color='#377f6b');axes[0,1].set(xticks=[1,2,3],title='B  Error agregado por nivel',xlabel='Nivel de diseño',ylabel='Decisiones incorrectas (%)');axes[0,1].set_ylim(0,.85);axes[0,1].yaxis.set_major_formatter(matplotlib.ticker.PercentFormatter(1))
for i,row in level.iterrows(): axes[0,1].text(i,row.error+.025,f'n = {int(row.n)}',ha='center',fontsize=8)
byround=D.groupby('round').error.mean();axes[1,0].plot(byround.index,byround.values,'o-',color='#176759',ms=3);axes[1,0].set(title='C  Error observado por ronda',xlabel='Ronda',ylabel='Decisiones incorrectas (%)');axes[1,0].yaxis.set_major_formatter(matplotlib.ticker.PercentFormatter(1));axes[1,0].set_ylim(.25,.65)
cols=['prior_count','prior_error_rate','scenario_count','recent_error_rate','difficulty','error']
corr=D[cols].corr(method='spearman');im=axes[1,1].imshow(corr,vmin=-1,vmax=1,cmap='BrBG')
labs=['n previo','Error previo','n tema','Error reciente','Nivel','Error actual']
axes[1,1].set(xticks=range(6),yticks=range(6),xticklabels=labs,yticklabels=labs,title='D  Correlación de Spearman')
axes[1,1].tick_params(axis='x',rotation=45,labelsize=8);axes[1,1].tick_params(axis='y',labelsize=8);fig.colorbar(im,ax=axes[1,1],fraction=.04,pad=.025)
save(fig,2)

fig,axes=plt.subplots(2,2,figsize=(6.4,5.5),layout='constrained')
x=np.arange(5)
for offset,field,color in [(-.08,'validation','#377f6b'),(.08,'test','#b2764a')]:
    means=[s[field]['brier'] for s in R['summary']]
    sd=[np.std([v[field]['brier'] for v in R['repetitions'] if v['model']==s['model']],ddof=1) for s in R['summary']]
    axes[0,0].errorbar(x+offset,means,yerr=sd,fmt='o',color=color,label='Validación' if field=='validation' else 'Prueba',capsize=3,ms=4)
axes[0,0].axhline(R['reference']['test']['brier'],ls=':',color='gray',label='Constante');axes[0,0].set(xticks=x,xticklabels=list(NAMES.values()),title='A  Brier medio y DE',ylabel='Brier · menor es mejor');axes[0,0].legend(fontsize=7,loc='upper center',bbox_to_anchor=(.5,-.14),ncol=3,frameon=False)
for i,c in enumerate(R['curves']):
    a=pd.DataFrame(c['roc']);axes[0,1].plot(a.fpr,a.tpr,color=COLORS[i],lw=1,label=NAMES[c['model']])
axes[0,1].plot([0,1],[0,1],'--',color='gray',lw=.7);axes[0,1].set(title='B  ROC de prueba · réplica 0',xlabel='Tasa de falsos positivos',ylabel='Tasa de verdaderos positivos');axes[0,1].legend(fontsize=7)
c=pd.DataFrame(next(c for c in R['curves'] if c['model']=='logistic')['calibration']);axes[1,0].plot(c.predicted,c.observed,'o-',color='#176759',ms=4);axes[1,0].plot([0,1],[0,1],'--',color='gray',lw=.7);axes[1,0].set(title='C  Calibración RL · réplica 0',xlabel='Riesgo medio predicho',ylabel='Frecuencia de error',xlim=(0,1),ylim=(0,1))
cm=np.array(next(c for c in R['repetitions'] if c['model']=='logistic' and c['repetition']==0)['test']['confusion_matrix'])
axes[1,1].imshow(cm,cmap='Greens',vmin=0,vmax=cm.max());axes[1,1].set(title='D  Matriz RL · réplica 0',xticks=[0,1],yticks=[0,1],xticklabels=['Correcta','Incorrecta'],yticklabels=['Correcta','Incorrecta'],xlabel='Decisión predicha',ylabel='Decisión sintética observada')
for iy in range(2):
    for ix in range(2): axes[1,1].text(ix,iy,str(cm[iy,ix]),ha='center',va='center',color='white' if cm[iy,ix]>60 else 'black',fontsize=13)
save(fig,3)

fig,axes=plt.subplots(2,2,figsize=(6.4,5.5),layout='constrained')
for rep in range(3):
    q=sorted([v for v in R['searches'] if v['model']=='logistic' and v['repetition']==rep and v['cv_score'] is not None],key=lambda v:v['trial'])
    axes[0,0].plot([v['trial']+1 for v in q],[-v['cv_score'] for v in q],'o-',ms=3,lw=1,label=f'Réplica {rep}',color=COLORS[rep])
    axes[0,0].annotate(f'R{rep}',(q[-1]['trial']+1,-q[-1]['cv_score']),xytext=(4,0),textcoords='offset points',fontsize=8,color=COLORS[rep],va='center')
axes[0,0].set(title='A  Ensayos completos de RL',xlabel='Ensayo Optuna',ylabel='Brier medio de CV',xlim=(.5,13.5))
lc=pd.DataFrame([v for v in R['learning_curves'] if v['model']=='logistic' and v['status']=='completed']).sort_values('rows')
axes[0,1].plot(lc.rows,lc.train_brier,'o-',label='Entrenamiento',color=COLORS[0]);axes[0,1].plot(lc.rows,lc.validation_brier,'o-',label='Validación',color=COLORS[2]);axes[0,1].set(title='B  Tamaño de entrenamiento de RL',xlabel='Filas de entrenamiento',ylabel='Brier');axes[0,1].legend(fontsize=7)
importance=pd.DataFrame(R['importance']).sort_values('decrease').tail(6)
ILABEL={'difficulty':'Nivel','recent_error_rate':'Error reciente','scenario_count':'Prácticas del tema','prior_error_rate':'Error previo','variant':'Variante','scenario_error_rate':'Error del tema'}
axes[1,0].barh([ILABEL[v] for v in importance.feature],importance.decrease,xerr=importance['std'],color='#377f6b',error_kw={'elinewidth':.8,'capsize':2});axes[1,0].set(title='C  Importancia de RL en validación',xlabel='Disminución de −Brier al permutar')
stress=pd.DataFrame(R['robustness']);mechanisms=['heterogeneous','nonlinear','shift'];positions=np.arange(3)
for i,m in enumerate(NAMES):
    means=[];lo=[];hi=[]
    for mechanism in mechanisms:
        values=stress[(stress.model==m)&(stress.mechanism==mechanism)].brier
        means.append(values.mean());lo.append(values.mean()-values.min());hi.append(values.max()-values.mean())
    axes[1,1].errorbar(positions+(i-2)*.1,means,yerr=[lo,hi],fmt='o',ms=3,capsize=2,color=COLORS[i],label=NAMES[m])
axes[1,1].set(xticks=positions,xticklabels=['Heterogéneo','No lineal','Cambio'],title='D  Sensibilidad de réplica 0',ylabel='Brier en datos sintéticos nuevos');axes[1,1].legend(fontsize=7,ncol=3,loc='upper center',bbox_to_anchor=(.5,-.15),frameon=False)
save(fig,4)

fig,axes=plt.subplots(1,2,figsize=(6.4,3.0),layout='constrained')
policies=[next(v for v in E['policies'] if v['policy']==p) for p in ORDER]
xx=np.arange(5)
axes[0].bar(xx-.17,[v['pre_accuracy']*100 for v in policies],width=.34,color='#b6cabb',label='Pretest');axes[0].bar(xx+.17,[v['post_accuracy']*100 for v in policies],width=.34,color='#27725c',label='Postest');axes[0].set(xticks=xx,xticklabels=[POL[p] for p in ORDER],ylim=(0,60),title='A  Aciertos sobre el test común',ylabel='Decisiones correctas (%)');axes[0].tick_params(axis='x',rotation=25);axes[0].legend(fontsize=7)
coverage=[next(v for v in E['coverage'] if v['policy']==p) for p in ORDER]
axes[1].barh(np.arange(5),[v['mean_scenarios'] for v in coverage],color=COLORS)
axes[1].set(yticks=np.arange(5),yticklabels=[POL[p] for p in ORDER],xlim=(0,5.7),title='B  Cobertura durante las prácticas',xlabel='Escenarios distintos por evaluación')
for i,v in enumerate(coverage):axes[1].text(v['mean_scenarios']+.05,i,f'{v["mean_scenarios"]:.2f}',va='center',fontsize=8)
axes[1].invert_yaxis();save(fig,5)

fig,axes=plt.subplots(1,2,figsize=(6.4,3.2),layout='constrained')
for i,c in enumerate(E['comparisons']):
    value=c['difference']*100;axes[0].errorbar(value,i,xerr=[[value-c['ci_low']*100],[c['ci_high']*100-value]],fmt='o',color='#176759',capsize=4,ms=4)
axes[0].axvline(0,color='gray',ls='--',lw=.8);axes[0].set(yticks=np.arange(4),yticklabels=[POL[c['baseline']] for c in E['comparisons']],xlabel='Adaptativa − referencia (pp)',title='A  Diferencias e IC del 95 %');axes[0].invert_yaxis()
conditions=pd.DataFrame(E['condition_summary']).groupby(['mechanism','policy']).post_accuracy.mean().unstack()
for i,p in enumerate(['random','rules','coverage','adaptive_legacy']):
    delta=(conditions['adaptive']-conditions[p]).reindex(mechanisms)*100
    axes[1].plot(range(3),delta.values,'o-',color=COLORS[i],label=POL[p],ms=3,lw=1)
axes[1].axhline(0,color='gray',ls='--',lw=.8);axes[1].set(xticks=range(3),xticklabels=['Heterogéneo','No lineal','Cambio'],ylabel='Adaptativa − referencia (pp)',title='B  Contrastes por mecanismo');axes[1].legend(fontsize=7)
save(fig,6)

equations=[r'$p_{it}=(1-\eta)\,\sigma(z_{it})+\eta/2$',r'$L_{is,t+1}=L_{is,t}+\lambda\,\frac{0.6+0.4\,y_{it}}{1+0.5\,L_{is,t}}$',r'$\mathrm{BS}=\frac{1}{n}\sum_{j=1}^{n}(\widehat p_j-y_j)^2$',r'$\Delta_b=\frac{1}{N}\sum_{i=1}^{N}\left[\frac{1}{M}\sum_{m=1}^{M}(A^{\mathrm{post}}_{i,m,\mathrm{adapt}}-A^{\mathrm{post}}_{i,m,b})\right]$']
for i,formula in enumerate(equations,1):
    fig=plt.figure(figsize=(6.1,.57));fig.text(.5,.5,formula,ha='center',va='center',fontsize=15);fig.savefig(OUT/f'ecuacion_{i}.png',dpi=600,bbox_inches='tight',pad_inches=.05,facecolor='white');plt.close(fig)

winner=R['summary'][0]
numbers={'error_dataset':pct(D.error.mean()),'controles_dataset':pct(D.is_legitimate.mean()),'errores_n':str(int(D.error.sum())),'controles_n':str(int(D.is_legitimate.sum())),'correctas_n':str(int((1-D.error).sum())),'brier_val_rl':num(winner['validation']['brier']),'brier_prueba_rl':num(winner['test']['brier']),'f1_rl':num(winner['test']['f1_macro']),'auc_rl':num(winner['test']['roc_auc']),'precision_rl':pct(winner['test']['precision']),'recall_rl':pct(winner['test']['recall']),'pr_auc_rl':num(winner['test']['pr_auc']),'brier_constante':num(R['reference']['test']['brier']),'reduccion_brier_rel':pct(1-winner['test']['brier']/R['reference']['test']['brier']),'brier_gap':num(winner['test']['brier']-winner['train']['brier']),'ratio_fit_stacking':num(R['summary'][4]['fit_seconds']/winner['fit_seconds'],1)}
for level,row in D.groupby('difficulty').agg(n=('error','size'),rate=('error','mean')).iterrows():numbers[f'nivel{level}_n']=str(int(row.n));numbers[f'nivel{level}_error']=pct(row.rate)
for m in NAMES:
    vals=[v for v in R['repetitions'] if v['model']==m]
    numbers[f'{m}_fit']=num(np.mean([v['fit_seconds'] for v in vals]),2)
    numbers[f'{m}_val_sd']=num(np.std([v['validation']['brier'] for v in vals],ddof=1))
numbers['C_rl']='; '.join(num(v['parameters']['C'],5) for v in R['repetitions'] if v['model']=='logistic')
numbers['replica0_brier']=num(R['repetitions'][0]['test']['brier'])
numbers['replica0_accuracy']=pct(R['repetitions'][0]['test']['accuracy'])
numbers['stress_rl_min']=num(stress[stress.model=='logistic'].brier.min())
numbers['stress_rl_max']=num(stress[stress.model=='logistic'].brier.max())
numbers['learning_rows']=', '.join(str(int(v)) for v in lc.rows)
numbers['learning_val_first']=num(lc.iloc[0].validation_brier)
numbers['learning_val_last']=num(lc.iloc[-1].validation_brier)
numbers['learning_gap_last']=num(lc.iloc[-1].validation_brier-lc.iloc[-1].train_brier)
calibration=pd.DataFrame(next(item for item in R['curves'] if item['model']=='logistic')['calibration'])
numbers['calibration_gap']=pct(max(abs(calibration.predicted-calibration.observed)))
(OUT/'valores.json').write_text(json.dumps(numbers,ensure_ascii=False,indent=2),encoding='utf-8')
print(json.dumps({'tables':len(tables),'figures':6,'equations':4,'values':numbers},ensure_ascii=False))
