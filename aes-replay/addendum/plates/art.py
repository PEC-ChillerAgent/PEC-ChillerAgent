"""Shared vector primitives for the method and verification figures."""
import matplotlib as mpl
from pathlib import Path
import math, re
mpl.use('Agg')
import matplotlib.pyplot as plt
from matplotlib import patches as mp

from matplotlib.lines import Line2D

mpl.rcParams.update({'savefig.dpi':600, 'savefig.bbox':None,'svg.hashsalt':'N24-reference','font.family':'serif',
    'font.serif':['Times New Roman','Liberation Serif','DejaVu Serif'],
    'text.hinting':'none','pdf.fonttype':42,'svg.fonttype':'none','lines.solid_capstyle':'round'})
I='#161D2B'; K='#243044'; W='#FFFFFF'; S='#586679'; N='none'
B='#2048AF'; PB='#E0ECFF'; V='#6640B0'; PV='#EDE7FD'; T='#006E76'; PT='#CDEEF0'
R='#B53226'; PR='#FBE4DC'; Y='#FFF1AA'; A='#934B0F'; PY='#FCE1BF'
light='#F4F8FC'; edge='#8E9BB2'; L='#C6D0DE'; neat='#566B86'
width=165*72/25.4
def start(h):
    global fig,ax,level,height,panels
    height=h;panels=[];level=1
    fig=plt.figure(figsize=(165/25.4,h/72),dpi=300,facecolor=W)
    ax=fig.add_axes([0,0,1,1]);ax.set(xlim=(0,width),ylim=(height,0));ax.set_axis_off()
def z():
    global level
    level+=1
    return level
def text(x,y,s,fs=9,col=I,b=False,ha='center',it=False,font=None,**kw):
    return ax.text(x,y,s,fontsize=fs,color=col,weight='bold' if b else 'normal',style='italic' if it else 'normal',ha=ha,va='center',linespacing=1.24,fontfamily=font or 'serif',zorder=z(),**kw)
def box(x,y,w,h,fc=W,ec=I,lw=.65,r=0,dash=None):
    p=mp.FancyBboxPatch((x,y),w,h,boxstyle='round,pad=0,rounding_size='+str(r),fc=fc,ec=ec,lw=lw,linestyle=(0,dash) if dash else '-',zorder=z())
    ax.add_patch(p)
def oval(x,y,rx,ry,fc,ec=I,lw=.65):
    ax.add_patch(mp.Ellipse((x,y),2*rx,2*ry,fc=fc,ec=ec,lw=lw,zorder=z()))
def circ(x,y,r,fc,ec=I,lw=.65):oval(x,y,r,r,fc,ec,lw)
def poly(pts,fc,ec=I,lw=.65):
    ax.add_patch(mp.Polygon(pts,closed=True,fc=fc,ec=ec,lw=lw,joinstyle='round',zorder=z()))
def line(pts,c=I,w=.8,dash=None):
    ax.add_line(Line2D(*zip(*pts),color=c,lw=w,linestyle=(0,dash) if dash else '-',zorder=z(),solid_joinstyle='round'))
def arr(pts,c=I,w=.82,dash=None,d=4.1):
    (a,b),(x,y)=pts[-2:]
    l=math.hypot(x-a,y-b);u=(x-a)/l;v=(y-b)/l
    line([*pts[:-1],(x-u*d*.79,y-v*d*.79)],c,w,dash)
    poly([(x,y),(x-d*u+v*d*.43,y-d*v-u*d*.43),(x-d*u*.8,y-d*v*.8),(x-d*u-v*d*.43,y-d*v+u*d*.43)],c,N,0)
def right(x,y,x1,c=I,d=4.1):arr([(x,y),(x1,y)],c,d=d)
def panel(label,title,x,y,w,h,fc=light,ec=I,rd=3,extra=''):
    panels.append([label,x,y,w,h])
    text(x+1,y-8,'('+label+') '+title,10.6,I,False,'left')
    if extra:text(x+w-2,y-8,extra,8.4,S,False,'right',True)
    box(x,y,w,h,fc,ec,.72,rd)
def chip(x,y,w,h,label,fc,ec=I,col=I,fs=9.0,r=1.7,b=False):
    box(x-w/2,y-h/2,w,h,fc,ec,.62,r)
    text(x,y,label,fs,col,b)
def check(x,y,c=T,scale=1):
    line([(x-3.5*scale,y),(x-1*scale,y+2.6*scale),(x+3.8*scale,y-3.2*scale)],c,1.25*scale)
def cross(x,y,col=R,k=3):
    for s in [-1,1]:line([(x-k,y+s*k),(x+k,y-s*k)],col,1.25)
def slab(x,y,w,h,offset,fc,top,side,ec=K):
    poly([(x,y),(x+offset,y-offset),(x+w+offset,y-offset),(x+w,y)],top,ec,.58)
    poly([(x+w,y),(x+w+offset,y-offset),(x+w+offset,y-offset+h),(x+w,y+h)],side,ec,.58)
    box(x,y,w,h,fc,ec,.58)
