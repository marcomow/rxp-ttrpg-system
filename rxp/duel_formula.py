"""How a duel between two characteristics goes, by a formula instead of by playing.

Run with: python -m rxp.duel_formula   (needs the Rust engine and numpy, seconds)

Every tick both sides spend a full action. Whoever has more Resources lands
first, and that blow drains what the other had committed. So a side loses, per
tick, the other's blow plus what its own action costs after recovery. The run
compares that with the engine, for pairs spread evenly over the whole range.
"""
import numpy as np

from .survey_experiments import ask, spread


def table():
    t = np.full((6, 6), 0.5)
    for a in range(5):
        for d in range(3):
            t[a, (a + d) % 5] = 2
        t[a, 5] = 2
    t[5, 5] = 1
    return t


def back(p,f,v):  # average recovery
    p,f,v=np.broadcast_arrays(p,f,v); o=np.minimum(p,f).astype(float); m=v>0
    t=np.zeros(p.shape)
    for k in range(1,int(v.max())+1): t+=np.where(k<=v,np.minimum(p,f+k),0)
    return np.where(m,t/np.maximum(v,1),o)


def clash(A,B,mab,mba,pa=None,pb=None,ticks=100,seed=0):
    """Mean-field duel: each tick both spend, whoever has more Resources lands first
    and drains what the other had committed. Returns (score, ticks)."""
    pa=A[:,3] if pa is None else pa; pb=B[:,3] if pb is None else pb
    ra,rb=A[:,0].astype(float),B[:,0].astype(float); sa,sb=A[:,3],B[:,3]
    done=np.full(len(A),np.nan); T_=np.full(len(A),float(ticks))
    maxr=int(max(pa.max(),pb.max()))+1
    grid=np.arange(maxr+1)[None]
    BA=back(grid,A[:,1:2],A[:,2:3]); BB=back(grid,B[:,1:2],B[:,2:3])
    ix=np.arange(len(A)); rng=np.random.default_rng(seed)
    f=lambda x:np.floor(x+1e-9)
    def look(M,p): lo=np.floor(p).astype(int); hi=np.minimum(lo+1,maxr); return M[ix,lo]*(1-(p-lo))+M[ix,hi]*(p-lo)
    for t in range(ticks):
        first=(ra>rb)|((ra==rb)&((sa>sb)|((sa==sb)&(rng.random(len(A))<.5))))
        qa,qb=np.minimum(pa,ra),np.minimum(pb,rb)
        # first one lands
        ha1=np.minimum(f(qa*mab),rb); qb2=np.maximum(0,np.minimum(qb-ha1,rb-ha1))
        hb1=np.minimum(f(qb*mba),ra); qa2=np.maximum(0,np.minimum(qa-hb1,ra-hb1))
        QA=np.where(first,qa,qa2); QB=np.where(first,qb2,qb)
        na=ra-QA-np.where(first,f(QB*mba),hb1); nb=rb-QB-np.where(first,ha1,f(QA*mab))
        oa,ob=na<=1e-9,nb<=1e-9
        na=na+look(BA,QA); nb=nb+look(BB,QB)
        live=np.isnan(done)
        done=np.where(live&(oa|ob),np.where(oa&ob,.5,np.where(ob,1.,0.)),done); T_=np.where(live&(oa|ob),t+1,T_)
        ra=np.where(live&~(oa|ob),na,ra); rb=np.where(live&~(oa|ob),nb,rb)
    return np.where(np.isnan(done),.5,done),T_


def main(n=1 << 15, games=30):
    u = spread(n, 10, 1)

    def side(u):
        return np.stack([np.round(5 * 40 ** u[:, 0]), np.floor(u[:, 1] * 11), np.floor(u[:, 2] * 11), 1 + np.floor(u[:, 3] * 12)], 1).astype(int)
    a, b = side(u[:, :4]), side(u[:, 4:8])
    b[:, 0] = np.maximum(2, np.round(a[:, 0] * 4 ** (2 * u[:, 4] - 1)))
    ka, kb, t = (u[:, 8] * 6).astype(int), (u[:, 9] * 6).astype(int), table()
    one = lambda k, x: [[[int(k), int(x[0]), x[1:].tolist()]]]
    won, draws, _ = np.array(ask("duel", [dict(sides=[one(ka[i], a[i]), one(kb[i], b[i])], games=games, seed=100 * i,
                                              players="hunter:sees_all=1") for i in range(n)], n)).T
    says = clash(a, b, t[ka, kb], t[kb, ka])[0]
    use = (draws < 0.5) & (won != 0.5) & (says != 0.5)
    print(f"{n * games} duels; the formula names the likelier winner in {((won > 0.5) == (says > 0.5))[use].mean():.0%} of {use.sum()} pairs")
    print(f"whoever has more Resources is the likelier winner in {((won > 0.5) == (a[:, 0] > b[:, 0]))[use].mean():.0%}")


if __name__ == "__main__":
    main()
