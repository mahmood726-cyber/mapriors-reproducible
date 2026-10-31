import numpy as np
from scipy import stats, optimize
def beta_mor(w,A,B,s=100):
    w,A,B=map(np.array,(w,A,B))
    f=lambda x:-np.log(np.sum(w*stats.beta.pdf(x,A,B)))
    cands=[optimize.minimize_scalar(f,bounds=tuple(stats.beta.ppf([.005,.995],a,b)),method='bounded',options={'xatol':1e-14}).x for a,b in zip(A,B)]
    m=min(cands,key=f)
    lw=np.log(w)+stats.beta.logpdf(m,A,B); lw-=np.logaddexp.reduce(lw); ww=np.exp(lw)
    g=(A-1)/m-(B-1)/(1-m); h=-(A-1)/m**2-(B-1)/(1-m)**2
    info=np.sum(ww*g)**2-np.sum(ww*(h+g*g))
    a0,b0=m/s,(1-m)/s; info0=(a0-1)/m**2+(b0-1)/(1-m)**2
    pd0=np.sum(w*B/(A+B)); E=pd0/(1-m)**2+(1-pd0)/m**2
    return (info-info0)/E, m
def norm_mor(w,M,S,sigma,s=100):
    w,M,S=map(np.array,(w,M,S))
    f=lambda x:-np.log(np.sum(w*stats.norm.pdf(x,M,S)))
    cands=[optimize.minimize_scalar(f,bounds=(mm-3*ss,mm+3*ss),method='bounded',options={'xatol':1e-14}).x for mm,ss in zip(M,S)]
    m=min(cands,key=f)
    lw=np.log(w)+stats.norm.logpdf(m,M,S); lw-=np.logaddexp.reduce(lw); ww=np.exp(lw)
    g=-(m-M)/S**2; h=-1/S**2
    info=np.sum(ww*g)**2-np.sum(ww*(h+g*g))
    return (info-1/(s*np.max(S**2)))*sigma**2, m
print('beta single', beta_mor([1],[10],[30]), 'R 39.990368937358902')
print('beta mix', beta_mor([.7,.3],[10,3],[30,3]), 'R 31.070877001067700')
print('norm single', norm_mor([1],[0],[1],2), 'R 3.96')
print('norm mix', norm_mor([.8,.2],[0,1],[1,3],2), 'R 3.7316815586965499')
