"""Use the last verified frame as evidence for unchanged squares.
Never invent missing turn/history. If matching fails, the user confirms a new anchor.
"""
import numpy as np
from vision import features, classify

def anchored_costs(image, templates, previous_image=None, previous_symbols=None):
    labels,costs=classify(image,templates)
    if previous_image is None or previous_symbols is None:
        return labels,costs,0
    current=features(image); old=features(previous_image)
    delta=np.mean((current-old)**2,axis=1)
    # Near-identical tiles are stronger evidence than a confused template.
    # Do not lock moving pieces, animated tiles or visibly changed squares.
    stable=delta<=0.00065
    count=0
    for i, symbol in enumerate(previous_symbols):
        if stable[i] and symbol in labels:
            j=labels.index(symbol)
            if costs[i,j]<=.15:
                baseline=min(float(costs[i].min()),.012)
                costs[i]=np.maximum(costs[i],baseline+.035)
                costs[i,j]=baseline
                count+=1
    return labels,costs,count

def adapt_templates(templates,image,symbols,limit=12):
    """Keep calibration exemplars and append tightly matched observations only."""
    feats=features(image); out={k:list(v) for k,v in templates.items()}
    for p,f in zip(symbols,feats):
        if p not in out:continue
        own=min(np.mean((f-t)**2) for t in out[p])
        other=min((np.mean((f-t)**2) for k,v in out.items() if k!=p for t in v),default=1.)
        if .0004<own<.014 and other-own>.005:
            fixed=min(4,len(templates[p]));out[p]=out[p][:fixed]+(out[p][fixed:]+[f])[-max(1,limit-fixed):]
    return out