def hx(x,y):
    # Shell, inlet and outlet pipes, tube bundle and cross section.
    line([(x-24,y+6),(x-24,y+12),(x-12,y+12),(x-12,y+7)],K,4)
    line([(x-24,y+6),(x-24,y+12),(x-12,y+12),(x-12,y+7)],'#55BDD3',2.6)
    line([(x+6,y-6),(x+6,y-13),(x+18,y-13),(x+18,y-10)],K,4)
    line([(x+6,y-6),(x+6,y-13),(x+18,y-13),(x+18,y-10)],'#F49863',2.6)
    oval(x-17,y,5.5,9.7,'#7B9FC5')
    box(x-17,y-9.7,34,19.4,'#C9E0F3',N,0)
    line([(x-17,y-9.7),(x+17,y-9.7)],I,.72);line([(x-17,y+9.7),(x+17,y+9.7)],I,.72)
    box(x-15.5,y-6.7,29,13.4,W,neat,.5)
    for j,col in enumerate(['#D4543C','#DE7F41','#CB9257','#448CB0','#365BBD']):line([(x-15,y-5+j*2.5),(x+14,y-5+j*2.5)],col,1.38)
    for i in range(4):
        box(x-11+6*i,y+(-6.6 if i%2==0 else -2.7),1.6,9.3,'#DDE5F2',K,.45)
    oval(x+17,y,6,9.7,'#87ABC8')
    oval(x+17,y,4.6,8.2,'#F8FBFF')
    for j,k in [(0,-5.6),(0,-2.7),(0,.2),(0,3.1),(0,6),(-2.5,-3.5),(-2.5,0),(-2.5,3.5),(2.5,-3.5),(2.5,0),(2.5,3.5)]:
        oval(x+17+j,y+k,.83,1.02,'#3B6790',N)
def meter(x,y):
    slab(x-14,y-11,25,25,4,'#E7F0FF','#C8DDF4','#90B4D3')
    box(x-11.2,y-8.5,19.4,12,W,K,.54,1)
    for i in range(9):
        th=(18+18*i)*math.pi/180
        line([(x-1.5+u*math.cos(th),y+1-u*math.sin(th)) for u in [6,7.3]],K,.68)
    circ(x-1.5,y+.4,1,I)
    line([(x-1.5,y+.4),(x+2.1,y-4.5)],B,1.15)
    for i in range(3):circ(x-8.6+7*i,y+8.5,1.48,[B,T,R][i],K,.44)
def clock(x,y,fc=PB,ec=B,k=1):
    circ(x,y,11*k,fc,ec,.8)
    for a in range(12):
        th=a*math.pi/6
        line([(x+i*k*math.cos(th),y+i*k*math.sin(th)) for i in [8.25,9.5]],ec,.65)
    line([(x,y-6*k),(x,y),(x+4.5*k,y+2.5*k)],I,1.1)
    circ(x,y,1,I,N)
def window(x,y):
    # Illustrative interval relation only. No quantitative time axis.
    for yy in (y-7,y+7):
        line([(x-24,yy),(x+24,yy)],S,.68)
        for t in range(-24,25,6):line([(x+t,yy-2),(x+t,yy+2)],edge,.62)
    for xx,yy,fc,ec in [(x-20,y-7,'#A5E0E3',T),(x-6,y+7,'#FFCCB3',R)]:
        box(xx,yy-3.2,27,6.4,fc,ec,.68,.4)
        for u in (xx,xx+27):line([(u,yy-5),(u,yy+5)],ec,.83)
    for xx in (x-6,x+7):line([(xx,y-3.5),(xx,y+3.5)],S,.55,(1.4,1.3))
def sheet(x,y,c=B,fc=PB):
    poly([(x-9,y-12),(x+3,y-12),(x+9,y-6),(x+9,y+12),(x-9,y+12)],fc,c,.75)
    poly([(x+3,y-12),(x+3,y-6),(x+9,y-6)],W,c,.73)
    for j in range(3):
        line([(x-6,y-3+4*j),(x+5-j,y-3+4*j)],c,.85)
def shield(x,y):
    poly([(x,y-12),(x+11,y-8),(x+10,y+3),(x+6,y+9),(x,y+13),(x-6,y+9),(x-10,y+3),(x-11,y-8)],PT,T,.93)
    check(x,y,T,1.6)
def release(tag):
    fig.canvas.draw()
    for t in ax.texts:
        r=t.get_window_extent()
        assert min(r.x0,r.y0)>0 and r.x1<fig.bbox.width and r.y1<fig.bbox.height,t
    dest=Path.cwd()/tag
    fig.savefig(dest.with_suffix('.pdf'),metadata={'CreationDate':None})
    fig.savefig(dest.with_suffix('.svg'),format='svg',metadata={'Date':None})
    svg=dest.with_suffix('.svg')
    s=re.sub(r'<!DOCTYPE svg[^>]+>\s*','',svg.read_text(encoding='utf8'))
    s=re.sub(r'<text style="([^"]*?)font-size: ([.0-9]+)px; ?',r'<text font-size="\2" style="\1',s)
    svg.write_text(re.sub(r' transform="rotate\(-?0 [^"]+\)"','',s),encoding='utf8')
    fig.savefig(dest.with_suffix('.png'),dpi=600)
    plt.close(fig)
    if panels:
        for row in panels:
            k,x,y,w,h=row
            for row2 in panels:
                l,X,Y,U,H=row2
                if k!=l:assert min(x+w,X+U)<=max(x,X) or min(y+h,Y+H)<=max(y,Y)
