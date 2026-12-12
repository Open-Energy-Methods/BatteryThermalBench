"""Normalized rectangular, area-weighted IR observation operator.

No camera calibration or physical crop claim. All orientation hypotheses
are explicit; no automatic registration against measured temperatures.
"""
import numpy as np
from scipy.ndimage import gaussian_filter


def overlap_weights(n_model,n_pixel):
    if min(n_model,n_pixel)<1:
        raise ValueError("invalid resolution")
    a=np.linspace(0,1,n_model+1)
    b=np.linspace(0,1,n_pixel+1)
    w=np.maximum(0,np.minimum(b[1:,None],a[None,1:])-np.maximum(b[:-1,None],a[None,:-1]))*n_pixel
    return w


def project(field,pixel_shape):
    f=np.asarray(field,dtype=float)
    if f.ndim not in (2,3) or not np.isfinite(f).all():
        raise ValueError("expected finite y,x or time,y,x field")
    wy=overlap_weights(f.shape[-2],pixel_shape[0])
    wx=overlap_weights(f.shape[-1],pixel_shape[1])
    return wy@f@wx.T


def registrations(raw_shape):
    """Candidate maps from physical (height,width) to raw array axes."""
    if len(raw_shape)!=2 or raw_shape[0]==raw_shape[1]:
        raise ValueError("expected unequal raw axes")
    for swap in (False,True):
        for flip0 in (False,True):
            for flip1 in (False,True):
                yield swap,flip0,flip1


def observe(field,raw_shape,registration):
    swap,flip0,flip1=registration
    out=project(field,raw_shape[::-1] if swap else raw_shape)
    if swap:
        out=np.swapaxes(out,-2,-1)
    if flip0:
        out=np.flip(out,axis=-2)
    if flip1:
        out=np.flip(out,axis=-1)
    return out


def preprocess(frames,trim,sigma):
    f=np.asarray(frames,dtype=float)
    if f.ndim!=3 or not np.isfinite(f).all() or trim<0 or 2*trim>=min(f.shape[1:]) or sigma<0:
        raise ValueError("invalid frame processing")
    if sigma:
        f=gaussian_filter(f,sigma=(0,sigma,sigma),mode="nearest",truncate=2.)
    return f[:,trim:-trim,trim:-trim] if trim else f


def anchor_locations(training):
    """Fixed raw pixel positions from training-only mean field."""
    a=np.asarray(training,dtype=float)
    if a.ndim!=3 or len(a)==0 or not np.isfinite(a).all():
        raise ValueError("invalid anchor frames")
    m=a.mean(axis=0)
    return tuple(np.unravel_index(np.argmax(m),m.shape)),tuple(np.unravel_index(np.argmin(m),m.shape))


def compare(pred,measured,hot,cold):
    p,m=map(lambda x:np.asarray(x,dtype=float),(pred,measured))
    if p.ndim!=3 or p.shape!=m.shape or len(p)==0 or not np.isfinite(p).all() or not np.isfinite(m).all():
        raise ValueError("invalid paired fields")
    pm=p.mean(axis=(1,2))
    mm=m.mean(axis=(1,2))
    err=p-m
    centered=err-(pm-mm)[:,None,None]
    oracle=m-mm[:,None,None]
    rmse=lambda x:float(np.sqrt(np.mean(x*x)))
    total,mean,shape=rmse(err),rmse(pm-mm),rmse(centered)
    if not np.isclose(total**2,mean**2+shape**2,rtol=1e-10,atol=1e-12):
        raise ArithmeticError("field RMSE decomposition failed")
    return {"field_rmse_C":total,"mean_rmse_C":mean,"centered_shape_rmse_C":shape,
            "uniform_oracle_shape_rmse_C":rmse(oracle),
            "uniform_same_mean_field_rmse_C":float(np.hypot(mean,rmse(oracle))),
            "fixed_hot_rmse_C":rmse(err[:,hot[0],hot[1]]),
            "fixed_cold_rmse_C":rmse(err[:,cold[0],cold[1]]),
            "observed_max_span_C":float(np.ptp(m,axis=(1,2)).max()),
            "predicted_max_span_C":float(np.ptp(p,axis=(1,2)).max()),
            "n_frames":len(m),"n_pixels":int(np.prod(m.shape[1:]))}
