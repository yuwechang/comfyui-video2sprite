"""Choose linear hold supplements by source-weighted pose and position error."""
import numpy as np


def select(images,indices,budgets,bins,start=0,phases=None,clock=None):
    values=np.asarray([np.asarray(im,dtype=float).reshape(-1) for im in images])/255
    energy=max(float(np.mean(np.sum(values*values,axis=1))),1e-12)
    appearance=np.asarray([np.sum(np.where(np.abs(values-v)>4/255,
        values-v,0)**2,axis=1) for v in values])/energy
    centers=[];areas=[]
    for image in images:
        pixels=np.asarray(image)
        support=(pixels.max(axis=2) if pixels.ndim==3 else pixels)>16
        y,x=np.nonzero(support)
        centers.append([float(x.mean()),float(y.mean())] if len(x) else [0.,0.])
        areas.append(max(len(x),1))
    centers=np.asarray(centers)
    position=np.sum((centers[:,None,:]-centers[None,:,:])**2,axis=2)/max(float(np.median(areas)),1)
    distances=appearance+position
    groups=[[i] for i in indices];active=[];capacity=0;cache={}
    for p,(index,budget,bounds) in enumerate(zip(indices,budgets,bins)):
        if bounds is None or (phases and index<phases['b']):continue
        left,right=bounds
        if not start<=left<=index<right<=start+len(images):raise ValueError('Invalid supplement source bin')
        capacity+=max(0,min(budget,right-left)-1);active.append(p)
    def cost(p,chosen):
        key=(p,tuple(chosen))
        if key not in cache:
            left,right=bins[p];source=np.arange(left,right)
            times=np.asarray([float(clock.center(int(i))) if clock else i for i in source])
            marks=np.asarray([float(clock.center(int(i))) if clock else i for i in chosen])
            assigned=np.searchsorted((marks[:-1]+marks[1:])/2,times,side='right')
            weights=np.asarray([float(clock.boundary(int(i)+1)-clock.boundary(int(i))) if clock else 1 for i in source])
            cache[key]=float(np.sum(distances[source-start,np.asarray(chosen)[assigned]-start]*weights))
        return cache[key]
    movable=[p for p in active if min(budgets[p],bins[p][1]-bins[p][0])>1]
    average_error=float(np.mean([cost(p,groups[p]) for p in movable])) if movable else 0
    reports=[]
    for p in active:
        left,right=bins[p]
        local_capacity=max(0,min(budgets[p],right-left)-1)
        initial=cost(p,groups[p]);error=initial;added=0
        states=[dict(indices=groups[p][:],error=error,added=0)]
        while added<local_capacity and initial>1e-12:
            candidates=[]
            before=cost(p,groups[p])
            for i in range(left,right):
                if i in groups[p]:continue
                chosen=sorted(groups[p]+[i]);gain=before-cost(p,chosen)
                candidates.append((gain,-i,chosen))
            if not candidates:break
            gain,_,chosen=max(candidates)
            if gain<=1e-12:break
            groups[p]=chosen;error-=gain;added+=1
            states.append(dict(indices=chosen[:],error=max(0,error),added=added))
        for state in states:
            state['score']=((initial-state['error'])/max(initial,average_error)
                if initial>1e-12 else 0)-state['added']/max(local_capacity,1)
        chosen=max(states,key=lambda s:(s['score'],-s['added']))
        groups[p]=chosen['indices']
        reports.append(dict(primary=indices[p],bounds=list(bins[p]),
            candidate_capacity=local_capacity,initial_error=initial,normalization_error=max(initial,average_error),
            selected_error=chosen['error'],added_cells=chosen['added'],
            curve=[{k:s[k] for k in ('added','error','score')} for s in states]))
    return groups,dict(method='per_bin_source_weighted_hold_error_complexity_knee',
        primary_count=len(indices),added_cells=sum(r['added_cells'] for r in reports),candidate_capacity=capacity,
        initial_error=sum(r['initial_error'] for r in reports),
        selected_error=sum(r['selected_error'] for r in reports),bins=reports,
        metric='full-foreground appearance plus centroid displacement in fixed source coordinates',
        position_normalization='median foreground area; no per-frame alignment',
        noise_floor=4,
        normalization_floor='mean initial error of source bins with supplement capacity',
        stopping_rule='per source bin: maximum normalized reconstruction improvement minus added-cell fraction')
