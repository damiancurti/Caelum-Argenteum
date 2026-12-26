"""Apply the adult contour to the garment and body together, in bind coordinates."""
from sculpt import SRC, Shell, carrier, material, np, math, read_mesh, smooth


def contour(points, female, strong=False):
    # Weights fade out at the wrist, neck, seat and feet. Y spans the shoulders.
    x,y,z=points.T
    width=abs(y)
    delta=points*0
    if female:
        waist=np.exp(-((z-58)/6.6)**2)
        hip=np.exp(-((z-48)/7.1)**2)
        chest=np.exp(-((z-69)/5.3)**2)
        skin=1-smooth((width-11)/6.2)
        delta[:,1]=y*(.185*hip-.185*waist+.038*chest)*skin
        delta[:,1]-=y*.044*np.exp(-((z-75)/8)**2)
        delta[:,0]=x*(.105*hip-.105*waist)*skin
        curve=np.exp(-((width-4.4)/4.95)**2)*smooth((x-.8)/4)
        delta[:,0]+=(5.8 if strong else 2.46)*chest*curve
        delta[:,0]-=1.24*hip*smooth((-x-.8)/4)*skin
    else:
        rib=np.exp(-((z-71)/10.2)**2)
        shoulder=np.exp(-((z-76)/6.8)**2)
        trunk=np.exp(-((z-59)/9.7)**2)
        delta[:,1]=y*(.112*rib+.062*shoulder+.066*trunk)
        delta[:,0]=x*(.105*rib+.086*trunk+.051*shoulder)
        delta[:,2]=smooth((width-6)/7)*shoulder*.87
    return delta


def portrait(i,ref,frames,bank):
    # No flattened eye patches. Use each face's original modeled eyelids and hair.
    face,tone,style,color = {14:(0,1,1,0),15:(2,2,6,0),38:(1,0,3,2)}[i]
    x,y,z=ref.T
    fit=carrier(ref,frames,(z>85)&(abs(y)<6.5)&(x>-6))
    for key,variant in [(f"head1_{face}",tone),(f"hair1_{style}",color)]:
        prefix="models/caelum/players/"+key
        skin=f"{prefix}_{variant}.png"
        assert (SRC/skin).exists()
        for label,_,uv,tri,p in read_mesh((SRC/(prefix+".md3")).read_bytes()):
            q=(p[0]-[0,0,156])*[.59,.583,.589]+[.2,0,91.5]
            bank.append((label,material(skin),uv,tri,fit(q)))
    s=Shell()
    if i==14:
        # A sprig of yerba mate at the temple and a pair of berry studs.
        for sign in [-1,1]:
            s.oval("ruby",[2,sign*6.34,88.7],[.77,.66,.86])
        for j in range(5):
            a=-1.2+j*.57
            s.tube("leaf" if j%2 else "pine",[(3.95,-5,94,.34),
                   (4+1.61*math.sin(a),-6.1,94+1.65*math.cos(a),.98,.68),
                   (4+3.21*math.sin(a),-6.44,94+3.77*math.cos(a),.06)],8)
        s.oval("gold",[4.5,-5.76,94.11],[.9,.83,.68])
    elif i==15:
        for sign in (-1,1):
            s.loop("gold",[.9,sign*6.86,87.35],[.7,1.01,0],[0,0,1.65],.32)
        for j in range(-6,7):
            t=j*.213
            s.oval("copper" if j%2 else "gold",[6.18*math.cos(t),6.28*math.sin(t),95+.57*abs(t)],[.53,.81,.57],8)
        s.oval("ruby",[6.55,0,94.5],[.66,1,1.24])
    else:
        for sign in [-1,1]:
            for j in range(8):
                y=sign*(5.5+math.sin(j)*.81)
                length=12+j*1.26
                s.tube("wheat" if j%2 else "gold",[(-3.5+j*.58,y,94,1.17),(-4+j*.7,y*1.17,88,1.34),
                       (-6+j*.66,y*1.36,82,1.22),(-7+j*.7,y*1.44,89-length,.23)],8)
        for j in range(6):
            s.tube("gold",[(2-j*.67,5.63,94,.34),(3-j*.76,6.63,97.6+j*.37,.24)],7)
    s.attach(bank,fit)


