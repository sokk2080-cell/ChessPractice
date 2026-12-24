import numpy as np
from PIL import Image

def square_index(i, flipped):
    return (i//8)*8+7-i%8 if flipped else (7-i//8)*8+i%8

def display_index(sq, flipped):
    return next(i for i in range(64) if square_index(i,flipped)==sq)

def features(im):
    a=np.asarray(im.resize((384,384),Image.Resampling.LANCZOS),dtype=np.float32)
    out=[]
    for r in range(8):
        for c in range(8):
            x=a[r*48:(r+1)*48,c*48:(c+1)*48]
            border=np.concatenate([x[:3].reshape(-1,3),x[-3:].reshape(-1,3),x[:,:3].reshape(-1,3),x[:,-3:].reshape(-1,3)])
            corners=np.concatenate([x[:7,:7].reshape(-1,3),x[:7,-7:].reshape(-1,3),x[-7:,:7].reshape(-1,3),x[-7:,-7:].reshape(-1,3)])
            # Most common coarse color among corners is more robust when a
            # tall 3-D piece or a coordinate label touches a square edge.
            bins=np.floor(corners/16).astype(int); codes=bins @ np.array([256,16,1]); counts=np.bincount(codes,minlength=4096)
            bg=np.median(corners[codes==counts.argmax()],axis=0)
            center=x[4:44,4:44]
            mask=np.clip((np.linalg.norm(center-bg,axis=2)-15)/40,0,1)
            gray=center.mean(axis=2)/255
            out.append(np.stack([mask,mask*gray,mask*(1-gray)],axis=-1).reshape(-1))
    return np.array(out)

def train(im,labels):
    templates={}
    for label,f in zip(labels,features(im)):templates.setdefault(label,[]).append(f)
    return templates

def classify(im,templates):
    f=features(im); labels=list(templates)
    costs=np.stack([np.min(np.stack([np.mean((f-t)**2,axis=1) for t in templates[l]]),axis=0) for l in labels],axis=1)
    return labels,costs

def white_at_bottom(im):
    a=features(im).reshape(64,-1,3)
    def brightness(rows):
        x=a[rows]; return float(x[:,:,1].sum()/max(1,x[:,:,0].sum()))
    return brightness(slice(48,64))>brightness(slice(0,16))

def player_turn(turn, player):
    return bool(turn)==(player=='White')

def calibration_ok(im):
    occupancy=features(im).reshape(64,-1,3)[:,:,0].mean(axis=1)
    empty=float(np.median(occupancy[16:48])); top=float(np.median(occupancy[:16])); bottom=float(np.median(occupancy[48:]))
    return bool(empty<.07 and min(top,bottom)>max(.025,empty+.025) and np.count_nonzero(occupancy[16:48]>.14)<=3)

def save_templates(path, templates, flipped):
    # No pickle, and no screen image is saved: just numeric tile descriptors.
    np.savez_compressed(path, flipped=np.array([flipped],dtype=np.uint8), **{'piece_'+('empty' if k=='.' else k):np.asarray(v,dtype=np.float32) for k,v in templates.items()})

def load_templates(path):
    with np.load(path,allow_pickle=False) as data:
        t={p:list(data['piece_'+('empty' if p=='.' else p)]) for p in '.PNBRQKpnbrqk' if 'piece_'+('empty' if p=='.' else p) in data}
        if not all(p in t for p in '.Kk'):raise ValueError('Missing required templates')
        if any(not a or any(x.shape!=(4800,) or not np.isfinite(x).all() for x in a) for a in t.values()):raise ValueError('Invalid template cache')
        return t,bool(data['flipped'][0])