def mermaid(ref,frames,bank):
    x,y,z=ref.T
    fit=carrier(ref,frames,(abs(y)<10)&(z>46)&(z<56))
    s=Shell()
    s.tube("river",[(0,0,51,10,7),(-1,0,46,12.5,9),(0,0,40,12,8.9),
           (2,0,34,10.2,8.24),(3,0,27,8.22,7.3),(2,0,20,6.63,5.84),
           (-3,0,14,5.81,5.11),(-11,0,9.11,4.31,4.14),(-20,0,6,3.78,2.36)],32)
    s.tube("lagoon",[(6.5,0,47,6.41,1.71),(7.5,0,40,5.74,1.65),(9,0,33,5,1.34),
           (9,0,26,3.78,1.71),(6.3,0,19,3.51,1.13),(0,0,12,2.44,1.6),(-10,0,6.2,1.73,1.38)],18)
    for sign in (-1,1):
        s.tube("aqua",[(-16,0,6,3,1.26),(-24,sign*4,5,6.14,2),(-31,sign*9,4,7.22,1.66),
               (-38,sign*14,5,4.38,1.34),(-46,sign*18,9, .24,.32)],20)
        for j in range(4):
            s.tube("shell",[(-20,0,6,.39),(-28,sign*(j*2.38+3),6.2,.48),
                   (-35,sign*(j*1.74+9),6.62,.31),(-44,sign*17,9,.08)],7)
        s.tube("aqua",[(0,sign*7,39,1.61),(-4,sign*11,38,2.36),
               (-8,sign*14,33,2.89),(-13,sign*16,28,.32)],10)
    for j in range(12):
        a=j*math.tau/12
        s.oval("gold",[8.43*math.cos(a),11.19*math.sin(a),49],[.85,1.17,1.2],9)
    def swim(p):
        q=fit(p)
        q[:,:,1]+=np.sin(np.arange(len(frames))[:,None]*1.57)*smooth((-p[:,0]-5)/32)*4
        return q
    s.attach(bank,swim)


def anteater(ref,frames,bank):
    # Upright base and limb keys come from the Ucumar. A long nose, ears,
    # pale shoulder stripe, dark mantle and heavy brush distinguish this spirit.
    x,y,z=ref.T
    s=Shell()
    s.oval("slate",[1,0,85.7],[9.61,9.3,10.26],20)
    s.tube("smoke",[(4,0,87,8.3,7.5),(11,0,84.61,7.3,6.31),(18,0,81.73,4.36,4.19),
           (23,0,78,2.94,3.16),(29,0,74,2.23,2.63)],18)
    s.oval("coal",[29,0,74.3],[2.66,2.59,2.51])
    for sign in [-1,1]:
        s.oval("coal",[0,sign*8,91.23],[3.21,2.03,4.19])
        s.oval("bark",[2.24,sign*8.56,91.46],[1.6,1.42,3.18])
        s.oval("ink",[7.5,sign*6.12,87.22],[2.23,1.7,1.92])
        s.oval("gold",[8.64,sign*7.02,87.45],[1.14,.9,1.26])
        s.oval("ink",[9.44,sign*7.45,87.48],[.47,.5,.74])
        s.tube("cream",[(3.51,sign*8,88.21,.82),(7,sign*7.91,85.21,.96),
               (11,sign*6.41,83,.71),(17,sign*4.31,79,.11)])
    s.attach(bank,carrier(ref,frames,z>82))
    s=Shell()
    for j in range(23):
        a=j*2.39996
        b=math.sin(a)
        c=math.cos(a)
        s.tube("coal" if j%4 else "smoke",[(-6,0,47,2.56),(-16,4*b,39+c*3,3.37),
               (-22,7*b,26+c*6,4),(-35,10*b,13+c*7,4.51),(-46,10*b,12+c*7,3.76),
               (-58-j%6,11*b,16+c*6,.16)],8)
    s.attach(bank,carrier(ref,frames,(z>41)&(z<54)&(abs(y)<12)))
    s=Shell()
    for sign in [-1,1]:
        for j,mat in enumerate(["coal","cream"]):
            sz=2.5 if not j else 1.36
            s.tube(mat,[(10,0,55+j*3,sz),(11,sign*5,63+j*3,sz),
                        (10,sign*12,70+j*3,sz),(3,sign*18,72+j*3,sz)],12)
    s.attach(bank,carrier(ref,frames,(z>60)&(z<75)&(abs(y)<12)))
